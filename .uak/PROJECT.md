# PROJECT · Deus ex machina · Kavak x OpenAI x Primero AI Hackathon (sprint mode)

> Filled in by `/uak-setup` with the human at minute 0. uak reads the flat fields of the last block from
> the remote `main`, so a stale worktree can never change permissions.

## Team rules (binding for every agent, above AGENTS.md)
- Every change serves one of the three deliverables in README.md. If it does not, skip it.
- Cite research only from the `rsi-wiki` MCP (`get_paper`, `get_doc`). Its numbers are checked against the papers; memory is not.
- Evidence of learning has to survive a judge asking "how do you know it improved?" (`get_doc traps`):
  - keep dev tasks and test tasks separate, and never extract rules or memory from test tasks;
  - give v1 and v2 the same compute budget;
  - report several runs, not the best one;
  - the evaluator and its tests live outside what the agent can edit.
- Log every run to `runs/` as JSONL (task id, split, version, success, cost, duration). The demo reads from there.
- Four people work in parallel today: small commits on your task branch, push right away, pull before you start.
- Commits in Spanish, with no signatures, `Co-Authored-By` lines or mentions of AI tools.
- Keep secrets out of git. API keys go in `.env`, which is ignored.

## Event
| Field | Value |
|---|---|
| Event / challenge | Kavak x OpenAI x Primero AI Hackathon, CDMX · theme: RSI (recursive self-improvement) |
| Start | 2026-11-09 12:00 America/Mexico_City |
| Official deadline | 2026-11-09 17:30 America/Mexico_City (preliminary round) · platforms: this GitHub repo, with Iñaki Fernández (Kavak) as collaborator |
| Freeze | `uak clock START DEADLINE ZONE --write` (15% of the event, 30 min to 6 h) → `Freeze-Epoch` |
| Clean rehearsal / plan B | 2026-11-09 17:03 (from `uak clock`) |
| Internal submission | 2026-11-09 17:15 (from `uak clock`) · freeze 16:40 |
| Humans | Gio (`G10hdz`), Jeaneth (`jeanethS`): captain, Syd (`syndeldebby`), Joahan (`JoahanMorales`) · submission owner: `<por definir>` |
| Agents | `<name-1, name-2>` per human (max 2) |
| Machines | 4 × macOS laptops · ports already taken: `<8000…>` |

## Official rubric (weights sum to 100)
Official weights not announced; equal split until the judges say otherwise.
| ID | Criterion | Weight | Evidence in the demo |
|---|---|---:|---|
| C1 | A working agent system on a concrete problem | 34 | live run on the Kavak problem |
| C2 | Evidence of what it learned across its own runs (evals mandatory: reset + re-run) | 33 | `runs/` JSONL, v1 vs v2 on held-out test tasks, several runs |
| C3 | A new system created from that learning | 33 | v2 generated from v1's learning |

## Event rules
| Topic | Confirmed rule | Source |
|---|---|---|
| AI use / prior code | AI agents allowed (Codex workshop at kickoff); everything built today | kickoff talk (KICKOFF.md) |
| Data and licenses | Kavak customer reviews and complaints on X as source material | README.md |
| Format and video limits | 3-min pitch + 2 min Q&A; preliminary 17:30, finalists 18:00 | kickoff talk (KICKOFF.md) |

## Plan B
- A video of the whole flow at `<path>` (v1 at T−50%, final at T−2 h). Use it if `<network, mic, external API>` fails.

## Executable config
A human sets `yes`. A missing field means `no`.

```text
Mode: sprint
Backlog-Proposed-Epoch: 0
Backlog-Approved: no
Autonomy: yes
Auto-Merge: yes
Review-Mode: claims
Plan-Channel: claims
Freeze-Epoch: 1794264030
Lease-Seconds: 2700
Review-Lease-Seconds: 14400
Events-Per-Session: 100
Checkpoint-Percent: 60
Merge-Lease-Seconds: 1800
Merge-Wait-Seconds: 180
Merge-Adopt-Seconds: 300
Max-Parallel-Subagents: 4
Opus-Subagents-Per-Session: 2
Pace: auto
Subagent-Hard-Cap: 6
Strong-Hard-Cap: 3
Subagents-Per-Session: 40
Subagents-Per-Machine: 8
Subagent-Burst-Per-Minute: 6
Max-Worktree-Agents: 6
Blackbox: on
Additive-Paths: -
Test-First: yes
```
