# Working rules for agents in this repo

- Every change serves one of the three deliverables in README.md. If it does not, skip it.
- Cite research only from the `rsi-wiki` MCP (`get_paper`, `get_doc`). Its numbers are checked against the papers; memory is not.
- Evidence of learning has to survive a judge asking "how do you know it improved?" (`get_doc traps`):
  - keep dev tasks and test tasks separate, and never extract rules or memory from test tasks;
  - give v1 and v2 the same compute budget;
  - report several runs, not the best one;
  - the evaluator and its tests live outside what the agent can edit.
- Log every run to `runs/` as JSONL (task id, split, version, success, cost, duration). The demo reads from there.
- Four people push to this repo today: small commits, push right away, pull before you start.
- Keep secrets out of git. API keys go in `.env`, which is ignored.
