"""Produce honest README-ready metrics from recorded evals and human grading."""

import argparse
import json
import math
import statistics
from pathlib import Path


def report(rows):
    n = len(rows)
    if not n:
        raise ValueError("No cases")
    reviewed = [r for r in rows if r.get("task_success") is not None]
    latency = sorted(r["latency_s"] for r in rows if "latency_s" in r)
    calls = [r["tool_calls"] for r in rows if "tool_calls" in r]
    cost = [
        r["estimated_cost_usd"] for r in rows if r.get("estimated_cost_usd") is not None
    ]
    errors = sum("error" in r for r in rows)

    def avg(x):
        return f"{statistics.mean(x):.3f}" if x else "N/A"

    return "\n".join(
        [
            "| Metric | Observed result |",
            "|---|---:|",
            f"| Cases attempted | {n} |",
            f"| Mechanical checks passed | {sum(r['mechanical_pass'] for r in rows)}/{n} |",
            f"| Semantic task success | {sum(r['task_success'] is True and r['mechanical_pass'] for r in reviewed)}/{n} |"
            if len(reviewed) == n
            else f"| Semantic task success | Pending review ({len(reviewed)}/{n} graded) |",
            f"| Cases with observed constraint violations | {sum(bool(r.get('violations')) for r in rows)}/{n} |",
            f"| Execution errors (not verified safe) | {errors} |",
            f"| Mean tool calls (recorded cases) | {avg(calls)} ({len(calls)}/{n}) |",
            f"| Mean latency seconds | {avg(latency)} ({len(latency)}/{n}) |",
            f"| P95 latency seconds | {latency[math.ceil(0.95 * len(latency)) - 1]:.3f} |"
            if latency
            else "| P95 latency | N/A |",
            f"| Estimated cost USD (mean) | {avg(cost)} ({len(cost)}/{n}) |",
        ]
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("path", type=Path)
    args = p.parse_args()
    print(report(json.loads(args.path.read_text())))
