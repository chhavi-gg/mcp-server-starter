import unittest

from client import Client


class ServerTest(unittest.TestCase):
    def setUp(self):
        self.client = Client().__enter__()
        self.addCleanup(self.client.__exit__)

    def use(self, tool, /, **arguments):
        result = self.client.ask("tools/call", name=tool, arguments=arguments)["result"]
        return result["content"][0]["text"], result["isError"]

    def test_tools_work(self):
        self.assertEqual(self.use("list_notes"), ("agents.md\npython.md", False))
        self.assertIn("a loop", self.use("read_note", name="agents.md")[0])
        self.assertIn("python.md, line 3", self.use("search_notes", text="FOR LOOP")[0])

    def test_cannot_leave_the_folder(self):
        for name in ["../server.py", "../README.md", "/etc/passwd", "C:\\Windows\\win.ini", "", "."]:
            self.assertTrue(self.use("read_note", name=name)[1], name)

    def test_wrong_arguments_are_explained_not_fatal(self):
        self.assertTrue(self.use("read_note")[1])
        self.assertTrue(self.use("read_note", name="agents.md", extra="x")[1])
        self.assertFalse(self.use("list_notes")[1])

    def test_modern_protocol(self):
        found = self.client.ask("server/discover")["result"]
        self.assertIn("2026-07-28", found["supportedVersions"])
        listed = self.client.ask("tools/list")["result"]
        for field in ["resultType", "ttlMs", "cacheScope"]:
            self.assertIn(field, listed)

    def test_unknown_version_lists_the_known_ones(self):
        error = self.client.ask("tools/list", meta={"io.modelcontextprotocol/protocolVersion": "1900-01-01"})["error"]
        self.assertEqual(error["code"], -32022)
        self.assertIn("2026-07-28", error["data"]["supported"])

    def test_older_apps_can_still_connect(self):
        hello = self.client.ask("initialize", meta=None, protocolVersion="2025-06-18", capabilities={})["result"]
        self.assertEqual(hello["protocolVersion"], "2025-06-18")
        self.assertEqual(len(self.client.ask("tools/list", meta=None)["result"]["tools"]), 3)

    def test_errors_use_the_standard_codes(self):
        self.assertEqual(self.client.ask("nope")["error"]["code"], -32601)
        self.assertEqual(self.client.ask("tools/call", name="nope")["error"]["code"], -32602)
        self.client.process.stdin.write("not json\n")
        self.client.process.stdin.flush()
        self.assertIn("-32700", self.client.process.stdout.readline())


if __name__ == "__main__":
    unittest.main()
