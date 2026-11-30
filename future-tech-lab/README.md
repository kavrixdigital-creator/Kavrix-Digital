# Kavrix Future Tech Lab (offline)

Small, free experiments for agency use. Python 3.10+ standard library only; no customer data, keys, paid API, external request or generated sales claim.

| Topic | Working experiment | Limit |
| --- | --- | --- |
| RAG + GEO/AEO | Three reviewed public facts are retrieved by terms and returned with exact source URLs; unsupported questions abstain. | Static corpus, no search ranking or AI citation guarantee. |
| Orchestration | Router hands a task to retriever and citation reviewer, with a task ID and recorded handoffs. | Deterministic local functions, no remote agents. |
| AI evaluations | Four checked queries include a revenue question that must be refused. | A tiny smoke eval, not accuracy certification. |
| MCP | Stdio JSON-RPC initialize, tools/list and tools/call round trip in a subprocess. | Educational 2025-11-25 subset, not a full MCP implementation or security boundary. |
| A2A | Loopback-only experimental card and SendMessage-style JSON-RPC handoff. | A2A-inspired only; deliberately **not** a conformant A2A Agent Card/server. |

Run:

```sh
cd future-tech-lab
python3 -m unittest -v test_lab.py
python3 lab.py eval
python3 lab.py ask "Has a live WhatsApp message been verified?"
```

`python3 lab.py mcp` reads one JSON-RPC request per stdin line. The unit test launches this mode and verifies the actual stdio exchange. `python3 lab.py a2a-local` binds an OS-assigned port on 127.0.0.1 for manual experiments; it is not deployed. Never expose the experimental HTTP adapter publicly or feed it private customer records.

`python3 lab.py answer-card "Are the portfolio demos labeled concepts?"` prints an escaped semantic answer card with clickable source links. This is a GEO/AEO content experiment, not a Google rich-result or AI citation guarantee.

To make this production-capable, use official SDKs, authorization, version negotiation, input limits, trace privacy, a maintained document corpus, adversarial evals and human review. The current fact set can support a brief, source-linked answer for a prospect, but must not imply live WhatsApp integration or client outcomes.

References: [MCP specification](https://modelcontextprotocol.io/specification/2025-11-25) · [A2A specification](https://a2a-protocol.org/v1.0.1/specification/) · [Google Search structured data guidance](https://developers.google.com/search/docs/appearance/structured-data/intro-structured-data).
