# ralph-openclaw-copilot

Ralph loop experiment for OpenClaw with GitHub Copilot-backed models.

## Goal

Test a practical OpenClaw version of the Ralph pattern while monitoring model consumption.

## What is included

- `agents-ralph/`
  - Ralph persona and operational rules for OpenClaw
- `.github/agents/`
  - Copilot custom-agent files for Planner / Coordinator / Executor / Reviewer
- `ralph_usage_report.py`
  - local session-log audit script for OpenClaw usage

## Important note

This repository documents the current limitation:

- OpenClaw can use GitHub Copilot-backed models
- but that is **not the same thing** as the full VS Code Copilot agent runtime with `#tool:agent/runSubagent`

So this setup is optimized to reduce extra model fanout by keeping the Ralph loop in one main session by default.

## Usage audit

Example:

```bash
python3 ralph_usage_report.py --agent-dir ~/.openclaw/agents/main/sessions --latest
```

## Default model

`gpt-5-mini`
