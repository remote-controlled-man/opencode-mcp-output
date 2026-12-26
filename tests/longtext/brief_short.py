"""Replay short random rotations through the same fold function."""

import csv
import json
import subprocess
from collections import defaultdict
from pathlib import Path

from .brief_cli import NAME
from .brief_meter import output
from .demand import wire
from .large_run import canonical, prepare_frames, restricted, size, sources, tokens
from .measure import check

SCRIPT = """
import{fold,NAME}from './fold.mjs'
import assert from 'node:assert/strict'
import{createInterface}from 'node:readline'
for await(const line of createInterface({input:process.stdin})){
  const [host,reader,pairs]=JSON.parse(line)
  const grants=pairs.map(([x])=>({name:x.name,args:x.arguments}))
  const ids=new Set(pairs.map(([x])=>x.call_id))
  const scope={sessionID:"replay",agent:"build",epoch:"test",grants}
  const input=[host.input[0]]
  function verify(){
    const raw={...host,input,tools:[...host.tools,reader]}
    const {body,archive}=fold(raw,scope,ids)
    assert.equal(archive.size,0)
    assert.deepEqual({...body,tools:body.tools.filter(t=>t.name!==NAME)},{...host,input})
  }
  for(const [call,result,ok] of pairs){
    input.push(host.input[1])
    verify()
    input.push(call,result)
    verify()
    input.push(ok)
  }
  console.log("ok")
}
"""


def run():
    root = Path("cli-case").resolve()
    base, observations = prepare_frames(root)
    roster = list(sources.cases(root))
    servers = set(sources.commands(root))
    frame = json.loads(Path("run-zh/2.json").read_text())["steps"][0][1]
    reader = next(t for t in frame["tools"] if t["name"] == NAME)
    ok = frame["input"][4]
    groups = defaultdict(list)
    rows = 0
    with open("live.jsonl") as stream:
        for n, trial, _, phase, name, code, text in map(json.loads, stream):
            rows += 1
            sources.check_revision(name, text, code)
            if phase in ("cold", "shuffle", "diffuse", "uniform"):
                groups[n, trial, phase].append((name, code, text))
    check(rows == 6480 and len(groups) == 36, "Missing phases")
    for (n, trial, phase), entries in groups.items():
        check(len(entries) == 60, "Schedule length")
        host = restricted(base, roster[:n], servers)
        pairs = []
        for i, (name, code, text) in enumerate(entries):
            check(name in roster[:n], "Missing tool")
            call, reply = observations[code, name]
            key = f"call_{i}"
            pairs.append(
                [
                    {**call, "call_id": key, "id": "fc_" + key},
                    {**reply, "call_id": key, "output": canonical(text, root)},
                    ok,
                ]
            )
        proc = subprocess.run(
            ["node", "--input-type=module", "-e", SCRIPT],
            cwd=Path(__file__).resolve().parent,
            input=wire([host, reader, pairs]) + "\n",
            stdout=subprocess.PIPE,
            text=True,
            check=True,
        )
        check(proc.stdout.strip() == "ok", "No short control")
        history = [host["input"][0]]
        total = 0
        for call, reply, answer in pairs:
            history.append(host["input"][1])
            total += size({**host, "input": history}, "o200k_base") + output(
                call, "o200k_base"
            )
            history.extend([call, reply])
            total += size({**host, "input": history}, "o200k_base") + tokens(
                "o200k_base", "OK"
            )
            history.append(answer)
        yield {
            "n": n,
            "trial": trial,
            "phase": phase,
            "questions": 60,
            "sensitive": sum(name in sources.SENSITIVE for name, _, _ in entries),
            "max_chars": max(len(text) for _, _, text in entries),
            "full": total,
            "total": total,
        }


if __name__ == "__main__":
    rows = list(run())
    with open("short.csv", "x") as stream:
        writer = csv.DictWriter(stream, fieldnames=rows[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)
