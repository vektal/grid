"""Harness-native & TUI mini-onboarding + portable vektal-onboarding.v1.json bundle."""

from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Sequence

from . import DEFAULT_CONSOLE_BASE, ONBOARDING_SCHEMA
from .gsc import GSC_EXPORT_GUIDE, parse_gsc_export
from .map_check import run_map_check
from .questions import PLAN_TIERS, compute_tier_delta, generate_buyer_questions
from .tui import banner, section


def build_onboarding_bundle(
    *,
    map_report: dict,
    name: str = "",
    one_line: str = "",
    language: str = "",
    region: str = "",
    who_buys: str = "",
    competitors: Sequence[str] = (),
    gsc_summary: dict | None = None,
    question_count: int = 20,
) -> dict:
    derived = map_report.get("derived", {})
    shop = {
        "url": map_report["url"],
        "name": (name or derived.get("name") or "").strip(),
        "one_line": (one_line or derived.get("one_line") or "").strip(),
        "language": (language or derived.get("language") or "en").strip(),
        "region": (region or derived.get("region") or "").strip(),
        "who_buys": (who_buys or "").strip(),
        "competitors": [c.strip() for c in competitors if c.strip()],
    }
    gsc_queries = [q["query"] for q in (gsc_summary or {}).get("top_queries", [])]
    questions = generate_buyer_questions(
        brand=shop["name"],
        one_line=shop["one_line"],
        who_buys=shop["who_buys"],
        region=shop["region"],
        lang=shop["language"],
        competitors=shop["competitors"],
        gsc_queries=gsc_queries,
        count=question_count,
    )
    deltas = {str(tier): compute_tier_delta(len(questions), tier) for tier in PLAN_TIERS}
    return {
        "schema": ONBOARDING_SCHEMA,
        "created_at": datetime.now(timezone.utc).isoformat(),
        "shop": shop,
        "map_summary": map_report["summary"],
        "gsc": gsc_summary or {"parsed_in_memory": False, "raw_persisted": False, "top_queries": []},
        "questions": questions,
        "handoff": {
            "console_import_url": f"{DEFAULT_CONSOLE_BASE}/onboarding",
            "tier_deltas": deltas,
            "note": (
                "Import this bundle into your Vektal account to keep all generated questions; "
                "Vektal generates only the delta to reach your chosen 50 / 100 / 200 tier."
            ),
        },
    }


def save_onboarding_bundle(bundle: dict, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(bundle, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return p


def load_onboarding_bundle(path: str | Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def run_interactive_onboarding(initial_url: str = "") -> tuple[dict, dict]:
    """Vektal-branded terminal mini-onboarding matching console.vektal.systems."""
    print(banner("MINI ONBOARDING", "60-second setup · 23 local Map checks · 20 buyer questions · €0"))
    url = initial_url or input("  1. Website URL (e.g. https://example.com): ").strip()
    if not url:
        raise SystemExit("URL is required.")

    print(section("SCANNING SITE (LOCAL, DETERMINISTIC)"))
    report = run_map_check(url)
    d = report["derived"]
    print(f"  Found: {d.get('name') or url}  ({report['summary']['passed']}/{report['summary']['total']} Map checks passed)")

    name = input(f"  2. Brand / shop name [{d.get('name', '')}]: ").strip() or d.get("name", "")
    one_line = input(f"  3. What do you sell in one line? [{d.get('one_line', '')[:60]}]: ").strip() or d.get("one_line", "")
    lang = input(f"  4. Language [{d.get('language', 'en')}]: ").strip() or d.get("language", "en")
    region = input(f"  5. Primary market / country code (e.g. AT, DE, US) [{d.get('region', '')}]: ").strip() or d.get("region", "")
    who_buys = input("  6. Who buys from you? (optional): ").strip()
    comps_raw = input("  7. Top 2-3 competitors, comma-separated (optional): ").strip()
    competitors = [c.strip() for c in comps_raw.split(",") if c.strip()]

    print(section("GOOGLE SEARCH CONSOLE (OPTIONAL · PARSED IN MEMORY ONLY)"))
    gsc_choice = input("  Connect a GSC export? [path to .zip/.csv | 'guide' | Enter to skip]: ").strip()
    gsc_summary = None
    if gsc_choice.lower() in ("guide", "help", "how", "g"):
        print("\n" + GSC_EXPORT_GUIDE)
        gsc_choice = input("  Drop path now (or press Enter to skip): ").strip()
    if gsc_choice:
        gsc_summary = parse_gsc_export(gsc_choice, brand_name=name)
        print(f"  Parsed {gsc_summary['non_branded_selected']} non-branded queries in memory (raw file never saved).")

    bundle = build_onboarding_bundle(
        map_report=report,
        name=name,
        one_line=one_line,
        language=lang,
        region=region,
        who_buys=who_buys,
        competitors=competitors,
        gsc_summary=gsc_summary,
        question_count=20,
    )
    return report, bundle
