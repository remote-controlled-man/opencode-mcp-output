"""Replay the previous study's unchanged-parameter language rows separately."""

import json
import subprocess
import sys
from pathlib import Path

from .adaptive_table import read, require, save
from .scope_table import simulate
from .split_cases import LANG


def evidence(blocks, *, extended=False):
    script = """
    import {direct,standing} from "./scope.mjs"
    import {readFileSync} from "node:fs"
    const extra=process.argv[1]==="extended"?await import("./source.mjs"):null
    const data=JSON.parse(readFileSync(0,"utf8"))
    console.log(JSON.stringify(data.map(items=>{
      const history=[]
      return items.map(text=>{
        history.push({role:"user",content:[{text}]})
        const result=[direct(text),standing(history)]
        if(extra)result.push(extra.formatting(text),extra.contract(history))
        return result
      })
    })))
    """
    return json.loads(
        subprocess.check_output(
            [
                "node",
                "--input-type=module",
                "-e",
                script,
                "extended" if extended else "basic",
            ],
            input=json.dumps(blocks).encode(),
            cwd=Path(__file__).parent,
        )
    )


def transfer(src, dest):
    rows = [x for x in read(src) if x["arm"] in LANG]
    require(len(rows) == 576 and all(r["detail"] == "0" for r in rows))
    sessions = [rows[k : k + 16] for k in range(0, len(rows), 16)]
    flags = evidence([[r["prompt"] for r in rs] for rs in sessions])
    results = []
    for rs, signal in zip(sessions, flags, strict=True):
        require(len({(r["arm"], r["trial"], r["case"]) for r in rs}) == 1)
        for q, (r, (ok, carry)) in enumerate(zip(rs, signal, strict=True), 1):
            require(int(r["q"]) == q)
            for i in ("1", "2"):
                r["taskOK" + i] = int(ok)
                r["standing" + i] = int(carry)
                # These specific archived sessions used one stable, ordinary call.
                r["argsOK" + i] = int(i == "2" or q > 1)
        for r, old, new in zip(
            rs, simulate(rs, "split"), simulate(rs, "scope"), strict=True
        ):
            require(
                old["pair"] == r["pair"]
                and old["net"] == int(r["full"]) - int(r["actual"])
            )
            out = {
                k: r[k]
                for k in (
                    "arm",
                    "case",
                    "trial",
                    "q",
                    "group",
                    "full",
                    "taskOK1",
                    "standing1",
                )
            }
            for label, decision in (("split", old), ("scope", new)):
                for key in ("net", "extra", "replays", "pair"):
                    out[label + "_" + key] = decision[key]
            results.append(out)
    save(dest, results)


if __name__ == "__main__":
    transfer(sys.argv[1], sys.argv[2])
