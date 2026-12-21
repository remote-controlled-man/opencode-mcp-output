"""Start a slow Python MCP before the client. Pass through the stdio bytes unchanged."""

import os
import select
import subprocess
import sys
import tempfile
import time
from contextlib import ExitStack, contextmanager
from pathlib import Path


@contextmanager
def ready(command):
    with tempfile.TemporaryDirectory() as temp, ExitStack() as stack:
        paths = [Path(temp) / name for name in ("stdin", "stdout")]
        for path in paths:
            os.mkfifo(path, 0o600)
        fds = [stack.enter_context(open(p, "r+b", buffering=0)) for p in paths]
        env = {k: os.environ[k] for k in ("PATH", "LANG", "TMPDIR", "TERM") if k in os.environ}
        env.update({"HOME": temp, "NO_PROXY": "127.0.0.1"})
        with subprocess.Popen(command, stdin=fds[0], stdout=fds[1], cwd=temp, env=env) as proc:
            try:
                time.sleep(5)
                if proc.poll() is not None:
                    raise RuntimeError("Startup failed")
                yield [sys.executable, "-I", str(Path(__file__).resolve()), *map(str, paths)]
            finally:
                proc.terminate()
                try:
                    proc.wait(3)
                except subprocess.TimeoutExpired:
                    proc.kill()


if __name__ == "__main__":
    with open(sys.argv[1], "wb", buffering=0) as req, open(sys.argv[2], "rb", buffering=0) as resp:
        dest = {0: req.fileno(), resp.fileno(): 1}
        while True:
            for fd in select.select(list(dest), [], [])[0]:
                data = os.read(fd, 65536)
                if not data:
                    sys.exit(0)
                while data:
                    data = data[os.write(dest[fd], data) :]
