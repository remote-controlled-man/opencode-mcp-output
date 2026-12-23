"""Offline catalog experiment. Never change permissions or reuse an earlier tool list."""

CALLS = {"function_call": "function", "custom_tool_call": "custom"}


def trim(frame):
    choice = frame.get("tool_choice")
    if choice == "none":
        allowed = []
    elif (isinstance(choice, dict) and choice.get("type") == "allowed_tools"
          and choice.get("mode") in ("auto", "required")
          and isinstance(choice.get("tools"), list) and choice["tools"]):
        allowed = choice["tools"]
    else:
        return frame

    keep = retained(frame, allowed)
    if keep is None or "mcp_output_read" not in keep:
        return frame
    return dict(frame, tools=[tool for tool in frame["tools"] if tool["name"] in keep])


def retained(frame, allowed=()):
    """Names required by the current context, or None if we cannot account for it."""
    tools, history = frame.get("tools"), frame.get("input")
    if (not isinstance(tools, list) or not isinstance(history, list)
            or "previous_response_id" in frame or "conversation" in frame):
        return None
    known = {}
    for tool in tools:
        if not isinstance(tool, dict) or tool.get("type") not in ("function", "custom"):
            return None
        name = tool.get("name")
        if not isinstance(name, str) or not name or name in known:
            return None
        known[name] = tool["type"]

    keep = set()
    if "mcp_output_read" in known:
        if known["mcp_output_read"] != "function":
            return None
        keep.add("mcp_output_read")
    for entry in allowed:
        if (not isinstance(entry, dict) or not isinstance(entry.get("name"), str)
                or entry["name"] not in known or known[entry["name"]] != entry.get("type")):
            return None
        keep.add(entry["name"])
    for item in history:
        if not isinstance(item, dict):
            return None
        kind = item.get("type", "message")
        if kind in ("message", "reasoning", "function_call_output", "custom_tool_call_output"):
            continue
        name = item.get("name")
        if not isinstance(kind, str) or kind not in CALLS or not isinstance(name, str) or known.get(name) != CALLS[kind]:
            return None
        keep.add(name)
    return keep
