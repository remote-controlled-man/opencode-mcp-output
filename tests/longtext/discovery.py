"""Test-only tool index for the two fixture namespaces. No tool execution or storage."""

import json

from .catalog import retained

LOADER = "replyfold_load_schema"


def index(frame, *, broad=False, loaded=()):
    if frame.get("tool_choice", "auto") != "auto":
        return frame
    keep = retained(frame)
    if keep is None or any(tool["name"] == LOADER for tool in frame["tools"]):
        return frame
    visible, hidden = [], []
    for tool in frame["tools"]:
        name = tool["name"]
        defer = (tool["type"] == "function" and name not in keep and name not in loaded
                 and (broad or name.startswith(("reader_", "files_"))))
        (hidden if defer else visible).append(tool)
    if not hidden or any(not isinstance(t.get("description", ""), str) for t in hidden):
        return frame
    names = [tool["name"] for tool in hidden]
    hints = [tool["name"] + " - " + " ".join(tool.get("description", "").split())[:72] for tool in hidden]
    loader = dict(type="function", name=LOADER,
                  description="Load one definition for the next step. No execution.\n" + "\n".join(hints),
                  parameters={"type": "object", "required": ["name"], "additionalProperties": False,
                              "properties": {"name": {"type": "string", "enum": names}}})
    return dict(frame, tools=visible + [loader])


def load(frame, name, *, broad=False, loaded=()):
    current = index(frame, broad=broad, loaded=loaded)
    if current is frame or name not in current["tools"][-1]["parameters"]["properties"]["name"]["enum"]:
        raise ValueError("Not available for discovery")
    call_id = f'call_replyfold_{len(frame["input"])}_{len(loaded)}'
    if any(item.get("call_id") == call_id for item in frame["input"]):
        raise ValueError("Ambiguous call identifier")
    call = dict(type="function_call", call_id=call_id, name=LOADER,
                arguments=json.dumps({"name": name}, separators=(",", ":")))
    receipt = dict(type="function_call_output", call_id=call_id, output="Definition loaded.")
    updated = index(frame, broad=broad, loaded=(*loaded, name))
    return dict(updated, input=frame["input"] + [call, receipt])
