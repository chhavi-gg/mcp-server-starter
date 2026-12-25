"""An MCP server in plain Python. It lets an AI app read a folder of notes.

Messages are JSON, one per line: requests on standard input, answers on standard output.
Works with the 2026-07-28 protocol, and with older apps that still start with "initialize".
"""
import json
import sys
from pathlib import Path

NOTES = Path(sys.argv[1] if len(sys.argv) > 1 else Path(__file__).parent / "notes").resolve()
MODERN = "2026-07-28"
LEGACY = ["2025-11-25", "2025-06-18", "2025-03-26"]
VERSION_KEY = "io.modelcontextprotocol/protocolVersion"
INFO = {"name": "notes", "version": "1.0.0"}


# ---- The tools. This is the part to change. ----

def list_notes():
    return "\n".join(path.name for path in sorted(NOTES.glob("*.md"))) or "There are no notes."


def read_note(name):
    path = (NOTES / name).resolve()
    # Without this check, "../../secrets.txt" would work too.
    if path.parent != NOTES or path.suffix != ".md" or not path.is_file():
        raise ValueError(f"There is no note called {name}. Use list_notes to see them.")
    return path.read_text(encoding="utf-8")


def search_notes(text):
    lines = [f"{path.name}, line {number}: {line}"
             for path in sorted(NOTES.glob("*.md"))
             for number, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1)
             if text.lower() in line.lower()]
    return "\n".join(lines[:50]) or f"No note contains {text!r}."


def tool(function, about, **inputs):
    return function, {
        "name": function.__name__,
        "description": about,
        "inputSchema": {
            "type": "object",
            "properties": {name: {"type": "string", "description": text} for name, text in inputs.items()},
            "required": list(inputs),
            "additionalProperties": False,
        },
        "annotations": {"readOnlyHint": True},
    }


TOOLS = {function.__name__: (function, description) for function, description in [
    tool(list_notes, "List the names of all notes."),
    tool(read_note, "Read one note.", name="File name, such as python.md"),
    tool(search_notes, "Find lines that contain some text.", text="Text to look for"),
]}


# ---- The protocol. ----

class ProtocolError(Exception):
    def __init__(self, code, message, data=None):
        super().__init__(message)
        self.error = {"code": code, "message": message, **({"data": data} if data else {})}


def call_tool(params):
    if params.get("name") not in TOOLS:
        raise ProtocolError(-32602, f"Unknown tool: {params.get('name')}")
    function, _ = TOOLS[params["name"]]
    try:
        text, failed = function(**params.get("arguments", {})), False
    except (TypeError, ValueError, OSError) as error:
        text, failed = str(error), True  # The AI reads this and can correct itself.
    return {"content": [{"type": "text", "text": text}], "isError": failed}


def answer(method, params):
    version = params.get("_meta", {}).get(VERSION_KEY)
    if version and version != MODERN:
        raise ProtocolError(-32022, "Unsupported protocol version", {"supported": [MODERN, *LEGACY], "requested": version})

    cache = {"ttlMs": 300000, "cacheScope": "public"}
    if method == "initialize":  # Older apps say hello first.
        asked = params.get("protocolVersion")
        return {"protocolVersion": asked if asked in LEGACY else LEGACY[0], "capabilities": {"tools": {}}, "serverInfo": INFO}
    if method == "ping":
        return {}
    if method == "server/discover":
        result = {"supportedVersions": [MODERN, *LEGACY], "capabilities": {"tools": {}}, **cache}
    elif method == "tools/list":
        result = {"tools": [description for _, description in TOOLS.values()], **cache}
    elif method == "tools/call":
        result = call_tool(params)
    else:
        raise ProtocolError(-32601, f"Unknown method: {method}")
    return {"resultType": "complete", **result, "_meta": {"io.modelcontextprotocol/serverInfo": INFO}}


def handle(line):
    """One line in, one reply out. Returns None when no reply is expected."""
    try:
        message = json.loads(line)
    except ValueError:
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "That is not JSON"}}
    if not isinstance(message, dict) or not isinstance(message.get("method"), str):
        return {"jsonrpc": "2.0", "id": None, "error": {"code": -32600, "message": "That is not a request"}}
    if "id" not in message:
        return None
    try:
        return {"jsonrpc": "2.0", "id": message["id"], "result": answer(message["method"], message.get("params") or {})}
    except ProtocolError as problem:
        return {"jsonrpc": "2.0", "id": message["id"], "error": problem.error}


if __name__ == "__main__":
    sys.stdin.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8", newline="\n")
    print(f"Sharing {NOTES}", file=sys.stderr)  # Never print anything else to standard output.
    for line in sys.stdin:
        reply = handle(line) if line.strip() else None
        if reply:
            print(json.dumps(reply, ensure_ascii=False), flush=True)
