"""CLI entrypoints: vektal-grid (map, bullseye, quote, grid, diff, register)."""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from . import BULLSEYE_SCHEMA, DEFAULT_API_BASE, GRID_MATRIX_SCHEMA, __version__
from .bridge import (
    GridAPIError,
    ask_grid,
    diff_grid_runs,
    get_balance,
    load_api_key,
    mask_api_key,
    quote_run,
    register_browserless,
)
from .gsc import GSC_EXPORT_GUIDE, parse_gsc_export
from .map_check import run_map_check
from .onboarding import (
    build_onboarding_bundle,
    load_onboarding_bundle,
    run_interactive_onboarding,
    save_onboarding_bundle,
)
from .bullseye import (
    PLAN_TIERS as BULLSEYE_TIERS,
    generate_buyer_bullseye,
    parse_bullseye_markdown,
    render_bullseye_markdown,
    render_validation_report,
    validate_bullseye,
)
from .questions import compute_tier_delta
from .tui import banner, render_ascii_grid, render_map_summary, render_questions, section


def _load_bullseye_questions(path: str) -> tuple[list[str], dict]:
    """Load exact authored questions from a Bullseye .md or vektal.bullseye.v1 JSON file."""
    p = Path(path)
    if not p.is_file():
        raise ValueError(f"bullseye file not found: {p}")
    raw = p.read_text(encoding="utf-8")
    if p.suffix.lower() == ".json" or raw.lstrip().startswith("{"):
        data = json.loads(raw)
        if not isinstance(data, dict):
            raise ValueError("bullseye JSON must be an object")
        schema = data.get("schema")
        if schema and schema != BULLSEYE_SCHEMA:
            raise ValueError(f"unsupported bullseye schema: {schema!r}")
    else:
        data = parse_bullseye_markdown(raw)
    questions = [
        str(q.get("question") or "").strip()
        for q in (data.get("questions") or [])
        if isinstance(q, dict)
    ]
    questions = [q for q in questions if q]
    if not questions:
        raise ValueError("no authored questions found in bullseye file (fill the skeleton first)")
    return questions, data


def _cmd_map(args: argparse.Namespace) -> int:
    try:
        report = run_map_check(args.url, allow_private=bool(getattr(args, "allow_private", False)))
    except ValueError as exc:
        print(f"map: {exc}", file=sys.stderr)
        return 2
    gsc_summary = None
    if args.gsc_export:
        gsc_summary = parse_gsc_export(args.gsc_export, brand_name=args.name or report["derived"]["name"])
    comps = [c.strip() for c in (args.competitors or "").split(",") if c.strip()]
    bundle = build_onboarding_bundle(
        map_report=report,
        name=args.name or "",
        one_line=args.one_line or "",
        language=args.lang or "",
        region=args.region or "",
        who_buys=args.who_buys or "",
        competitors=comps,
        gsc_summary=gsc_summary,
        question_count=args.questions,
    )
    if args.save_onboarding:
        save_onboarding_bundle(bundle, args.save_onboarding)
    if args.json:
        print(json.dumps({"map_report": report, "onboarding": bundle}, indent=2, ensure_ascii=False))
        return 0
    print(render_map_summary(report))
    if args.save_onboarding:
        print(f"\nSaved portable onboarding bundle -> {args.save_onboarding}")
    return 0


def _cmd_onboard(args: argparse.Namespace) -> int:
    report, bundle = run_interactive_onboarding(args.url or "")
    out = args.out or "vektal-onboarding.v1.json"
    save_onboarding_bundle(bundle, out)
    print(render_map_summary(report))
    print(render_questions(bundle["questions"]))
    print(f"\nSaved portable onboarding bundle -> {out}")
    return 0


def _cmd_register(args: argparse.Namespace) -> int:
    try:
        reg = register_browserless(api_base=args.api_base)
    except GridAPIError as e:
        print(f"Registration failed: {e}", file=sys.stderr)
        return 1
    key = str(reg.get("api_key") or "")
    if args.json:
        redacted = {**reg, "api_key": mask_api_key(key)}
        print(json.dumps(redacted, indent=2))
        return 0
    print(banner("AGENT REGISTERED", "Saved scoped key to ~/.vektal/credentials.json (chmod 600)"))
    if key:
        print(f"  API key   : {mask_api_key(key)}")
    if reg.get("claim_url"):
        print(f"  Claim URL : {reg['claim_url']}")
    print("  Next steps:")
    print("    1. vektal-grid map https://your-site.com")
    print('    2. vektal-grid bullseye --brand "<Brand>" --count 50 --skeleton')
    print("    3. vektal-grid quote --questions 50")
    return 0


def _cmd_quote(args: argparse.Namespace) -> int:
    qs: list[str] = []
    try:
        if args.bullseye:
            authored, _ = _load_bullseye_questions(args.bullseye)
            qs = authored[: args.questions] if args.questions else authored
        elif args.onboarding:
            bundle = load_onboarding_bundle(args.onboarding)
            limit = args.questions or 5
            qs = [q["question"] for q in bundle.get("questions", [])[:limit]]
        elif args.question:
            qs = [args.question]
        else:
            qs = [f"q_{i}" for i in range(args.questions or 50)]
        q = quote_run(
            questions=qs,
            passes=args.passes,
            api_key=load_api_key(),
            api_base=args.api_base,
            mode=args.mode,
        )
    except ValueError as exc:
        print(f"quote: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(q, indent=2))
        return 0
    print(banner("DRY-RUN QUOTE (0 CREDITS)", f"{len(qs)} question(s) · {args.passes} pass(es) · mode {args.mode}"))
    print(f"  Estimated credits : {q.get('credits_estimated', q.get('credits', '?'))}")
    if "eur_estimated" in q:
        print(f"  Estimated EUR     : €{q['eur_estimated']:.2f}  (1,000 credits = €1)")
    return 0


def _cmd_balance(args: argparse.Namespace) -> int:
    key = load_api_key()
    if not key:
        print("No VEKTAL_API_KEY found. Run `vektal-grid register` first.", file=sys.stderr)
        return 1
    data = get_balance(key, api_base=args.api_base)
    print(json.dumps(data, indent=2))
    return 0


def _cmd_grid(args: argparse.Namespace) -> int:
    key = load_api_key()
    if not key:
        print("No VEKTAL_API_KEY found. Run `vektal-grid register` first (2s, zero browser).", file=sys.stderr)
        return 1
    brand = args.brand or ""
    competitors: list[str] = []
    questions: list[str] = []
    if args.bullseye:
        try:
            authored, authored_data = _load_bullseye_questions(args.bullseye)
        except ValueError as exc:
            print(f"grid: {exc}", file=sys.stderr)
            return 2
        brand = brand or str(authored_data.get("brand") or "")
        competitors = competitors or list(authored_data.get("competitors") or [])
        questions = authored[: args.questions] if args.questions else authored
    elif args.onboarding:
        bundle = load_onboarding_bundle(args.onboarding)
        brand = brand or bundle.get("shop", {}).get("name", "")
        competitors = bundle.get("shop", {}).get("competitors", [])
        limit = args.questions or 5
        questions = [q["question"] for q in bundle.get("questions", [])[:limit]]
    elif args.question:
        questions = [args.question]
    else:
        print("Provide --bullseye <file>, --onboarding <file> or --question '<text>'.", file=sys.stderr)
        return 2

    rows = []
    engines_seen: list[str] = []
    total_credits = 0
    remaining = None
    for q in questions:
        try:
            res = ask_grid(
                question=q,
                brand=brand,
                competitors=competitors,
                passes=args.passes,
                api_key=key,
                api_base=args.api_base,
            )
        except GridAPIError as e:
            if e.status == 402:
                print(section("TOP-UP REQUIRED (HTTP 402 · INSUFFICIENT CREDITS)"))
                print(f"  {e.message}")
                if e.topup_url:
                    print(f"  2-click Stripe top-up: {e.topup_url}")
                print("  Once topped up, re-run the exact same command (Idempotency-Key prevents double-billing).")
                return 2
            print(f"Grid API error: {e}", file=sys.stderr)
            return 1

        eng_map: dict[str, str] = {}
        for item in res.get("answers", res.get("routes", [])):
            eng = str(item.get("engine") or item.get("route") or "unknown")
            if eng not in engines_seen:
                engines_seen.append(eng)
            if item.get("cited"):
                eng_map[eng] = "cited"
            elif item.get("mentioned"):
                eng_map[eng] = "mentioned"
            else:
                eng_map[eng] = "absent"
        rows.append({"question": q, "engines": eng_map})
        try:
            total_credits += int(res.get("credits_used") or res.get("total_credits_billed") or 0)
        except (TypeError, ValueError):
            pass
        if "credits_remaining" in res:
            remaining = res["credits_remaining"]

    snapshot = {
        "schema": GRID_MATRIX_SCHEMA,
        "measured_at": datetime.now(timezone.utc).isoformat(),
        "brand": brand,
        "engines": engines_seen,
        "rows": rows,
        "credits_used": total_credits,
        "credits_remaining": remaining,
    }
    if args.save_state:
        p = Path(args.save_state)
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(snapshot, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    if args.json:
        print(json.dumps(snapshot, indent=2, ensure_ascii=False))
        return 0
    print(render_ascii_grid(rows, engines_seen or ["openai", "perplexity", "gemini", "claude", "google"]))
    print(f"\n  credits_used={total_credits}  credits_remaining={remaining if remaining is not None else '?'}")
    return 0


def _cmd_diff(args: argparse.Namespace) -> int:
    prev = json.loads(Path(args.prev).read_text(encoding="utf-8"))
    curr = json.loads(Path(args.curr).read_text(encoding="utf-8"))
    d = diff_grid_runs(prev, curr)
    if args.json:
        print(json.dumps(d, indent=2))
        return 0
    print(banner("GRID DIFF", f"+{len(d['gained'])} gained · -{len(d['lost'])} lost · ={d['unchanged']} unchanged"))
    for g in d["gained"]:
        print(f"  + [{g['engine']}] {g['question']} ({g['from']} -> {g['to']})")
    for l in d["lost"]:
        print(f"  - [{l['engine']}] {l['question']} ({l['from']} -> {l['to']})")
    return 0


def _cmd_import_preview(args: argparse.Namespace) -> int:
    bundle = load_onboarding_bundle(args.onboarding)
    imported = len(bundle.get("questions", []))
    delta = compute_tier_delta(imported, args.tier)
    if args.json:
        print(json.dumps(delta, indent=2))
        return 0
    print(banner("VEKTAL ACCOUNT IMPORT PREVIEW", f"Target tier: {delta['target_tier']} buyer questions"))
    print(f"  Imported from local skill : {delta['imported_kept']} (kept 100%)")
    print(f"  Delta generated by Vektal : +{delta['delta_to_generate']}")
    print(f"  Total tracked in account  : {delta['total_tracked']}")
    print(f"  Import URL                : {bundle.get('handoff', {}).get('console_import_url')}")
    return 0



def _cmd_bullseye(args: argparse.Namespace) -> int:
    if args.validate:
        if args.skeleton:
            print("bullseye: --skeleton and --validate cannot be combined", file=sys.stderr)
            return 2
        path = Path(args.validate)
        if not path.is_file():
            print(f"bullseye: file not found: {path}", file=sys.stderr)
            return 2
        raw = path.read_text(encoding="utf-8")
        if path.suffix.lower() == ".json" or raw.lstrip().startswith("{"):
            result = json.loads(raw)
        else:
            result = parse_bullseye_markdown(raw)
        brand = args.brand or result.get("brand", "")
        offers = result.get("offers") or {}
        buyers = result.get("who_buys") or {}
        offer = args.offer or result.get("offer", "") or offers.get("en") or offers.get("de") or ""
        offer_de = args.offer_de or offers.get("de") or offer
        offer_en = args.offer_en or offers.get("en") or offer
        who_buys = args.who_buys or buyers.get("en") or buyers.get("de") or ""
        who_buys_de = args.who_buys_de or buyers.get("de") or who_buys
        who_buys_en = args.who_buys_en or buyers.get("en") or who_buys
        competitors = [c.strip() for c in (args.competitors or "").split(",") if c.strip()]
        if not competitors:
            competitors = list(result.get("competitors") or [])
        count = args.count or int(result.get("count") or len(result.get("questions") or []))
        focus = args.focus or str(result.get("focus_mode") or "balanced")
        if args.language != "both":
            languages = (args.language,)
        else:
            present = [q.get("language") for q in result.get("questions") or []]
            if present and "de" not in present:
                languages = ("en",)
            elif present and "en" not in present:
                languages = ("de",)
            else:
                languages = ("de", "en")
        try:
            expected = generate_buyer_bullseye(
                brand=brand,
                offer=offer,
                who_buys=who_buys,
                competitors=competitors,
                count=count,
                focus=focus,
                languages=languages,
                offer_de=offer_de,
                offer_en=offer_en,
                who_buys_de=who_buys_de,
                who_buys_en=who_buys_en,
                skeleton=True,
            )
        except ValueError as exc:
            print(f"bullseye: {exc}", file=sys.stderr)
            return 2
        report = validate_bullseye(
            result,
            brand=brand,
            competitors=competitors,
            expected=expected,
        )
        if args.json:
            print(json.dumps(report, indent=2, ensure_ascii=False))
        else:
            print(render_validation_report(report), end="")
        return 0 if report["valid"] else 1

    brand = args.brand
    offer = args.offer
    who_buys = args.who_buys
    competitors = [c.strip() for c in (args.competitors or "").split(",") if c.strip()]
    if args.onboarding:
        bundle = load_onboarding_bundle(args.onboarding)
        shop = bundle.get("shop", {})
        brand = brand or shop.get("name", "")
        offer = offer or shop.get("one_line", "")
        who_buys = who_buys or shop.get("who_buys", "")
        if not competitors:
            competitors = shop.get("competitors", [])
    languages = ("de", "en") if args.language == "both" else (args.language,)
    count = args.count or 50
    focus = args.focus or "balanced"
    try:
        result = generate_buyer_bullseye(
            brand=brand,
            offer=offer,
            who_buys=who_buys,
            competitors=competitors,
            count=count,
            focus=focus,
            languages=languages,
            offer_de=args.offer_de,
            offer_en=args.offer_en,
            who_buys_de=args.who_buys_de,
            who_buys_en=args.who_buys_en,
            skeleton=args.skeleton,
        )
    except ValueError as exc:
        print(f"bullseye: {exc}", file=sys.stderr)
        return 2
    if args.json:
        text = json.dumps(result, indent=2, ensure_ascii=False) + "\n"
    else:
        text = render_bullseye_markdown(result, date=args.date)
    if args.out:
        out = Path(args.out)
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(text, encoding="utf-8")
    print(text, end="" if text.endswith("\n") else "\n")
    return 0

def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog="vektal-grid", description="Vektal Map Check + Grid API CLI")
    p.add_argument("--version", action="version", version=f"vektal-grid {__version__}")
    sub = p.add_subparsers(dest="cmd", required=True)

    pm = sub.add_parser("map", help="Run deterministic 23-check Map Check (local, €0)")
    pm.add_argument("url")
    pm.add_argument("--allow-private", action="store_true", help="Allow local/private hosts (local dev & tests only)")
    pm.add_argument("--name", default="")
    pm.add_argument("--one-line", default="")
    pm.add_argument("--lang", default="")
    pm.add_argument("--region", default="")
    pm.add_argument("--who-buys", default="")
    pm.add_argument("--competitors", default="")
    pm.add_argument("--gsc-export", default="", help="Optional GSC .zip or Queries.csv (parsed in memory)")
    pm.add_argument("--questions", type=int, default=20)
    pm.add_argument("--save-onboarding", default="")
    pm.add_argument("--json", action="store_true")
    pm.set_defaults(func=_cmd_map)

    po = sub.add_parser("onboard", help="Interactive Vektal-branded mini-onboarding + GSC prompt")
    po.add_argument("url", nargs="?", default="")
    po.add_argument("--out", default="vektal-onboarding.v1.json")
    po.set_defaults(func=_cmd_onboard)

    sub.add_parser("gsc-guide", help="Print 3-step Google Search Console export guide").set_defaults(
        func=lambda _: (print(GSC_EXPORT_GUIDE), 0)[1]
    )

    pr = sub.add_parser("register", help="Zero-browser agent registration via Hashcash PoW")
    pr.add_argument("--api-base", default=DEFAULT_API_BASE)
    pr.add_argument("--json", action="store_true")
    pr.set_defaults(func=_cmd_register)

    pq = sub.add_parser("quote", help="Free dry-run credit quote before calling the Grid")
    pq.add_argument("--onboarding", default="")
    pq.add_argument("--bullseye", default="", help="Bullseye .md or vektal.bullseye.v1 .json authored question set")
    pq.add_argument("--question", default="")
    pq.add_argument("--questions", type=int, default=None, help="Question count (default 50, or exact bullseye count)")
    pq.add_argument("--passes", type=int, default=1)
    pq.add_argument("--mode", choices=("bundle", "cached", "standard", "frontier"), default="bundle",
                    help="bundle=80cr (default live 5-engine bundle), cached=2cr, standard=10cr, frontier=25cr")
    pq.add_argument("--api-base", default=DEFAULT_API_BASE)
    pq.add_argument("--json", action="store_true")
    pq.set_defaults(func=_cmd_quote)

    pb = sub.add_parser("balance", help="Check credit balance")
    pb.add_argument("--api-base", default=DEFAULT_API_BASE)
    pb.set_defaults(func=_cmd_balance)

    pg = sub.add_parser("grid", help="Run live multi-engine Grid Check + ASCII Grid")
    pg.add_argument("--onboarding", default="")
    pg.add_argument("--bullseye", default="", help="Bullseye .md or vektal.bullseye.v1 .json authored question set")
    pg.add_argument("--question", default="")
    pg.add_argument("--brand", default="")
    pg.add_argument("--questions", type=int, default=None)
    pg.add_argument("--passes", type=int, default=1)
    pg.add_argument("--save-state", default="")
    pg.add_argument("--api-base", default=DEFAULT_API_BASE)
    pg.add_argument("--json", action="store_true")
    pg.set_defaults(func=_cmd_grid)

    pd = sub.add_parser("diff", help="Diff two saved grid_matrix.v1 run files")
    pd.add_argument("prev")
    pd.add_argument("curr")
    pd.add_argument("--json", action="store_true")
    pd.set_defaults(func=_cmd_diff)

    pi = sub.add_parser("import-preview", help="Preview 20 -> 50/100/200 delta import into Vektal")
    pi.add_argument("--onboarding", required=True)
    pi.add_argument("--tier", type=int, choices=(50, 100, 200), default=50)
    pi.add_argument("--json", action="store_true")
    pi.set_defaults(func=_cmd_import_preview)

    pbe = sub.add_parser(
        "bullseye",
        help="Generate 50/100/200 buyer prompts with Research/Compare/Take-action balance across DE/AT/CH/EN (local, €0)",
    )
    pbe.add_argument("--onboarding", default="", help="Optional vektal-onboarding.v1.json to read the shop profile from")
    pbe.add_argument("--brand", default="", help="Brand or shop name")
    pbe.add_argument("--offer", default="", help="What the business sells (one line)")
    pbe.add_argument("--offer-de", default="", help="German offer phrase (optional)")
    pbe.add_argument("--offer-en", default="", help="English offer phrase (optional)")
    pbe.add_argument("--who-buys", default="", help="Who buys from the business")
    pbe.add_argument("--who-buys-de", default="", help="German buyer phrase (optional)")
    pbe.add_argument("--who-buys-en", default="", help="English buyer phrase (optional)")
    pbe.add_argument("--competitors", default="", help="Comma-separated competitors")
    pbe.add_argument("--count", type=int, choices=BULLSEYE_TIERS, default=None, help="50 | 100 | 200 (default 50)")
    pbe.add_argument("--focus", default=None, help="balanced | research | compare | take-action (default balanced)")
    pbe.add_argument("--language", choices=("both", "de", "en"), default="both")
    pbe.add_argument("--out", default="", help="Write the Markdown or JSON output to this path")
    pbe.add_argument("--date", default="", help="Optional date line for the Markdown output")
    pbe.add_argument("--skeleton", action="store_true", help="Emit only the quota slot matrix with empty question cells")
    pbe.add_argument("--validate", default="", metavar="FILE", help="Validate an authored .md or .json Bullseye set")
    pbe.add_argument("--json", action="store_true")
    pbe.set_defaults(func=_cmd_bullseye)

    return p


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


def main_map(argv: list[str] | None = None) -> int:
    return main(["map", *(sys.argv[1:] if argv is None else argv)])


def main_grid(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    if args and args[0] in ("register", "quote", "balance", "diff", "import-preview", "onboard", "gsc-guide", "map", "bullseye"):
        return main(args)
    return main(["grid", *args])


def main_bullseye(argv: list[str] | None = None) -> int:
    return main(["bullseye", *(sys.argv[1:] if argv is None else argv)])


if __name__ == "__main__":
    raise SystemExit(main())
