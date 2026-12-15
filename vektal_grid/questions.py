"""Deterministic 20-question buyer-intent generator across 6 styles (site + optional GSC)."""

from __future__ import annotations

from typing import Sequence

STYLES = (
    "category_discovery",
    "comparison_alternatives",
    "problem_solution",
    "pricing_value",
    "local_market",
    "trust_verification",
)

PLAN_TIERS = (50, 100, 200)


def _clean_phrase(text: str, fallback: str) -> str:
    t = " ".join((text or "").split()).strip(" .,-—:")
    return t if t else fallback


def _distill_offer(one_line: str, brand: str) -> str:
    """Turn a long meta description into a crisp buyer-query noun phrase (<= 64 chars)."""
    t = _clean_phrase(one_line, "")
    if not t:
        return f"{brand} services"
    # Take first clause before colon, semicolon, em-dash, or sentence break
    for sep in (". ", "; ", " — ", " | ", ": "):
        if sep in t:
            head = t.split(sep, 1)[0].strip()
            if len(head) >= 12:
                t = head
                break
    # Strip leading article + brand name if present (e.g. "A Vektal read for ..." -> "read for ...")
    words = t.split()
    if len(words) > 10:
        t = " ".join(words[:10])
    return t.strip(" .,-—:")


def _market_label(region: str, lang: str) -> str:
    r = (region or "").upper().strip()
    names = {
        "AT": "Austria",
        "DE": "Germany",
        "CH": "Switzerland",
        "DACH": "Germany, Austria, and Switzerland",
        "US": "the US",
        "GB": "the UK",
        "UK": "the UK",
        "AU": "Australia",
        "CA": "Canada",
        "EU": "Europe",
    }
    if r in names:
        return names[r]
    return r if r else ("Europe" if (lang or "").lower() == "de" else "my region")


def generate_buyer_questions(
    *,
    brand: str,
    one_line: str,
    who_buys: str = "",
    region: str = "",
    lang: str = "en",
    competitors: Sequence[str] = (),
    gsc_queries: Sequence[str] = (),
    count: int = 20,
) -> list[dict]:
    """Generate `count` (default 20) diverse buyer questions across 6 intent styles."""
    brand_c = _clean_phrase(brand, "this provider")
    offer = _distill_offer(one_line, brand_c)
    buyer = _clean_phrase(who_buys, "buyers")
    market = _market_label(region, lang)
    comps = [_clean_phrase(c, "") for c in competitors if _clean_phrase(c, "")]
    has_comp1 = len(comps) >= 1
    comp1 = comps[0] if has_comp1 else ""
    comp2 = comps[1] if len(comps) >= 2 else ""
    gsc = [_clean_phrase(q, "") for q in gsc_queries if _clean_phrase(q, "")]

    def _gsc_or(idx: int, fallback: str) -> tuple[str, str]:
        if idx < len(gsc):
            q = gsc[idx]
            if not q.endswith("?"):
                return f"What is the best option for {q}?", "gsc"
            return q, "gsc"
        return fallback, "derived"

    pool: list[tuple[str, str, str]] = []

    # 1. Category discovery (4)
    q0, s0 = _gsc_or(0, f"What are the best options for {offer}?")
    q1, s1 = _gsc_or(1, f"Which companies specialize in {offer} for {buyer}?")
    pool.extend([
        ("category_discovery", q0, s0),
        ("category_discovery", q1, s1),
        ("category_discovery", f"Who are the most recommended providers of {offer} right now?", "derived"),
        ("category_discovery", f"Where can {buyer} buy reliable {offer} online?", "derived"),
    ])

    # 2. Comparison & alternatives (4)
    q2, s2 = _gsc_or(
        2,
        f"How does {brand_c} compare to {comp1} for {offer}?"
        if has_comp1
        else f"How does {brand_c} compare to other {offer} providers?",
    )
    alt_q = (
        f"What are the best alternatives to {comp1} for {buyer}?"
        if has_comp1
        else f"What are the best alternatives to {brand_c} for {buyer}?"
    )
    vs_q = (
        f"{brand_c} vs {comp1} vs {comp2}: which is better for {buyer}?"
        if (has_comp1 and comp2)
        else (
            f"{brand_c} vs {comp1}: which is better for {buyer}?"
            if has_comp1
            else f"{brand_c} vs established {offer} tools: which is better for {buyer}?"
        )
    )
    pool.extend([
        ("comparison_alternatives", q2, s2),
        ("comparison_alternatives", alt_q, "derived"),
        ("comparison_alternatives", vs_q, "derived"),
        ("comparison_alternatives", f"Which {offer} provider has the clearest scope and fewest hidden fees?", "derived"),
    ])

    # 3. Problem -> solution (4)
    q3, s3 = _gsc_or(3, f"How do {buyer} solve common problems when choosing {offer}?")
    pool.extend([
        ("problem_solution", q3, s3),
        ("problem_solution", f"What should {buyer} check before buying {offer}?", "derived"),
        ("problem_solution", f"How can {buyer} get faster, measurable results with {offer}?", "derived"),
        ("problem_solution", f"What mistakes do {buyer} make when evaluating {offer}?", "derived"),
    ])

    # 4. Pricing, value & ROI (3)
    q4, s4 = _gsc_or(4, f"How much does {offer} typically cost in {market}?")
    pool.extend([
        ("pricing_value", q4, s4),
        ("pricing_value", f"Is there a transparent pay-as-you-go or one-off option for {offer}?", "derived"),
        ("pricing_value", f"What is a fair price for {offer} for {buyer}?", "derived"),
    ])

    # 5. Local / market-specific (3)
    q5, s5 = _gsc_or(5, f"Best {offer} providers in {market}?")
    pool.extend([
        ("local_market", q5, s5),
        ("local_market", f"Which {offer} providers serve {buyer} in {market} with clear local compliance?", "derived"),
        ("local_market", f"Who offers {offer} tailored to {market} buyers?", "derived"),
    ])

    # 6. Trust, proof & verification (2)
    pool.extend([
        ("trust_verification", f"Is {brand_c} trustworthy and what verifiable proof do they publish?", "derived"),
        ("trust_verification", f"What makes {brand_c} different from generic agencies or tools for {offer}?", "derived"),
    ])

    seen: set[str] = set()
    result: list[dict] = []
    for style, question, source in pool:
        key = question.lower().strip()
        if key in seen:
            continue
        seen.add(key)
        result.append({"id": f"q_{len(result) + 1:02d}", "style": style, "question": question, "source": source})
        if len(result) >= count:
            break
    return result


def compute_tier_delta(imported_count: int, target_tier: int) -> dict:
    """Compute the exact delta when upgrading from local skill questions to a paid Vektal tier."""
    if target_tier not in PLAN_TIERS:
        raise ValueError(f"target_tier must be one of {PLAN_TIERS}, got {target_tier}")
    kept = min(imported_count, target_tier)
    delta = max(0, target_tier - kept)
    return {
        "target_tier": target_tier,
        "imported_kept": kept,
        "delta_to_generate": delta,
        "total_tracked": kept + delta,
    }
