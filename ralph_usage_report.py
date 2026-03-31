#!/usr/bin/env python3
import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path
from typing import Iterable


def iter_session_files(agent_dir: Path) -> Iterable[Path]:
    if agent_dir.is_file() and agent_dir.suffix == ".jsonl":
        yield agent_dir
        return
    if not agent_dir.exists():
        return
    for path in sorted(agent_dir.glob("*.jsonl")):
        if path.is_file():
            yield path


def load_messages(path: Path):
    with path.open("r", encoding="utf-8") as f:
        for line_no, line in enumerate(f, 1):
            line = line.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except Exception:
                continue
            yield line_no, obj


def summarize_file(path: Path):
    summary = {
        "file": str(path),
        "assistant_messages": 0,
        "user_messages": 0,
        "tool_result_messages": 0,
        "tool_use_turns": 0,
        "stop_reasons": Counter(),
        "providers": Counter(),
        "models": Counter(),
        "api_types": Counter(),
        "usage": defaultdict(int),
        "estimated_top_level_copilot_prompts": 0,
        "estimated_followup_copilot_turns": 0,
    }

    previous_role = None
    for _, obj in load_messages(path):
        if obj.get("type") != "message":
            continue
        msg = obj.get("message", {})
        role = msg.get("role")
        provider = msg.get("provider")
        model = msg.get("model")
        api = msg.get("api")
        stop_reason = msg.get("stopReason")
        usage = msg.get("usage") or {}

        if role == "assistant":
            summary["assistant_messages"] += 1
            if provider:
                summary["providers"][provider] += 1
            if model:
                summary["models"][model] += 1
            if api:
                summary["api_types"][api] += 1
            if stop_reason:
                summary["stop_reasons"][stop_reason] += 1
            for k in ("input", "output", "cacheRead", "cacheWrite", "totalTokens"):
                v = usage.get(k)
                if isinstance(v, (int, float)):
                    summary["usage"][k] += int(v)
            cost = (usage.get("cost") or {}).get("total")
            if isinstance(cost, (int, float)):
                summary["usage"]["cost_total"] += cost

            if provider == "copilot":
                if previous_role == "user":
                    summary["estimated_top_level_copilot_prompts"] += 1
                else:
                    summary["estimated_followup_copilot_turns"] += 1

            content = msg.get("content") or []
            if any(isinstance(block, dict) and block.get("type") == "toolCall" for block in content):
                summary["tool_use_turns"] += 1

        elif role == "user":
            summary["user_messages"] += 1
        elif role == "toolResult":
            summary["tool_result_messages"] += 1

        previous_role = role

    return summary


def aggregate(summaries):
    agg = {
        "files": len(summaries),
        "assistant_messages": 0,
        "user_messages": 0,
        "tool_result_messages": 0,
        "tool_use_turns": 0,
        "estimated_top_level_copilot_prompts": 0,
        "estimated_followup_copilot_turns": 0,
        "providers": Counter(),
        "models": Counter(),
        "api_types": Counter(),
        "stop_reasons": Counter(),
        "usage": defaultdict(int),
    }
    for s in summaries:
        for k in (
            "assistant_messages",
            "user_messages",
            "tool_result_messages",
            "tool_use_turns",
            "estimated_top_level_copilot_prompts",
            "estimated_followup_copilot_turns",
        ):
            agg[k] += s[k]
        agg["providers"].update(s["providers"])
        agg["models"].update(s["models"])
        agg["api_types"].update(s["api_types"])
        agg["stop_reasons"].update(s["stop_reasons"])
        for uk, uv in s["usage"].items():
            agg["usage"][uk] += uv
    return agg


def print_counter(title, counter):
    print(f"\n{title}:")
    if not counter:
        print("  - none")
        return
    for key, value in counter.most_common():
        print(f"  - {key}: {value}")


def main():
    ap = argparse.ArgumentParser(description="Summarize Ralph/OpenClaw model consumption from session jsonl files")
    ap.add_argument("--session", help="Path to a specific session .jsonl file")
    ap.add_argument("--agent-dir", help="Directory containing session .jsonl files")
    ap.add_argument("--latest", action="store_true", help="If using --agent-dir, only inspect the newest session file")
    args = ap.parse_args()

    paths = []
    if args.session:
        paths = [Path(args.session)]
    elif args.agent_dir:
        paths = list(iter_session_files(Path(args.agent_dir)))
        if args.latest and paths:
            paths = [max(paths, key=lambda p: p.stat().st_mtime)]
    else:
        ap.error("Provide --session or --agent-dir")

    existing = [p for p in paths if p.exists()]
    if not existing:
        raise SystemExit("No session files found")

    summaries = [summarize_file(p) for p in existing]
    agg = aggregate(summaries)

    print("Ralph usage report")
    print("==================")
    print(f"Files scanned: {agg['files']}")
    print(f"Assistant messages: {agg['assistant_messages']}")
    print(f"User messages: {agg['user_messages']}")
    print(f"Tool result messages: {agg['tool_result_messages']}")
    print(f"Tool-use turns: {agg['tool_use_turns']}")
    print(f"Estimated top-level Copilot prompts: {agg['estimated_top_level_copilot_prompts']}")
    print(f"Estimated Copilot follow-up turns: {agg['estimated_followup_copilot_turns']}")

    print("\nToken totals:")
    for key in ("input", "output", "cacheRead", "cacheWrite", "totalTokens", "cost_total"):
        if key in agg["usage"]:
            print(f"  - {key}: {agg['usage'][key]}")

    print_counter("Providers", agg["providers"])
    print_counter("Models", agg["models"])
    print_counter("APIs", agg["api_types"])
    print_counter("Stop reasons", agg["stop_reasons"])

    print("\nNotes:")
    print("  - This is an OpenClaw-side audit from session logs, not official Microsoft Copilot billing.")
    print("  - 'Estimated top-level Copilot prompts' counts assistant Copilot replies that directly follow a user message.")
    print("  - Any tool-use turn or follow-up turn may still correspond to additional upstream model invocations.")


if __name__ == "__main__":
    main()
