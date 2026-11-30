import json
import subprocess
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import Request, urlopen

from lab import LocalAgent, answer, evaluate, orchestrate, render_answer_card, rpc


class LabTests(unittest.TestCase):
    def test_grounded_and_abstention(self):
        self.assertEqual(answer("annual revenue")["status"], "unanswered")
        result = answer("live WhatsApp verified")
        self.assertEqual(result["sources"][0]["id"], "whatsapp")
        self.assertIn("not been verified", result["answer"])

    def test_handoff_and_evaluation(self):
        result = orchestrate("portfolio concepts")
        self.assertEqual([step["to"] for step in result["handoffs"]], ["retriever", "reviewer"])
        self.assertEqual(evaluate()["passed"], evaluate()["total"])

    def test_mcp_stdio_round_trip(self):
        process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("lab.py")), "mcp"],
            stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True,
        )
        requests = [
            {"jsonrpc": "2.0", "id": 1, "method": "initialize", "params": {"protocolVersion": "2025-11-25"}},
            {"jsonrpc": "2.0", "method": "notifications/initialized"},
            {"jsonrpc": "2.0", "id": 2, "method": "tools/list"},
            {"jsonrpc": "2.0", "id": 3, "method": "tools/call",
             "params": {"name": "search_kavrix", "arguments": {"query": "portfolio concept demos"}}},
        ]
        stdout, stderr = process.communicate("\n".join(json.dumps(item) for item in requests) + "\n", timeout=5)
        self.assertEqual(process.returncode, 0, stderr)
        responses = [json.loads(line) for line in stdout.splitlines()]
        self.assertEqual([item["id"] for item in responses], [1, 2, 3])
        self.assertEqual(responses[1]["result"]["tools"][0]["name"], "search_kavrix")
        self.assertEqual(json.loads(responses[2]["result"]["content"][0]["text"])["status"], "grounded")

    def test_invalid_tool(self):
        self.assertEqual(rpc({"jsonrpc": "2.0", "id": 8, "method": "tools/call",
                              "params": {"name": "unknown", "arguments": {}}})["error"]["code"], -32602)

    def test_answer_card_escapes_markup_and_cites(self):
        html = render_answer_card("<script>alert(1)</script> portfolio")
        self.assertNotIn("<script>", html)
        self.assertIn("&lt;script&gt;", html)
        self.assertIn("https://kavrixdigital-creator.github.io/", html)

    def test_a2a_inspired_local_http_exchange(self):
        server = ThreadingHTTPServer(("127.0.0.1", 0), LocalAgent)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = f"http://127.0.0.1:{server.server_port}"
        try:
            with urlopen(base + "/experimental/agent-card.json", timeout=2) as response:
                card = json.load(response)
            self.assertIn("not A2A protocol conformance", card["description"])
            body = json.dumps({"jsonrpc": "2.0", "id": 7, "method": "SendMessage",
                               "params": {"query": "portfolio concepts"}}).encode()
            request = Request(base + "/experimental/rpc", data=body,
                              headers={"Content-Type": "application/json"})
            with urlopen(request, timeout=2) as response:
                result = json.load(response)
            self.assertEqual(result["id"], 7)
            self.assertEqual(result["result"]["sources"][0]["id"], "portfolio")
        finally:
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
