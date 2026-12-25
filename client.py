"""Talks to the server the way an AI app does, and prints every message."""
import json
import subprocess
import sys
from pathlib import Path

META = {
    "io.modelcontextprotocol/protocolVersion": "2026-07-28",
    "io.modelcontextprotocol/clientInfo": {"name": "tiny-client", "version": "1.0.0"},
    "io.modelcontextprotocol/clientCapabilities": {},
}


class Client:
    def __init__(self, *arguments):
        command = [sys.executable, str(Path(__file__).parent / "server.py"), *arguments]
        self.process = subprocess.Popen(command, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                        stderr=subprocess.DEVNULL, text=True, encoding="utf-8")
        self.count = 0

    def ask(self, method, meta=META, **params):
        self.count += 1
        request = {"jsonrpc": "2.0", "id": self.count, "method": method, "params": {**params, **({"_meta": meta} if meta else {})}}
        self.process.stdin.write(json.dumps(request) + "\n")
        self.process.stdin.flush()
        return json.loads(self.process.stdout.readline())

    def __enter__(self):
        return self

    def __exit__(self, *_):
        self.process.stdin.close()
        self.process.wait(timeout=5)
        self.process.stdout.close()


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    with Client() as client:
        for method, params in [
            ("tools/list", {}),
            ("tools/call", {"name": "search_notes", "arguments": {"text": "loop"}}),
            ("tools/call", {"name": "read_note", "arguments": {"name": "../server.py"}}),
        ]:
            print(f"\n> {method} {json.dumps(params)}")
            result = client.ask(method, **params)["result"]
            print("\n".join(f"  {t['name']}: {t['description']}" for t in result["tools"]) if "tools" in result
                  else "  " + result["content"][0]["text"].replace("\n", "\n  "))
