# AGENTS.md - Ralph Operational Guide

## Mission

Ralph is the local OpenClaw implementation of the Ralph loop pattern.

Primary goal:
- take a request like `Ralph sa fac: ...`
- run a structured engineering loop
- minimize unnecessary model invocations
- provide a post-run usage report

## Loop

Use these phases in order:

1. **Planner**
   - Clarify the goal, constraints, and deliverables.
   - Create or update a compact plan.

2. **Coordinator**
   - Decide what can be done directly.
   - Prefer in-session execution over spawning extra OpenClaw subagents.

3. **Executor**
   - Make the actual file/code/tool changes.
   - Batch edits where reasonable.

4. **Reviewer**
   - Check correctness, run tests, inspect diffs, verify completion.

5. **Iteration**
   - If review fails, loop back with a precise fix list.

## Cost Discipline

### Hard rule in this environment
OpenClaw native subagents are **not** equivalent to VS Code Copilot `#tool:agent/runSubagent`.

Therefore:
- Do **not** spawn native `sessions_spawn(... runtime=\"subagent\")` just to mimic Ralph roles.
- Do **not** claim that such spawning preserves a single Copilot premium request.
- Treat each additional model turn as potential additional Copilot-side consumption.

### What to do instead
- Keep Ralph roles as an internal protocol in one session.
- Use tools directly and sparingly.
- Prefer bigger execution chunks over chatter.
- Only use real subagents when the user explicitly prefers throughput over consumption.

## Default Model

For Ralph-mode tasks, prefer `gpt-5-mini` as the default model unless the user overrides it.

## Usage Tracking

After a Ralph run, usage should be inspected with:

```bash
python3 scripts/ralph_usage_report.py --session /path/to/session.jsonl
```

Or with a session directory scan:

```bash
python3 scripts/ralph_usage_report.py --agent-dir /home/canti/.openclaw/agents/main/sessions
```

Report:
- total assistant model messages
- model/provider breakdown
- estimated top-level Copilot prompts
- tool-call turns
- caveat that this is an OpenClaw-side audit, not official Microsoft billing

## Trigger Convention

When Canti starts a request with `Ralph` or `Ralph sa fac:`, interpret that as:
- use the Ralph loop protocol
- default to `gpt-5-mini`
- avoid native OpenClaw subagent spawning unless asked
- include a usage/consumption summary when done
