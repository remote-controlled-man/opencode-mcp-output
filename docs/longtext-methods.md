# Reproducing the long-text studies

[Study 1](nonchart.md) · [Study 2](internal.md) · [Generated tables](longtext-tables.md)

## Check published observations

Use a source checkout on macOS or Linux with Node 24.21, npm and Python
3.12. No OCR installation or model account is needed for this step.
The first tokenizer run downloads the encoding data.

```sh
set -eu
npm test
python3 -m venv .venv
.venv/bin/python -m pip install tiktoken==0.12.0
table="$(mktemp)"
.venv/bin/python -B -m tests.longtext.measure > "$table"
diff -u docs/longtext-tables.md "$table"
```

Each line of [nonchart.jsonl](../evidence/nonchart.jsonl) or
[internal.jsonl](../evidence/internal.jsonl) is a pair containing the
sample filename and its captured value. Paths and localhost ports belong
to temporary synthetic fixtures. The files omit unrelated messages, HTTP
headers, SDK logs and user settings. The [driver](../tests/driver.py)
checks call IDs, arguments or programs, process exit and receipts.
The [relay](../tests/real.py) observes stdio discovery and responses.
The endpoint supplies a fixed call and a scripted reply. There is no
inference, model evaluation or billing record.

- Study 1 has 84 live records plus 12 files named with `frozen-` holding
  replay output. The [counter](../tests/longtext/measure.py) checks
  matching arguments, schemas and content, verifies both ends of the
  article and uses the four order-controlled OCR groups.
- Study 2 has 12 records. Each contains the server reply and three
  outputs. `live` comes from the real tool with v0.3.0, `baseline` from
  a v0.2.0 replay, and `compact` from a v0.3.0 replay. The two replays
  return the same captured result and output schema from a minimal stdio
  tool with the same name and checked arguments. Simplified discovery
  metadata is outside the measured output. The [Node tests](../tests/restore.test.mjs)
  decode live views, compare full objects to the source, then exercise
  the current hook on each record. The Python counter separately checks
  equality, truncation warnings and reported lengths.
- Counts use [tiktoken](https://github.com/openai/tiktoken) 0.12.0
  `encode_ordinary` on each outgoing text block separately. A string
  output is one block. The savings percentage divides the difference
  of totals by the corresponding control total. The tables exclude
  prompt, tool schemas, image tokens, message framing, caching, response
  generation and later history. Input reuse and per-call variation limit
  generalization. The two studies use different baselines and inputs.

## Run the servers again

The host used macOS 26.7.3 arm64, Python 3.12.14, Node 24.21.0 and npm
11.19.0. Apple Vision, Swift and the STHeiti Medium font are needed for
the live suite. Run in a fresh temporary folder. The last commands
replace observations in the **temporary clone** to check the new run.
Review third-party packages and sources before running.

### Common setup

```sh
set -eu
lab="$(mktemp -d)"
cd "$lab"
origin=https://github.com/remote-controlled-man/opencode-mcp-output.git
git clone --depth 1 --branch v0.3.0 "$origin" plugin
git clone --depth 1 --branch v0.2.0 "$origin" baseline
git clone https://github.com/blueglasses1995/vision-framework-ocr-mcp.git vision
git -C vision checkout --detach 2628dcc00fdf8df4305a34dd6cb40d8d1286dcbf
mkdir -p vision/.build
xcrun swiftc -O vision/vision_ocr.swift -o vision/.build/vision_ocr
npm install --prefix cli --no-save --no-package-lock --ignore-scripts @opencode/cli@2.6.6 @modelcontextprotocol/server-filesystem@2.5.0
node cli/node_modules/@opencode/cli/postinstall.mjs
python3 -m venv ocr-env
python3 -m venv inputs
ocr-env/bin/python -m pip install mcp==1.30.0 pymupdf==1.26.7
inputs/bin/python -m pip install python-docx==1.2.0 reportlab==5.1.3 pillow==13.0.0 pypdfium2==5.15.2 tiktoken==0.12.0
export PYTHONPATH="$lab/plugin" BASELINE_DIR="$lab/baseline" OPENCODE_EXPECT_VERSION=2.6.6
export PATH="$lab/cli/node_modules/.bin:$PATH"
inputs/bin/python -B -m tests.longtext.make_inputs
```

On the measurement host Swift 6.3.3 needed
`-sdk /Library/Developer/CommandLineTools/SDKs/MacOSX26.5.sdk` on the
`swiftc` command. Use an SDK compatible with your own compiler. The
[generator](../tests/longtext/make_inputs.py) creates a 2,453-character
English article and a 423-character Chinese article, plus a local HTML
page, DOCX and PNG for each, and an English PDF.

### Study 1 only

```sh
python3 -m venv web-env
web-env/bin/python -m pip install mcp==2.4.0 mcp-server-fetch==2026.12.18 markitdown-mcp==0.0.1a9 markitdown==0.1.10
npm install --prefix pdfkit --no-save --no-package-lock --ignore-scripts @aryanbv/pdf-toolkit-mcp@0.3.1
export PLUGIN_DIR="$BASELINE_DIR"
PATH="$lab/web-env/bin:$PATH" web-env/bin/python -B -m tests.longtext.trial
web-env/bin/python -B -m tests.longtext.replay
inputs/bin/python -B -m tests.longtext.records captures > plugin/evidence/nonchart.jsonl
```

The included harness runs serially and prestarts MarkItDown for all
its inputs. The original study used that workaround on the two groups
described in [the report](nonchart.md). [OpenCode's startup behavior](https://opencode.ai/docs/mcp-servers/#timeouts)
can leave slow tools out of an initial request. Retry complete input
groups together, for example by adding `web-zh word-zh` to the trial
command, then repeat replay and packing. Never combine web calls with
different ports in a single comparison. Fetch is restricted to 127.0.0.1
and uses the Python-only extractor. Filesystem sees only the fixture
directory.

### Study 2 only

```sh
git clone https://github.com/Xvvln/pdf-reader-mcp.git reader
git -C reader checkout --detach 88d42326c675c00fabfd30d7aedac2e528c6a6ac
export PLUGIN_DIR="$lab/plugin"
ocr-env/bin/python -B -m tests.longtext.internal
inputs/bin/python -B -m tests.longtext.records internal > plugin/evidence/internal.jsonl
```

The [live harness](../tests/longtext/internal.py) uses the real OCR and
PDF tools and [local pipes](../tests/longtext/warm.py) for startup.
It duplicates the generated page into a three-page PDF and also
requests 3,200- and 120-character limits. The embedded Code Mode
program reads `full_text` before returning the complete value. It
checks all replays against the corresponding live output.

### Recount fresh results

```sh
unset PLUGIN_DIR
(cd plugin && npm test)
inputs/bin/python -B -m tests.longtext.measure > fresh.md
```

The temporary clone retains the published evidence for any study you
did not rerun. Inspect the new `fresh.md` against the published tables.
Different temporary paths, Swift key order, OCR, fonts and dependency
versions may change the counts. Compare matched cases within the run.
Use the offline commands above for exact reproduction of published totals.
