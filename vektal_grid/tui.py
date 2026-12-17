"""Vektal-branded monochrome editorial terminal UI (zero dependencies)."""

from __future__ import annotations

import os
import sys
from typing import Iterable, Sequence

USE_COLOR = sys.stdout.isatty() and not os.environ.get("NO_COLOR")

BOLD = "\033[1m" if USE_COLOR else ""
DIM = "\033[2m" if USE_COLOR else ""
RESET = "\033[0m" if USE_COLOR else ""
GREEN = "\033[32m" if USE_COLOR else ""
RED = "\033[31m" if USE_COLOR else ""
YELLOW = "\033[33m" if USE_COLOR else ""


def rule(char: str = "─", width: int = 72) -> str:
    return char * width


def banner(title: str, subtitle: str = "") -> str:
    lines = [
        rule("━"),
        f"{BOLD}VEKTAL · {title}{RESET}",
    ]
    if subtitle:
        lines.append(f"{DIM}{subtitle}{RESET}")
    lines.append(rule("━"))
    return "\n".join(lines)


def section(title: str) -> str:
    return f"\n{BOLD}{title}{RESET}\n{rule('─', max(len(title), 40))}"


def badge(passed: bool, warn: bool = False) -> str:
    if passed:
        return f"{GREEN}[PASS]{RESET}"
    if warn:
        return f"{YELLOW}[WARN]{RESET}"
    return f"{RED}[FAIL]{RESET}"


def render_map_summary(report: dict) -> str:
    s = report["summary"]
    out = [
        banner(
            "CHECK THE MAP",
            f"{report['url']}  ·  {s['passed']}/{s['total']} checks passed  ·  schema {report['schema']}",
        )
    ]
    for fam in ("crawl", "data", "answers"):
        checks = [c for c in report["checks"] if c["family"] == fam]
        passed = sum(1 for c in checks if c["passed"])
        out.append(section(f"{fam.upper()} ({passed}/{len(checks)})"))
        for c in checks:
            out.append(f"  {badge(c['passed'])} {c['id']:<14} {c['label']:<34} {DIM}{c['detail']}{RESET}")
    out.append(section("NEXT STEP — SEE WHERE YOU SIT ON THE GRID"))
    out.append(
        "  Map checks tell you if machines can read your site (local, €0).\n"
        "  Stage 2 — build a real Buyer-Question Bullseye:\n"
        f"    {BOLD}vektal-grid bullseye --brand \"<Brand>\" --count 50 --skeleton{RESET}\n"
        "  Stage 3 — see whether ChatGPT, Perplexity, Gemini, Claude & Google AI actually cite you:\n"
        f"    {BOLD}vektal-grid quote --onboarding vektal-onboarding.v1.json{RESET}\n"
        "    or connect the hosted MCP: https://vektal.systems/mcp/\n"
        "  1,000 credits = €1 (2 cr cached · 10 cr standard · 25 cr frontier · 80 cr 5-engine bundle) · zero browser signup via `vektal-grid register`."
    )
    return "\n".join(out)


def render_questions(questions: Sequence[dict]) -> str:
    out = [section(f"BUYER QUESTIONS ({len(questions)} generated across 6 intent styles)")]
    by_style: dict[str, list[dict]] = {}
    for q in questions:
        by_style.setdefault(q["style"], []).append(q)
    idx = 1
    for style, items in by_style.items():
        out.append(f"  {BOLD}{style}{RESET}")
        for item in items:
            src = f" {DIM}[{item['source']}]{RESET}" if item.get("source") else ""
            out.append(f"    {idx:2d}. {item['question']}{src}")
            idx += 1
    return "\n".join(out)


def render_ascii_grid(rows: Iterable[dict], engines: Sequence[str]) -> str:
    """Render a compact terminal ASCII Grid: questions × engines (C=cited, M=mentioned, .=absent)."""
    rows = list(rows)
    if not rows:
        return "(no grid rows)"
    short = [e[:6] for e in engines]
    header = f"{'QUESTION':<42} | " + " ".join(f"{s:^6}" for s in short)
    sep = "-" * 42 + "-+-" + "-".join("-" * 6 for _ in short)
    lines = [section("THE GRID  (C = cited · M = mentioned · . = absent)"), header, sep]
    for r in rows:
        q = r["question"]
        if len(q) > 40:
            q = q[:39] + "…"
        cells = []
        eng_map = r.get("engines", {})
        for e in engines:
            st = eng_map.get(e, "absent")
            sym = "C" if st == "cited" else ("M" if st == "mentioned" else ".")
            cells.append(f"{sym:^6}")
        lines.append(f"{q:<42} | " + " ".join(cells))
    return "\n".join(lines)
