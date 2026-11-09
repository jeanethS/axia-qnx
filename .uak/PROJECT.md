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
- Log every run to `runs/` as JSONL (task id, split, version, success, cost, duration, human_intervention). The demo reads from there.
- Four people work in parallel today: small commits on your task branch, push right away, pull before you start.
- Everything shown in the demo runs for real: no mocked, simulated or invented results on screen. Fakes live only in tests. Recorded runs are allowed only if they are real runs.
- Synthetic data is allowed (the price table). The interface does not label it; the pitch says it once.
- Zero AI slop: no filler copy, no emojis, no decorative gradients or generic stock UI, no placeholder numbers. Every word and number on screen has a source.
- Gio (evals) prioritizes that the whole loop works end to end on real runs before any extra.
- Commits in Spanish, with no signatures, `Co-Authored-By` lines or mentions of AI tools.
- Keep secrets out of git. API keys go in `.env`, which is ignored.

## Event
| Field | Value |
|---|---|
| Event / challenge | Hackathon Kavak × OpenAI: Self-Improving AI Systems (with Primero AI), Capital Reforma, CDMX · theme: RSI (recursive self-improvement) · luma.com/6ejxfvva · contact: hackathon@kavak.com |
| Start | 2026-11-09 12:00 America/Mexico_City |
| Official deadline | 2026-11-09 17:30 America/Mexico_City (preliminary round) · platforms: this GitHub repo (private), with Iñaki Fernández (Kavak) as collaborator |
| Freeze | 2026-11-09 17:00 (set by hand, later than `uak clock`'s 16:40 for margin) → `Freeze-Epoch` |
| Clean rehearsal / plan B | 2026-11-09 17:05 |
| Internal submission | 2026-11-09 17:15 |
| Humans | Gio (`G10hdz`), Jeaneth (`jeanethS`): captain, Syd (`syndeldebby`), Joahan (`JoahanMorales`) · submission owner: `<por definir>` |
| Agents | `<name-1, name-2>` per human (max 2) |
| Machines | 3 × macOS + 1 × Windows (Git Bash, repo outside OneDrive) · ports already taken: `<8000…>` |

## Official rubric (weights sum to 100)
Challenge: an agent system that learns from its own runs and uses what it learned to build a working successor.
The demo shows what changed between versions and what effect that change had.
| ID | Criterion | Weight | Evidence in the demo |
|---|---|---:|---|
| C1 | Impact: who benefits, what problem it solves, why it matters, measured with a metric that fits the problem (errors per batch, cases solved, review time) | 25 | v1 vs successor on the same eval cases; held-out cases the system never saw while learning; what still fails |
| C2 | Use of Codex: how the team used Codex in the project | 25 | closing line of the demo; concrete moments where Codex built or fixed something |
| C3 | Creative use of skills: the learning loop (the signal that detected a failure, how the lesson was stored, how it went into the successor) | 25 | one concrete lesson (a test, tool, rule or flow change) that changes the successor's behavior; if the successor learns again, what accumulated |
| C4 | Demo and presentation: an easy-to-follow failure → system decision → next version's result | 25 | one representative case run live; the change the system produced; before/after; system actions vs team interventions told apart; what was brought in vs built today |

Pattern to copy (official reference: orders → returns → refunds, 2 → 4 → 6 of 6 cases): observable failure →
persisted lesson → successor that inherits it → fixed benchmark with a measurable gain → ablation (turn a lesson off
and its failure comes back) to prove causality.

## Demo (3:00 + 2:00 Q&A)
| Time | What to do |
|---|---|
| 0:00–0:40 · v1 | The problem in one sentence. Run the case, point at where it breaks and what was expected. Show the log, output or test that makes the failure visible. |
| 0:40–1:45 · lesson and successor | Open the saved lesson and point at the part of the successor it changed. Show the successor doing its task. Say where a human intervened, if anywhere. |
| 1:45–3:00 · compare | Run the versions on the same eval cases and explain what is attributable to the lesson. Close with how Codex was used. |

Q&A, have at hand: one run, the lesson it produced, the change the successor inherited. Likely questions: how did
you isolate the effect of the change? What would make the last version fail?

## Event rules
| Topic | Confirmed rule | Source |
|---|---|---|
| Venue and hours | Capital Reforma, Paseo de la Reforma 250, Col. Juárez, CDMX · event 10:00–20:00 · teams of 2 to 4 | official guide |
| AI use / prior code | AI agents allowed (Codex workshop at kickoff); everything built today | kickoff talk (KICKOFF.md) · official guide |
| Datasets | None provided: use public, synthetic or own data | official guide |
| Mentors | OpenAI mentors and Kavak experts rotate stand-up style, no appointment, limited time: bring concrete questions (architecture, approach review, criteria) | official guide |
| OpenAI's role | Provides API access and technical mentors, and sits on the judging panel | T&C §4 |
| Data and licenses | Kavak customer reviews and complaints on X as source material. Every participant signed an NDA: keep Kavak-provided data out of public places and out of git unless the team decides otherwise | README.md · T&C §1 |
| Intellectual property | The code is 100 % the team's. Kavak and OpenAI get a perpetual, free, non-exclusive promotional license over the team name, description, video and slides (not the source code), so the pitch material may be published | T&C §9 |
| Format and video limits | 3-min pitch + 2 min Q&A; preliminary 17:30, finalists 18:00, awards 18:30 | kickoff talk (KICKOFF.md) · README.md |
| Technical failures | On internet, power or third-party outages the organizers may pause the clock, extend deadlines or judge on the progress made: keep the Plan B video current | T&C §11 |
| Conduct | Immediate disqualification for harassment, offensive content, disruptive behavior or breaking event rules | T&C §7 |
| Prizes | 1st $50,000 MXN + 6 months ChatGPT Pro each · 2nd $20,000 + 3 months · 3rd $10,000 + 1 month. Cash split equally, taxed at source, CFDI issued | official guide · T&C §3 |

## Plan B
- A video of the whole flow at `<path>` (v1 at T−50%, final at T−2 h). Use it if `<network, mic, external API>` fails.

## Executable config
A human sets `yes`. A missing field means `no`.

```text
Mode: sprint
Backlog-Proposed-Epoch: 0
Backlog-Approved: yes
Autonomy: yes
Auto-Merge: yes
Review-Mode: claims
Plan-Channel: claims
Freeze-Epoch: 1794265200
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
