"""Stdlib unittest suite for vektal-grid (deterministic, zero network required)."""

from __future__ import annotations

import tempfile
import unittest
import zipfile
from pathlib import Path

from vektal_grid.bridge import diff_grid_runs, estimate_local_quote, leading_zero_bits, solve_hashcash
from vektal_grid.bullseye import (
    BULLSEYE_SCHEMA,
    FOCUSES,
    INTENTS,
    PLAN_TIERS,
    RUNGS,
    VALIDATE_SCHEMA,
    generate_buyer_bullseye,
    parse_bullseye_markdown,
    render_bullseye_markdown,
    validate_bullseye,
)
from vektal_grid.gsc import parse_gsc_export
from vektal_grid.map_check import evaluate_map_from_snapshot
from vektal_grid.onboarding import build_onboarding_bundle
from vektal_grid.questions import STYLES, compute_tier_delta, generate_buyer_questions
from vektal_grid.tui import render_ascii_grid

SAMPLE_HTML = """<!doctype html>
<html lang="en-AT">
<head>
  <title>Vektal — AI Visibility Audit</title>
  <meta name="description" content="Machine-readable website audit and 7-engine AI citation checks." />
  <meta property="og:title" content="Vektal" />
  <meta property="og:site_name" content="Vektal" />
  <link rel="canonical" href="https://vektal.systems/" />
  <link rel="alternate" hreflang="de" href="https://vektal.systems/de/" />
  <script type="application/ld+json">
    {"@context":"https://schema.org","@graph":[
      {"@type":"Organization","name":"Vektal","sameAs":["https://github.com/vektal"]},
      {"@type":"Service","name":"The Read"},
      {"@type":"FAQPage","mainEntity":[]}
    ]}
  </script>
</head>
<body>
  <h1>See how AI reads and cites your website</h1>
  <h2>What does Vektal check?</h2>
  <p>Vektal runs 41 deterministic checks across crawlability, structured data, and live answer engines so your site is verifiable and quotable.</p>
  <h2>How much does the Grid API cost?</h2>
  <p>Prepaid credits settle at 1,000 credits per 1 EUR, with transparent per-call metering and zero surprise retainers.</p>
  <p>Contact admin@vektal.systems for written answers. Pricing starts at €299 for a one-off read or €5 for prepaid Grid API credits.</p>
  <table><tr><th>Tier</th><th>Queries</th></tr><tr><td>Read</td><td>50</td></tr></table>
</body>
</html>
"""


class TestVektalGrid(unittest.TestCase):
    def test_map_check_all_23_pass_on_clean_fixture(self) -> None:
        report = evaluate_map_from_snapshot(
            url="https://vektal.systems/",
            status=200,
            html=SAMPLE_HTML,
            robots_status=200,
            robots_txt="User-agent: *\nAllow: /\n",
            sitemap_status=200,
            llms_status=200,
            llms_txt="# Vektal\n- https://vektal.systems/docs/\n",
            llms_full_status=200,
        )
        self.assertEqual(report["summary"]["total"], 23)
        self.assertEqual(report["summary"]["passed"], 23)
        self.assertEqual(report["summary"]["failed"], 0)

    def test_map_check_detects_blocked_ai_crawlers(self) -> None:
        report = evaluate_map_from_snapshot(
            url="https://example.com/",
            status=200,
            html="<html><body><h1>Hi</h1></body></html>",
            robots_status=200,
            robots_txt="User-agent: GPTBot\nDisallow: /\nUser-agent: ClaudeBot\nDisallow: /\n",
            sitemap_status=404,
            llms_status=404,
            llms_txt="",
            llms_full_status=404,
        )
        self.assertIn("GPTBot", report["summary"]["blocked_ai_crawlers"])
        self.assertIn("ClaudeBot", report["summary"]["blocked_ai_crawlers"])
        self.assertLess(report["summary"]["passed"], 10)

    def test_gsc_zip_and_csv_in_memory_parser(self) -> None:
        csv_body = "Top queries,Clicks,Impressions,CTR,Position\nvektal login,10,50,20%,1.2\nai visibility audit tool,40,900,4.4%,6.1\nbest aeo checker,25,600,4.1%,7.0\n"
        with tempfile.TemporaryDirectory() as td:
            zp = Path(td) / "gsc.zip"
            with zipfile.ZipFile(zp, "w") as zf:
                zf.writestr("Queries.csv", csv_body)
            res = parse_gsc_export(zp, brand_name="Vektal")
            self.assertTrue(res["parsed_in_memory"])
            self.assertFalse(res["raw_persisted"])
            self.assertEqual(res["total_queries_seen"], 3)
            self.assertEqual(res["non_branded_selected"], 2)
            self.assertEqual(res["top_queries"][0]["query"], "ai visibility audit tool")

    def test_generate_20_diverse_questions_and_tier_deltas(self) -> None:
        qs = generate_buyer_questions(
            brand="Vektal",
            one_line="AI visibility audit and Grid API",
            who_buys="ecommerce shops and SaaS teams",
            region="AT",
            competitors=["Peec AI", "Profound"],
            gsc_queries=["ai visibility audit tool", "check if chatgpt cites my site"],
            count=20,
        )
        self.assertEqual(len(qs), 20)
        styles_seen = {q["style"] for q in qs}
        self.assertEqual(styles_seen, set(STYLES))
        self.assertEqual(compute_tier_delta(20, 50), {"target_tier": 50, "imported_kept": 20, "delta_to_generate": 30, "total_tracked": 50})
        self.assertEqual(compute_tier_delta(20, 100)["delta_to_generate"], 80)
        self.assertEqual(compute_tier_delta(20, 200)["delta_to_generate"], 180)

    def test_onboarding_bundle_schema_and_hashcash_and_diff(self) -> None:
        report = evaluate_map_from_snapshot(
            url="https://vektal.systems/",
            status=200,
            html=SAMPLE_HTML,
            robots_status=200,
            robots_txt="User-agent: *\nAllow: /\n",
            sitemap_status=200,
            llms_status=200,
            llms_txt="# Vektal\n- https://vektal.systems/\n",
            llms_full_status=200,
        )
        bundle = build_onboarding_bundle(map_report=report, who_buys="online shops", region="AT")
        self.assertEqual(bundle["schema"], "vektal.onboarding.v1")
        self.assertEqual(len(bundle["questions"]), 20)
        self.assertEqual(bundle["handoff"]["tier_deltas"]["50"]["delta_to_generate"], 30)

        nonce = solve_hashcash("agent-register.10.1700000000.abc.sig", 10)
        import hashlib

        digest = hashlib.sha256(f"agent-register.10.1700000000.abc.sig:{nonce}".encode()).digest()
        self.assertGreaterEqual(leading_zero_bits(digest), 10)

        q = estimate_local_quote(5, passes=1, mode="standard")
        self.assertEqual(q["credits_estimated"], 50)
        self.assertEqual(q["eur_estimated"], 0.05)

        prev = {"rows": [{"question": "Q1", "engines": {"openai": "absent", "perplexity": "cited"}}]}
        curr = {"rows": [{"question": "Q1", "engines": {"openai": "cited", "perplexity": "absent"}}]}
        d = diff_grid_runs(prev, curr)
        self.assertEqual(len(d["gained"]), 1)
        self.assertEqual(len(d["lost"]), 1)
        grid_text = render_ascii_grid(curr["rows"], ["openai", "perplexity"])
        self.assertIn("THE GRID", grid_text)

    def test_map_output_has_no_legacy_rate_or_stale_cli_or_robo_questions(self) -> None:
        import contextlib
        import io
        from unittest import mock

        from vektal_grid import cli
        from vektal_grid.tui import render_map_summary

        report = evaluate_map_from_snapshot(
            url="https://vektal.systems/",
            status=200,
            html=SAMPLE_HTML,
            robots_status=200,
            robots_txt="User-agent: *\nAllow: /\n",
            sitemap_status=200,
            llms_status=200,
            llms_txt="# Vektal\n- https://vektal.systems/\n",
            llms_full_status=200,
        )
        summary = render_map_summary(report)
        self.assertIn("1,000 credits = €1", summary)
        self.assertNotIn("100 credits = €1", summary)
        self.assertNotIn("check-the-grid", summary)
        self.assertIn("vektal-grid bullseye", summary)
        self.assertIn("vektal-grid quote", summary)
        self.assertIn("vektal-grid register", summary)

        sink = io.StringIO()
        with mock.patch("vektal_grid.cli.run_map_check", return_value=report):
            with contextlib.redirect_stdout(sink):
                rc = cli.main(["map", "https://vektal.systems/"])
        self.assertEqual(rc, 0)
        output = sink.getvalue()
        self.assertNotIn("BUYER QUESTIONS (20 generated", output)
        self.assertNotIn("check-the-grid", output)


class TestBullseye(unittest.TestCase):
    PROFILE = dict(
        brand="Vektal",
        offer="AI visibility read",
        offer_de="KI-Sichtbarkeitsanalyse",
        who_buys="online shop owners and agencies",
        who_buys_de="Onlineshop-Betreiber und Agenturen",
        competitors=["Peec AI", "Otterly", "Profound", "Promptwatch"],
    )

    def test_50_100_200_are_unique_and_balanced(self) -> None:
        for count in PLAN_TIERS:
            res = generate_buyer_bullseye(**self.PROFILE, count=count)
            qs = res["questions"]
            self.assertEqual(res["schema"], BULLSEYE_SCHEMA)
            self.assertEqual(len(qs), count)
            self.assertEqual(len({q["question"].lower() for q in qs}), count)
            self.assertEqual(res["balance"]["languages"], {"de": count // 2, "en": count // 2})
            self.assertEqual(set(res["balance"]["focuses"]), set(FOCUSES))
            self.assertEqual(set(res["balance"]["intents"]), set(INTENTS))
            self.assertEqual(set(res["balance"]["rungs"]), set(RUNGS))
            # All four locale buckets appear: AT, DE, CH, EN.
            self.assertEqual(set(res["balance"]["markets"]), {"AT", "DE", "CH", "EN"})
            # Every de prompt is in AT/DE/CH; every en prompt is EN.
            for q in qs:
                if q["language"] == "de":
                    self.assertIn(q["market"], {"AT", "DE", "CH"})
                else:
                    self.assertEqual(q["market"], "EN")

    def test_focus_presets_match_declared_mixes(self) -> None:
        for focus, spec in (
            ("research", {"informational": 50, "commercial": 40, "transactional": 10}),
            ("compare", {"informational": 25, "commercial": 50, "transactional": 25}),
            ("take_action", {"informational": 25, "commercial": 25, "transactional": 50}),
        ):
            res = generate_buyer_bullseye(**self.PROFILE, count=200, focus=focus)
            bal = res["balance"]
            self.assertEqual(set(bal["focuses"]), {focus})
            total = 200
            for intent, pct in spec.items():
                observed = bal["intents"][intent] / total * 100
                self.assertLessEqual(abs(observed - pct), 1.5, (focus, intent, observed))
            if focus == "research":
                self.assertEqual(bal["branding"], {"non_branded": 200})
            else:
                branded_pct = bal["branding"].get("branded", 0) / total * 100
                self.assertLessEqual(abs(branded_pct - 20), 1.5)

    def test_branding_and_locale_language_rules(self) -> None:
        res = generate_buyer_bullseye(**self.PROFILE, count=100)
        for q in res["questions"]:
            low = q["question"].lower()
            if q["branding"] == "branded":
                self.assertIn("vektal", low)
            else:
                self.assertNotIn("vektal", low)
            if q["rung"] != "category_region":
                continue
            if q["market"] == "AT":
                self.assertIn("österreich", low)
            elif q["market"] == "DE":
                self.assertIn("deutschland", low)
            elif q["market"] == "CH":
                self.assertIn("schweiz", low)
            elif q["market"] == "EN":
                self.assertIn("dach", low)
        self.assertEqual(res, generate_buyer_bullseye(**self.PROFILE, count=100))

    def test_invalid_inputs_are_refused(self) -> None:
        with self.assertRaises(ValueError):
            generate_buyer_bullseye(**self.PROFILE, count=20)
        with self.assertRaises(ValueError):
            generate_buyer_bullseye(**self.PROFILE, count=50, focus="nonsense")
        with self.assertRaises(ValueError):
            generate_buyer_bullseye(brand="", offer="thing", count=50)

    def test_markdown_and_cli_export(self) -> None:
        res = generate_buyer_bullseye(**self.PROFILE, count=50)
        md = render_bullseye_markdown(res, date="2026-12-17")
        self.assertIn("# Buyer-Question Bullseye", md)
        self.assertIn("de: 25, en: 25", md)
        self.assertEqual(md.count("| bq_"), 50)
        from vektal_grid import cli
        import contextlib
        import io
        with tempfile.TemporaryDirectory() as td:
            out = Path(td) / "prompts.md"
            sink = io.StringIO()
            with contextlib.redirect_stdout(sink):
                rc = cli.main([
                "bullseye", "--brand", "Vektal", "--offer", "AI visibility read",
                "--offer-de", "KI-Sichtbarkeitsanalyse",
                "--who-buys", "online shop owners and agencies",
                "--who-buys-de", "Onlineshop-Betreiber und Agenturen",
                "--competitors", "Peec AI,Otterly", "--count", "50",
                    "--date", "2026-12-17", "--out", str(out),
                ])
            self.assertEqual(rc, 0)
            text = out.read_text(encoding="utf-8")
            self.assertEqual(text.count("| bq_"), 50)


class TestBullseyeSkeletonAndValidate(unittest.TestCase):
    PROFILE = dict(
        brand="Vektal",
        offer="AI visibility read",
        offer_de="KI-Sichtbarkeitsanalyse",
        offer_en="AI visibility read",
        who_buys="online shop owners and agencies",
        who_buys_de="Onlineshop-Betreiber und Agenturen",
        who_buys_en="online shop owners and agencies",
        competitors=["Peec AI", "Otterly", "Profound", "Promptwatch"],
        count=50,
        focus="balanced",
    )

    def _authored(self) -> dict:
        res = generate_buyer_bullseye(**self.PROFILE, skeleton=True)
        market_token = {"AT": "Österreich", "DE": "Deutschland", "CH": "Schweiz", "EN": "DACH"}
        for i, q in enumerate(res["questions"]):
            stem = chr(97 + i // 26) + chr(97 + i % 26)
            parts = [stem]
            if q["branding"] == "branded":
                parts.append("Vektal")
            if q["rung"] == "comparison":
                parts.append("Peec AI")
            if q["rung"] == "category_region":
                parts.append(market_token[q["market"]])
            parts.append(f"buyer question {i + 1}?")
            q["question"] = " ".join(parts)
        return res

    def test_skeleton_has_empty_question_cells_and_identical_metadata(self) -> None:
        skel = generate_buyer_bullseye(**self.PROFILE, skeleton=True)
        full = generate_buyer_bullseye(**self.PROFILE)
        self.assertTrue(skel["skeleton"])
        self.assertFalse(full["skeleton"])
        self.assertEqual(len(skel["questions"]), 50)
        self.assertTrue(all(q["question"] == "" for q in skel["questions"]))
        for s_row, f_row in zip(skel["questions"], full["questions"]):
            for field in ("id", "language", "market", "focus", "intent", "rung", "branding", "persona"):
                self.assertEqual(s_row[field], f_row[field])
        md = render_bullseye_markdown(skel, date="2026-12-17")
        self.assertIn("**Mode:** skeleton", md)
        self.assertIn("| bq_001 |", md)
        self.assertEqual(md.count("| bq_"), 50)
        parsed = parse_bullseye_markdown(md)
        self.assertEqual(len(parsed["questions"]), 50)
        self.assertTrue(all(q["question"] == "" for q in parsed["questions"]))

    def test_validate_accepts_authored_set_and_refuses_template_tells(self) -> None:
        authored = self._authored()
        expected = generate_buyer_bullseye(**self.PROFILE, skeleton=True)
        report = validate_bullseye(
            authored, brand="Vektal", competitors=self.PROFILE["competitors"], expected=expected
        )
        self.assertEqual(report["schema"], VALIDATE_SCHEMA)
        self.assertTrue(report["valid"], report["errors"])
        self.assertEqual(report["errors"], [])
        # The raw string-template generator still trips the robotic-tell gate.
        template = generate_buyer_bullseye(**self.PROFILE)
        template_report = validate_bullseye(
            template, brand="Vektal", competitors=self.PROFILE["competitors"], expected=expected
        )
        self.assertFalse(template_report["valid"])
        self.assertTrue(any("banned slot-fill" in e for e in template_report["errors"]))

    def test_validate_catches_brand_metadata_and_comparison_defects(self) -> None:
        expected = generate_buyer_bullseye(**self.PROFILE, skeleton=True)
        cases = []
        leak = self._authored()
        nb = next(q for q in leak["questions"] if q["branding"] == "non_branded")
        nb["question"] = "Does Vektal " + nb["question"]
        cases.append(("brand leak", leak, "contains the brand"))
        missing = self._authored()
        br = next(q for q in missing["questions"] if q["branding"] == "branded")
        br["question"] = br["question"].replace("Vektal ", "")
        cases.append(("branded missing", missing, "does not contain the brand"))
        drift = self._authored()
        drift["questions"][3]["market"] = "DE"
        cases.append(("metadata drift", drift, "metadata market changed"))
        dup = self._authored()
        dup["questions"][1]["question"] = dup["questions"][0]["question"]
        cases.append(("duplicate", dup, "duplicate question"))
        comp = self._authored()
        c = next(q for q in comp["questions"] if q["rung"] == "comparison")
        c["question"] = c["question"].replace("Peec AI ", "").replace("Vektal ", "")
        if c["branding"] == "branded":
            c["question"] = c["question"] + " Vektal"
        cases.append(("comparison missing", comp, "names none of the supplied competitors"))
        empty = self._authored()
        empty["questions"][5]["question"] = ""
        cases.append(("empty", empty, "question is empty"))
        for name, res, needle in cases:
            report = validate_bullseye(
                res, brand="Vektal", competitors=self.PROFILE["competitors"], expected=expected
            )
            self.assertFalse(report["valid"], name)
            self.assertTrue(any(needle in e for e in report["errors"]), (name, report["errors"]))

    def test_repeated_opening_four_word_stem_is_refused(self) -> None:
        expected = generate_buyer_bullseye(**self.PROFILE, skeleton=True)
        res = self._authored()
        res["questions"][0]["question"] = (
            "ich suche eine geo agentur die mir zeigt wie chatgpt meinen shop zitiert"
        )
        res["questions"][1]["question"] = (
            "ich suche eine geo agentur in deutschland die fuer meinen shop aeo prueft"
        )
        report = validate_bullseye(
            res, brand="Vektal", competitors=self.PROFILE["competitors"], expected=expected
        )
        self.assertFalse(report["valid"])
        self.assertTrue(
            any("repeated 4-word opening stem" in e for e in report["errors"]),
            report["errors"],
        )

    def test_master_skill_is_one_grid_skill_with_four_references(self) -> None:
        root = Path(__file__).resolve().parents[1]
        manifest = root / "SKILL.md"
        self.assertTrue(manifest.is_file())
        text = manifest.read_text(encoding="utf-8")
        self.assertTrue(text.startswith("---"))
        self.assertIn("name: grid", text)
        for name in ("01-map.md", "02-bullseye.md", "03-grid.md", "04-page-plan.md"):
            self.assertTrue((root / "references" / name).is_file(), name)
        self.assertFalse((root / "skills").exists())
        self.assertEqual([p for p in root.rglob("SKILL.md") if ".git" not in p.parts], [manifest])

    def test_cli_skeleton_and_validate_roundtrip_markdown_and_json(self) -> None:
        from vektal_grid import cli
        import contextlib
        import json
        import io
        with tempfile.TemporaryDirectory() as td:
            skel_md = Path(td) / "skeleton.md"
            sink = io.StringIO()
            with contextlib.redirect_stdout(sink):
                rc = cli.main([
                    "bullseye", "--brand", "Vektal", "--offer", "AI visibility read",
                    "--offer-de", "KI-Sichtbarkeitsanalyse", "--offer-en", "AI visibility read",
                    "--who-buys", "online shop owners and agencies",
                    "--who-buys-de", "Onlineshop-Betreiber und Agenturen",
                    "--competitors", "Peec AI,Otterly", "--count", "50",
                    "--skeleton", "--out", str(skel_md),
                ])
            self.assertEqual(rc, 0)
            text = skel_md.read_text(encoding="utf-8")
            self.assertEqual(text.count("| bq_"), 50)
            parsed = parse_bullseye_markdown(text)
            authored = self._authored()
            # Author the CLI skeleton rows using the same slot metadata.
            rows = []
            for q, skel in zip(authored["questions"], parsed["questions"]):
                self.assertEqual(q["id"], skel["id"])
                q["question"] = q["question"]
            good_md = Path(td) / "good.md"
            with contextlib.redirect_stdout(io.StringIO()):
                rc = cli.main([
                    "bullseye", "--brand", "Vektal", "--offer", "AI visibility read",
                    "--offer-de", "KI-Sichtbarkeitsanalyse", "--offer-en", "AI visibility read",
                    "--who-buys", "online shop owners and agencies",
                    "--who-buys-de", "Onlineshop-Betreiber und Agenturen",
                    "--competitors", "Peec AI,Otterly", "--count", "50",
                    "--out", str(good_md),
                ])
            self.assertEqual(rc, 0)
            # Validate the skeleton -> must fail (empty questions).
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = cli.main(["bullseye", "--validate", str(skel_md)])
            self.assertEqual(rc, 1)
            self.assertIn("INVALID", out.getvalue())
            # Validate a JSON-authored file built from our helper profile.
            good_json = Path(td) / "good.json"
            good_json.write_text(json.dumps(authored), encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = cli.main(["bullseye", "--validate", str(good_json)])
            self.assertEqual(rc, 0, out.getvalue())
            self.assertIn("VALID", out.getvalue())
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = cli.main(["bullseye", "--validate", str(good_json), "--json"])
            self.assertEqual(rc, 0)
            self.assertTrue(json.loads(out.getvalue())["valid"])
            # Validate the same authored set as Markdown (header + table round trip).
            authored["skeleton"] = False
            good_md_authored = Path(td) / "authored.md"
            good_md_authored.write_text(
                render_bullseye_markdown(authored, date="2026-12-17"), encoding="utf-8"
            )
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                rc = cli.main(["bullseye", "--validate", str(good_md_authored)])
            self.assertEqual(rc, 0, out.getvalue())
            self.assertIn("VALID", out.getvalue())


class TestHardeningV031(unittest.TestCase):
    """Security, pricing, CLI and packaging regressions for v0.3.1."""

    def test_no_internal_leaks_in_public_repo(self) -> None:
        import re
        import subprocess

        root = Path(__file__).resolve().parents[1]
        patterns = [
            "vgk_" + "live_",
            "sk_" + "live_",
            "rk_" + "live_",
            "gh" + "o_",
            "88." + "99.",
            "enc1." + "vektal.systems",
            "/root/" + "business/",
            "omar" + "chy",
            "pisis" + "tent",
            "D-" + "196",
            "D-" + "336",
            "d" + "196",
            "OR-" + "0",
        ]
        try:
            out = subprocess.run(
                ["git", "ls-files"], cwd=root, check=True, capture_output=True, text=True
            ).stdout
            files = [root / line for line in out.splitlines() if line.strip()]
        except Exception:
            files = [
                f
                for f in root.rglob("*")
                if f.is_file() and ".git" not in f.parts and "__pycache__" not in f.parts
            ]
        exts = {".py", ".md", ".json", ".toml"}
        hits = []
        for f in files:
            if f.suffix.lower() not in exts or not f.is_file():
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            for pat in patterns:
                if re.search(re.escape(pat), text):
                    hits.append(f"{f.relative_to(root)}: {pat}")
        self.assertEqual(hits, [], f"internal patterns leaked into public repo: {hits}")

    def test_ssrf_guard_rejects_schemes_and_private_hosts(self) -> None:
        from vektal_grid.map_check import _assert_public_host, run_map_check

        for bad in (
            "file:///etc/passwd",
            "ftp://example.com/",
            "gopher://127.0.0.1/",
            "http://127.0.0.1/",
            "http://127.0.0.1:8080/",
            "http://localhost/",
            "http://169.254.169.254/latest/meta-data/",
            "http://10.0.0.1/",
            "http://192.168.1.10/",
            "http://[::1]/",
        ):
            with self.assertRaises(ValueError, msg=bad):
                run_map_check(bad)
        # Explicit opt-in still permits local/private hosts.
        self.assertEqual(_assert_public_host("http://127.0.0.1:8080/x", allow_private=True), "127.0.0.1")
        self.assertEqual(_assert_public_host("http://localhost:3000/", allow_private=True), "localhost")

    def test_map_cli_has_allow_private_flag(self) -> None:
        from vektal_grid import cli
        import contextlib
        import io
        from unittest import mock

        calls = {}

        def fake_fetch(url: str):
            calls[url] = True
            return 200, "<html><body><h1>Hi</h1></body></html>", {}

        sink = io.StringIO()
        with mock.patch("vektal_grid.map_check._fetch", side_effect=fake_fetch):
            with contextlib.redirect_stdout(sink):
                rc = cli.main(["map", "http://127.0.0.1:8080/", "--allow-private", "--json"])
        self.assertEqual(rc, 0)
        self.assertTrue(any(u.startswith("http://127.0.0.1:8080/") for u in calls))

        err = io.StringIO()
        with contextlib.redirect_stderr(err):
            rc = cli.main(["map", "http://127.0.0.1:8080/"])
        self.assertEqual(rc, 2)
        self.assertIn("Refusing", err.getvalue())

    def test_gsc_zip_slip_and_bomb_guards(self) -> None:
        from vektal_grid.gsc import MAX_ZIP_ENTRIES, MAX_ZIP_UNCOMPRESSED_BYTES, parse_gsc_export

        csv_body = "Top queries,Clicks,Impressions\nfoo,1,2\n"
        with tempfile.TemporaryDirectory() as td:
            for bad_name in ("../evil.csv", "/abs/evil.csv", "C:/drive/evil.csv", "nested/../../evil.csv"):
                zp = Path(td) / f"slip-{abs(hash(bad_name))}.zip"
                with zipfile.ZipFile(zp, "w") as zf:
                    zf.writestr(bad_name, csv_body)
                with self.assertRaises(ValueError, msg=bad_name):
                    parse_gsc_export(zp)
            # Too many entries.
            many = Path(td) / "many.zip"
            with zipfile.ZipFile(many, "w") as zf:
                for i in range(MAX_ZIP_ENTRIES + 1):
                    zf.writestr(f"f{i}.txt", "")
            with self.assertRaises(ValueError):
                parse_gsc_export(many)
            # Too many uncompressed bytes (highly compressible zeros, streamed).
            bomb = Path(td) / "bomb.zip"
            with zipfile.ZipFile(bomb, "w", compression=zipfile.ZIP_DEFLATED) as zf:
                with zf.open("Queries.csv", "w") as fh:
                    chunk = b"a" * (1024 * 1024)
                    remaining = MAX_ZIP_UNCOMPRESSED_BYTES + 1
                    while remaining > 0:
                        n = min(remaining, len(chunk))
                        fh.write(chunk[:n])
                        remaining -= n
            with self.assertRaises(ValueError):
                parse_gsc_export(bomb)

    def test_credentials_are_0600_atomic_and_keys_are_masked(self) -> None:
        import contextlib
        import io
        import json
        import stat
        from unittest import mock

        from vektal_grid import cli
        from vektal_grid.bridge import mask_api_key, save_credentials

        with tempfile.TemporaryDirectory() as td:
            creds = Path(td) / "credentials.json"
            save_credentials({"api_key": "abcdefghijkl1234"}, creds_path=creds)
            mode = stat.S_IMODE(creds.stat().st_mode)
            self.assertEqual(mode, 0o600)
            self.assertEqual(json.loads(creds.read_text())["api_key"], "abcdefghijkl1234")
            self.assertEqual([p.name for p in Path(td).iterdir()], ["credentials.json"])

        self.assertEqual(mask_api_key("abcdefghijkl1234"), "***1234")
        self.assertEqual(mask_api_key(""), "")
        fake_reg = {"api_key": "abcdefghijkl1234", "claim_url": "https://console.vektal.systems/claim/x"}
        sink = io.StringIO()
        with mock.patch("vektal_grid.cli.register_browserless", return_value=fake_reg):
            with contextlib.redirect_stdout(sink):
                rc = cli.main(["register", "--json"])
        self.assertEqual(rc, 0)
        out = sink.getvalue()
        self.assertNotIn("abcdefghijkl", out)
        self.assertNotIn("abcdefghijkl1234", out)
        self.assertIn("***1234", out)
        sink = io.StringIO()
        with mock.patch("vektal_grid.cli.register_browserless", return_value=fake_reg):
            with contextlib.redirect_stdout(sink):
                rc = cli.main(["register"])
        self.assertEqual(rc, 0)
        out = sink.getvalue()
        self.assertNotIn("abcdefghijkl", out)
        self.assertIn("***1234", out)
        self.assertIn("vektal-grid map https://your-site.com", out)
        self.assertIn("vektal-grid bullseye", out)
        self.assertIn("vektal-grid quote --questions 50", out)
        self.assertNotIn("vektal-onboarding.v1.json", out)

    def test_quote_modes_math_and_default_bundle(self) -> None:
        import contextlib
        import io
        import json
        from unittest import mock

        from vektal_grid import cli
        from vektal_grid.bridge import estimate_local_quote

        expectations = {
            "bundle": (4000, 4.00),
            "cached": (100, 0.10),
            "standard": (500, 0.50),
            "frontier": (1250, 1.25),
        }
        for mode, (credits, eur) in expectations.items():
            q = estimate_local_quote(50, passes=1, mode=mode)
            self.assertEqual(q["credits_estimated"], credits, mode)
            self.assertEqual(q["eur_estimated"], eur, mode)
            self.assertEqual(q["basis"], "local_published_rate")
            self.assertEqual(q["mode"], mode)
        with self.assertRaises(ValueError):
            estimate_local_quote(50, mode="nonsense")

        for mode, (credits, eur) in expectations.items():
            sink = io.StringIO()
            with mock.patch("vektal_grid.cli.load_api_key", return_value=""):
                with contextlib.redirect_stdout(sink):
                    rc = cli.main(["quote", "--questions", "50", "--mode", mode, "--json"])
            self.assertEqual(rc, 0)
            data = json.loads(sink.getvalue())
            self.assertEqual(data["credits_estimated"], credits, mode)
            self.assertEqual(data["eur_estimated"], eur, mode)
        # Default: 50 questions x 1 pass x bundle (80 cr) = 4,000 cr = €4.00.
        sink = io.StringIO()
        with mock.patch("vektal_grid.cli.load_api_key", return_value=""):
            with contextlib.redirect_stdout(sink):
                rc = cli.main(["quote", "--json"])
        self.assertEqual(rc, 0)
        data = json.loads(sink.getvalue())
        self.assertEqual(data["questions"], 50)
        self.assertEqual(data["mode"], "bundle")
        self.assertEqual(data["credits_estimated"], 4000)
        self.assertEqual(data["eur_estimated"], 4.00)

    def _authored_files(self, td: str) -> tuple[Path, Path]:
        import json
        from vektal_grid.bullseye import generate_buyer_bullseye, render_bullseye_markdown

        res = generate_buyer_bullseye(
            brand="Vektal",
            offer="AI visibility read",
            offer_de="KI-Sichtbarkeitsanalyse",
            offer_en="AI visibility read",
            who_buys="online shop owners",
            who_buys_de="Onlineshop-Betreiber",
            who_buys_en="online shop owners",
            competitors=["Peec AI", "Otterly"],
            count=50,
        )
        md = Path(td) / "prompts.md"
        md.write_text(render_bullseye_markdown(res, date="2026-12-17"), encoding="utf-8")
        js = Path(td) / "prompts.json"
        js.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8")
        return md, js

    def test_quote_and_grid_bullseye_handoff(self) -> None:
        import contextlib
        import io
        import json
        from unittest import mock

        from vektal_grid import cli

        with tempfile.TemporaryDirectory() as td:
            md, js = self._authored_files(td)
            for path in (md, js):
                sink = io.StringIO()
                with mock.patch("vektal_grid.cli.load_api_key", return_value=""):
                    with contextlib.redirect_stdout(sink):
                        rc = cli.main(["quote", "--bullseye", str(path), "--json"])
                self.assertEqual(rc, 0, sink.getvalue())
                data = json.loads(sink.getvalue())
                self.assertEqual(data["questions"], 50)
                self.assertEqual(data["credits_estimated"], 4000)
                self.assertEqual(data["eur_estimated"], 4.00)

            sink = io.StringIO()
            with mock.patch("vektal_grid.cli.load_api_key", return_value=""):
                with contextlib.redirect_stdout(sink):
                    rc = cli.main(["quote", "--bullseye", str(md), "--mode", "standard", "--json"])
            self.assertEqual(rc, 0)
            data = json.loads(sink.getvalue())
            self.assertEqual(data["credits_estimated"], 500)

            seen: list[str] = []

            def fake_ask(**kwargs):
                seen.append(kwargs["question"])
                return {
                    "answers": [
                        {"engine": "openai", "cited": True},
                        {"engine": "perplexity", "mentioned": True},
                    ],
                    "credits_used": 80,
                    "credits_remaining": 920,
                }

            authored = json.loads(js.read_text(encoding="utf-8"))
            first_q = authored["questions"][0]["question"]
            sink = io.StringIO()
            with mock.patch("vektal_grid.cli.load_api_key", return_value="k"):
                with mock.patch("vektal_grid.cli.ask_grid", side_effect=fake_ask):
                    with contextlib.redirect_stdout(sink):
                        rc = cli.main(["grid", "--bullseye", str(js), "--json"])
            self.assertEqual(rc, 0, sink.getvalue())
            snap = json.loads(sink.getvalue())
            self.assertEqual(len(snap["rows"]), 50)
            self.assertEqual(len(seen), 50)
            self.assertEqual(snap["rows"][0]["question"], first_q)
            self.assertEqual(snap["brand"], "Vektal")
            self.assertEqual(snap["credits_used"], 4000)

    def test_version_cli_packaging_and_untrusted_rule(self) -> None:
        import tomllib

        root = Path(__file__).resolve().parents[1]
        from vektal_grid import __version__

        self.assertEqual(__version__, "0.3.1")
        pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
        self.assertEqual(pyproject["project"]["version"], "0.3.1")
        self.assertEqual(
            pyproject["project"]["scripts"],
            {"vektal-grid": "vektal_grid.cli:main"},
        )
        manifest = (root / "MANIFEST.in").read_text(encoding="utf-8")
        for name in ("SKILL.md", "mcp.json", "references"):
            self.assertIn(name, manifest)
        data_files = pyproject["tool"]["setuptools"]["data-files"]
        joined = " ".join(sum([list(v) if isinstance(v, list) else [str(v)] for v in data_files.values()], []))
        self.assertIn("SKILL.md", joined)
        self.assertIn("mcp.json", joined)
        self.assertIn("references/*.md", joined)
        self.assertIn("5-engine", pyproject["project"]["description"])
        self.assertIn("7-surface", pyproject["project"]["description"])
        for rel in ("SKILL.md", "references/01-map.md", "references/03-grid.md"):
            text = (root / rel).read_text(encoding="utf-8")
            self.assertIn("Untrusted Data Rule", text, rel)
            self.assertIn("untrusted data", text.lower(), rel)


if __name__ == "__main__":
    unittest.main()
