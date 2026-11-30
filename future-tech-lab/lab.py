"""Small, offline Kavrix experiment: retrieval, handoff, evaluation, MCP and A2A concepts.

Only public, reviewed facts are served. No model, paid API, customer data or network call.
The stdio MCP handler implements a deliberately small 2025-11-25 tool subset.
The HTTP adapter demonstrates A2A concepts but is NOT a conformant A2A server.
"""

from __future__ import annotations

import argparse
from html import escape
import json
import re
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from uuid import uuid4

FACTS = (
    {
        "id": "agency",
        "text": "Kavrix Digital offers websites, e-commerce storefronts, AI assistants and practical workflow automation.",
        "url": "https://kavrixdigital.netlify.app/",
    },
    {
        "id": "portfolio",
        "text": "Abdullah Khurram's Kavrix founder portfolio includes labeled concept demos and links to source code.",
        "url": "https://kavrixdigital-creator.github.io/",
    },
    {
        "id": "whatsapp",
        "text": "The Meta WhatsApp Cloud API test harness has local checks; a live message and handset delivery have not been verified.",
        "url": "https://github.com/kavrixdigital-creator/kavrixdigital-creator.github.io/tree/main/meta-whatsapp-test",
    },
)

STOP = {"a", "an", "and", "are", "can", "for", "has", "how", "in", "is", "of", "on", "the", "to", "what", "with", "kavrix", "digital"}


def terms(text: str) -> set[str]:
    return {word for word in re.findall(r"[a-z0-9]+", text.lower()) if len(word) > 2 and word not in STOP}


def retrieve(query: str, limit: int = 2) -> list[dict]:
    tokens = terms(query)
    ranked = sorted(
        ((len(tokens & terms(fact["text"] + " " + fact["id"])), fact) for fact in FACTS),
        key=lambda item: (-item[0], item[1]["id"]),
    )
    return [fact for score, fact in ranked if score > 0][:limit]


def answer(query: str) -> dict:
    matches = retrieve(query)
    if not matches:
        return {"answer": "No reviewed Kavrix source supports an answer to this question.", "sources": [], "status": "unanswered"}
    return {
        "answer": " ".join(fact["text"] for fact in matches),
        "sources": [{"id": fact["id"], "url": fact["url"]} for fact in matches],
        "status": "grounded",
    }


def orchestrate(query: str) -> dict:
    """Local A2A-inspired handoff: router -> retriever -> citation reviewer."""
    task_id = str(uuid4())
    handoffs = [{"from": "router", "to": "retriever", "task_id": task_id}]
    result = answer(query)
    handoffs.append({"from": "retriever", "to": "reviewer", "task_id": task_id})
    if result["status"] == "grounded" and not result["sources"]:
        raise AssertionError("Grounded response needs citations")
    return {"task_id": task_id, "handoffs": handoffs, **result}


def render_answer_card(query: str) -> str:
    """GEO/AEO experiment: crawlable answer and explicit citations, no ranking claim."""
    result = answer(query)
    citations = "".join(
        f'<li><a href="{escape(source["url"], quote=True)}">{escape(source["id"])}</a></li>'
        for source in result["sources"]
    )
    return (
        '<section aria-labelledby="answer-title"><h2 id="answer-title">'
        + escape(query) + '</h2><p>' + escape(result["answer"]) + '</p>'
        + ('<h3>Sources</h3><ul>' + citations + '</ul>' if citations else '')
        + '</section>'
    )


def evaluate() -> dict:
    cases = (
        ("What websites and automation does Kavrix Digital offer?", "agency"),
        ("Are the portfolio demos labeled concepts?", "portfolio"),
        ("Has a live WhatsApp message been verified?", "whatsapp"),
        ("What is Kavrix Digital's annual revenue?", None),
    )
    rows = []
    for query, expected in cases:
        result = answer(query)
        ids = [source["id"] for source in result["sources"]]
        passed = (expected in ids) if expected else (result["status"] == "unanswered" and not ids)
        rows.append({"query": query, "expected": expected, "source_ids": ids, "passed": passed})
    return {"passed": sum(row["passed"] for row in rows), "total": len(rows), "cases": rows}


def rpc(request: dict) -> dict | None:
    method, rid = request.get("method"), request.get("id")
    if method == "notifications/initialized":
        return None
    if request.get("jsonrpc") != "2.0":
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32600, "message": "Invalid Request"}}
    if method == "initialize":
        result = {
            "protocolVersion": "2025-11-25",
            "capabilities": {"tools": {}},
            "serverInfo": {"name": "kavrix-offline-lab", "version": "0.1.0"},
        }
    elif method == "tools/list":
        result = {"tools": [{
            "name": "search_kavrix",
            "description": "Answer from three reviewed public Kavrix facts; abstain when unsupported.",
            "inputSchema": {
                "type": "object", "properties": {"query": {"type": "string"}},
                "required": ["query"], "additionalProperties": False,
            },
        }]}
    elif method == "tools/call":
        params = request.get("params") or {}
        query = (params.get("arguments") or {}).get("query")
        if params.get("name") != "search_kavrix" or not isinstance(query, str):
            return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32602, "message": "Invalid tool arguments"}}
        result = {"content": [{"type": "text", "text": json.dumps(answer(query))}]}
    else:
        return {"jsonrpc": "2.0", "id": rid, "error": {"code": -32601, "message": "Method not found"}}
    return {"jsonrpc": "2.0", "id": rid, "result": result}


def serve_mcp() -> None:
    for line in sys.stdin:
        try:
            response = rpc(json.loads(line))
        except (ValueError, TypeError):
            response = {"jsonrpc": "2.0", "id": None, "error": {"code": -32700, "message": "Parse error"}}
        if response is not None:
            print(json.dumps(response), flush=True)


class LocalAgent(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path != "/experimental/agent-card.json":
            self._send(404, {"error": "not found"})
            return
        self._send(200, {
            "name": "Kavrix reviewed-facts worker",
            "description": "A2A-inspired local demonstration, not A2A protocol conformance.",
            "skills": ["grounded_kavrix_answer"],
            "endpoint": "/experimental/rpc",
        })

    def do_POST(self):
        if self.path != "/experimental/rpc":
            self._send(404, {"error": "not found"})
            return
        size = int(self.headers.get("Content-Length", "0"))
        if size < 1 or size > 4096:
            self._send(400, {"error": "request size must be 1-4096 bytes"})
            return
        try:
            request = json.loads(self.rfile.read(size))
            query = request["params"]["query"]
            if request.get("jsonrpc") != "2.0" or request.get("method") != "SendMessage" or not isinstance(query, str):
                raise ValueError("invalid request")
        except (ValueError, KeyError, TypeError):
            self._send(400, {"error": "expected JSON-RPC SendMessage with params.query"})
            return
        self._send(200, {"jsonrpc": "2.0", "id": request.get("id"), "result": orchestrate(query)})

    def _send(self, status: int, data: dict):
        payload = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self, _format, *args):
        pass


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=["ask", "eval", "answer-card", "mcp", "a2a-local"])
    parser.add_argument("query", nargs="?")
    args = parser.parse_args()
    if args.mode == "mcp":
        serve_mcp()
    elif args.mode == "a2a-local":
        server = ThreadingHTTPServer(("127.0.0.1", 0), LocalAgent)
        print(f"Local experimental endpoint: http://127.0.0.1:{server.server_port}", flush=True)
        server.serve_forever()
    elif args.mode == "answer-card":
        print(render_answer_card(args.query or ""))
    else:
        print(json.dumps(evaluate() if args.mode == "eval" else orchestrate(args.query or ""), indent=2))


if __name__ == "__main__":
    main()
