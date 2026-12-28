"""Existing single-document reader, six exact pages, real CLI and scripted HTTP."""

import io
import sys
from unittest.mock import patch

from tests import driver, fixture

from .adaptive_table import require, save
from .brief_meter import charge, output, tokens
from .inline_capture import LABEL
from .session_frames import match


def picks(n):
    return [{"path": f"/pages/{i}"} for i in range(n)]


def selection(mode, pages, values):
    if not values:
        return
    view, *returned = values
    if mode == "full":
        require(view["pages"][: len(pages)] == pages and not returned)
    elif mode == "prefill":
        require([x["value"] for x in view["preview"]] == pages and not returned)
    elif mode == "batch":
        if not returned:
            return {"ref": view["ref"], "path": picks(len(pages))}
        require(returned == [pages])
    elif mode == "serial":
        require(returned == pages[: len(returned)])
        if len(returned) < len(pages):
            return {"ref": view["ref"], "path": f"/pages/{len(returned)}"}
    else:
        raise ValueError(mode)


def trial(number, mode):
    pages = fixture.sample("volume")[1]["pages"][:6]
    options = {"tools": ["volume.extract"]}
    if mode != "full":
        options.update(
            onDemand=["volume.extract"],
            batchRead=True,
            stableReader=True,
            readLimitBytes=64000,
        )
    if mode == "prefill":
        options["previewReads"] = {"volume.extract": picks(len(pages))}
    rows = []
    primary = []

    class Meter(driver.Provider):
        def do_POST(self):
            length = int(self.headers["Content-Length"])
            require(
                0 < length <= 8 * 1024 * 1024
                and not self.headers.get("Content-Encoding")
            )
            source = self.rfile
            data = source.read(length)
            body = driver.parse(data)
            self.rfile = io.BytesIO(data)
            try:
                super().do_POST()
            finally:
                self.rfile = source
            main = bool(body.get("tools"))
            frame = dict(body, tools=body.get("tools", []))
            previous = primary[-1] if primary and main else None
            if previous:
                require(
                    frame["tools"] == previous["tools"]
                    and frame["input"][: len(previous["input"])] == previous["input"]
                )
            if main:
                primary.append(frame)
            rows.append(
                {
                    "trial": number,
                    "mode": mode,
                    "primary": int(main),
                    "input": charge(frame, LABEL),
                    "prefix": match(previous, frame),
                    "output": self.generated,
                    "upload": len(data),
                    "down": self.download,
                }
            )

        def reply(self, content_type, data):
            if content_type == "text/event-stream":
                event = driver.parse(
                    [x[6:] for x in data.splitlines() if x.startswith(b"data: ")][-1]
                )
                item = event["response"]["output"][0]
                self.generated = (
                    output(item, LABEL)
                    if item["type"] == "function_call"
                    else tokens(LABEL, "OK")
                )
                self.download = len(data)
            super().reply(content_type, data)

    def follow(body):
        values = [
            driver.parse(x["output"])
            for x in body["input"]
            if x.get("type") == "function_call_output"
        ]
        return selection(mode, pages, values)

    commands = {
        "volume": [sys.executable, "-I", fixture.__file__, "volume", "{receipt}"]
    }
    with patch.object(driver, "Provider", Meter):
        receipts, _ = driver.run(
            commands,
            [("volume", "extract", {})],
            None,
            options,
            follow=follow,
            max_bytes=64000,
        )
    require(
        receipts == ["extract"]
        and len(primary) == {"batch": 3, "serial": 8}.get(mode, 2)
    )
    return rows


if __name__ == "__main__":
    driver.check_version()
    results = []
    for number in (1, 2, 3):
        for mode in ("full", "prefill", "batch", "serial"):
            print(number, mode, flush=True)
            results += trial(number, mode)
    save("native-batch.csv", results)
