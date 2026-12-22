"""Local MCP tools with different data shapes and block ordering."""

import json
from pathlib import Path
import sys

RED = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGP4z8AAAAMBAQDJ/pLvAAAAAElFTkSuQmCC"
BLUE = "iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAIAAACQd1PeAAAADElEQVR4nGNgYPgPAAEDAQAIicLsAAAAAElFTkSuQmCC"


def sample(server):
    if server == "volume":
        pages = [{"page_number": n, "text": str(n) * 2600} for n in range(1, 9)]
        value = {"total_pages": 8, "pages": pages}
        return "extract", value, [json.dumps(value)]
    if server == "book":
        pages = [{"text": "甲🌏" * 660}, {"text": "乙🌙" * 660}]
        value = {"pages": pages, "full_text": "\n".join(p["text"] for p in pages)}
        return "extract", value, [json.dumps(value, ensure_ascii=False)]
    if server == "scan":
        lines = [{"text": "Line A. " * 80, "confidence": 1}, {"text": "终点"}]
        value = {"height": 1500, "line_count": len(lines), "lines": lines, "full_text": "\n".join(row["text"] for row in lines)}
        return "read", value, ["Review the first line", BLUE, json.dumps(value)]
    if server == "diagram":
        source = 'graph "图"\n' * 40
        return "draw", {"parts": [{"source": source}]}, [source, BLUE, "Draft. Check the labels."]
    if server == "weather":
        return "now", {"celsius": 15}, ["Cloudy", BLUE]
    if server == "catalog":
        return "find_item", {"items": [{"id": 7, "inStock": True}], "next": None}, ["目录", RED, "only one"]
    return "legend", {"units": "km", "levels": [1, 5]}, [BLUE, "海拔", RED, "scale"]


def serve(server, receipt, volume=None):
    """Separate stdio tools with different contracts and content order."""
    tool, value, parts = sample(server)
    content = [{"type": "image", "mimeType": "image/png", "data": item} if item in (BLUE, RED)
               else {"type": "text", "text": item} for item in parts]
    inputs = {}
    if volume is not None:
        if server!="volume":
            raise ValueError("Only the volume fixture accepts a file")
        inputs["file"] = {"type":"string"}
        value = json.loads(volume.read_text())
        content = [{"type":"text","text":json.dumps(value)}]
    if server == "maps":
        content.insert(1, {"type": "text", "text": json.dumps(value, sort_keys=True, indent=2)})
    schema = {"type": "object", "properties": {key: {} for key in value}, "required": list(value)}
    called = False
    for line in sys.stdin:
        req = json.loads(line)
        if "id" not in req:
            continue
        if req["method"] == "initialize":
            result = {"protocolVersion": req["params"]["protocolVersion"], "capabilities": {"tools": {}},
                      "serverInfo": {"name": server, "version": "1.0.0"}}
        elif req["method"] == "tools/list":
            result = {"tools": [{"name": tool, "inputSchema": {"type": "object", "properties": inputs},
                                 "outputSchema": schema, "description": "Return the sample."}]}
        elif req["method"] == "tools/call" and req["params"]["name"] == tool:
            if volume is not None and req["params"].get("arguments")!={"file":str(volume)}:
                raise ValueError("Wrong file arguments")
            if "_mcpOutput" in req["params"].get("arguments", {}):
                raise ValueError("Local selection leaked to MCP")
            result = {"structuredContent": value, "content": content, "isError": False}
            if server == "catalog" and called:
                result["content"] = [{"type": "text", "text": "second call"},
                                     {"type": "image", "mimeType": "image/png", "data": BLUE}]
            called = True
            with receipt.open("a", encoding="utf-8") as stream:
                print(json.dumps(req["params"]["name"]), file=stream)
        elif req["method"] == "ping":
            result = {}
        else:
            raise ValueError("Unexpected fixture method")
        print(json.dumps({"jsonrpc": "2.0", "id": req["id"], "result": result}), flush=True)


if __name__ == "__main__":
    serve(sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]) if len(sys.argv)>3 else None)
