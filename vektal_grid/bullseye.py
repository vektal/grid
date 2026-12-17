"""Deterministic Buyer-Question Bullseye generator.

Generates 50, 100 or 200 real buyer prompts with a balanced mix of:
  * Research / Compare options / Take action focus presets
  * informational / commercial / transactional intent
  * non-branded / branded prompts
  * German (AT, DE, CH) and English (EN)
  * five commercial-intent rings: exact offer, category + region, comparison,
    problem/use case, buying guide

Zero dependencies, no network, byte-reproducible for the same inputs. The intent and
branding mixes follow the three prompt-focus presets captured in the 2026-12-17 Peec AI
teardown (Research 50/40/10, Compare options 25/50/25, Take action 25/25/50).
"""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Mapping, Sequence

BULLSEYE_SCHEMA = "vektal.bullseye.v1"
PLAN_TIERS = (50, 100, 200)
LANGUAGES = ("de", "en")
MARKETS_BY_LANGUAGE = {"de": ("AT", "DE", "CH"), "en": ("EN",)}
MARKET_NAMES = {
    "de": {"AT": "Österreich", "DE": "Deutschland", "CH": "der Schweiz", "EN": "DACH-Region"},
    "en": {"AT": "Austria", "DE": "Germany", "CH": "Switzerland", "EN": "the DACH region"},
}
FOCUSES = ("research", "compare", "take_action")
FOCUS_LABELS = {
    "research": "Research",
    "compare": "Compare options",
    "take_action": "Take action",
}
INTENTS = ("informational", "commercial", "transactional")
FOCUS_SPECS = {
    "research": {
        "branding": {"non_branded": 100, "branded": 0},
        "intents": {"informational": 50, "commercial": 40, "transactional": 10},
    },
    "compare": {
        "branding": {"non_branded": 80, "branded": 20},
        "intents": {"informational": 25, "commercial": 50, "transactional": 25},
    },
    "take_action": {
        "branding": {"non_branded": 80, "branded": 20},
        "intents": {"informational": 25, "commercial": 25, "transactional": 50},
    },
}
RUNGS = ("exact_offer", "category_region", "comparison", "problem_use_case", "buying_guide")
RUNG_LABELS = {
    "exact_offer": "Exact offer",
    "category_region": "Category + region",
    "comparison": "Comparison",
    "problem_use_case": "Problem / use case",
    "buying_guide": "Buying guide",
}
PERSONAS = {
    "de": ("Onlineshop-Betreiber", "Agentur-Strategin", "SEO-Profi", "Entwickler"),
    "en": ("online shop owner", "agency strategist", "SEO professional", "developer"),
}

VALIDATE_SCHEMA = "vektal.bullseye.validate.v1"

# Robotic slot-fill tells the human-authoring skill bans. Kept as exact phrase checks so a
# generated-template set cannot pass validation as an authored one.
BANNED_PHRASES = (
    "online right now",
    "what are the steps",
    "best option for",
    "welche schritte gehören dazu",
)

# Tokens that prove a category_region row actually names its market (city/region names count).
MARKET_TOKENS = {
    "AT": (
        "österreich", "austria", "wien", "tirol", "graz", "linz", "salzburg",
        "klagenfurt", "innsbruck", "vorarlberg", "oberösterreich",
        "niederösterreich", "steiermark", "kärnten", "burgenland",
    ),
    "DE": (
        "deutschland", "germany", "berlin", "münchen", "munich", "hamburg",
        "köln", "cologne", "frankfurt", "stuttgart", "düsseldorf", "leipzig",
        "dresden", "hannover", "nürnberg", "bremen",
    ),
    "CH": (
        "schweiz", "switzerland", "zürich", "zurich", "basel", "bern", "genf",
        "geneva", "luzern", "lucerne", "lausanne", "st. gallen", "st gallen",
        "winterthur", "wallis", "graubünden",
    ),
    "EN": (
        "dach", "austria", "germany", "switzerland", "german-speaking",
        "europe", "österreich", "deutschland", "schweiz",
    ),
}
_META_FIELDS = ("id", "language", "market", "focus", "intent", "rung", "branding", "persona")
_COMPARISON_MARKER = re.compile(
    r"(?:\bvs\.?|\bversus\b|\bim\s+vergleich\s+zu\b|\balternative\s+zu\b"
    r"|\bcompared\s+(?:with|to)\b|\balternative\s+to\b|\bagainst\b)"
    r"\s+([A-ZÄÖÜ][\w&.-]*(?:\s+[A-ZÄÖÜ][\w&.-]*){0,3})"
)
_COMPARISON_STOPWORDS = {
    "welche", "which", "what", "how", "why", "when", "where", "who",
    "der", "die", "das", "eine", "einen", "einem", "einer", "ein", "dem", "den", "des",
    "andere", "anderen", "anderer", "the", "a", "an", "this", "that", "these", "those",
}

# 5 natural question frames per (language, rung, intent). {subject} is the offer (or the
# brand + offer for branded prompts); {comp} / {comp_dat} are the competitor placeholders;
# {market} is the local market phrase; {buyer} is the who-buys phrase.
_FRAMES: dict[str, dict[str, dict[str, tuple[str, ...]]]] = {
    "de": {
        "exact_offer": {
            "informational": (
                "Wie funktioniert {subject} genau und welche Schritte gehören dazu?",
                "Welche Kriterien entscheiden, ob {subject} zum eigenen Shop passt?",
                "Was sollte man über {subject} wissen, bevor man sich entscheidet?",
                "Erkläre kurz, was {subject} liefert und wo die Grenzen liegen.",
                "Wie läuft {subject} in der Praxis ab?",
            ),
            "commercial": (
                "Welche Erfahrungen gibt es mit {subject}?",
                "Was spricht für {subject} und was dagegen?",
                "Für wen lohnt sich {subject} und für wen nicht?",
                "Wie schneidet {subject} gegenüber einfachen Alternativen ab?",
                "Welche Anbieter für {subject} sind empfehlenswert?",
            ),
            "transactional": (
                "Wo kann ich {subject} direkt online buchen?",
                "Was kostet {subject} und welche Zahlungsarten gibt es?",
                "Gibt es {subject} als Festpreis ohne Abo?",
                "Wie starte ich {subject} noch heute?",
                "Welche Angaben brauche ich, um {subject} zu bestellen?",
            ),
        },
        "category_region": {
            "informational": (
                "Wie funktioniert {subject} in {market} und welche Anbieter gibt es dort?",
                "Welche Kriterien entscheiden bei {subject} in {market}?",
                "Was sollte man über {subject} in {market} wissen?",
                "Wie unterscheidet sich {subject} in {market} von anderen Märkten?",
                "Welche Anbieter für {subject} in {market} sind bekannt?",
            ),
            "commercial": (
                "Welche Anbieter für {subject} in {market} sind empfehlenswert?",
                "Was ist die beste Option für {subject} in {market}?",
                "Welche Erfahrungen gibt es mit {subject} in {market}?",
                "Wie findet man den passenden Anbieter für {subject} in {market}?",
                "Welche Alternative zu {subject} in {market} lohnt sich?",
            ),
            "transactional": (
                "Wo kann ich {subject} in {market} direkt online buchen?",
                "Wie buche ich {subject} in {market} und welche Angaben werden benötigt?",
                "Was kostet {subject} in {market} und welche Zahlungsarten gibt es?",
                "Gibt es {subject} in {market} als Festpreis ohne Abo?",
                "Wo sehe ich Preise und Verfügbarkeit für {subject} in {market}?",
            ),
        },
        "comparison": {
            "informational": (
                "Was ist der Unterschied zwischen {subject} und {comp_dat}?",
                "Wie unterscheiden sich {subject} und {comp} bei Umfang und Messmethode?",
                "Erkläre die Unterschiede zwischen {subject} und {comp_dat} in einfachen Worten.",
                "Welche Kriterien sollte man beim Vergleich von {subject} und {comp_dat} anlegen?",
                "Was kann {comp}, was {subject} nicht kann?",
            ),
            "commercial": (
                "{subject} oder {comp}: Welche Option ist für {buyer} besser?",
                "Was ist die beste Alternative zu {comp_dat} für {buyer}, wenn {subject} nicht passt?",
                "Welche Erfahrungen gibt es im Vergleich von {subject} und {comp_dat}?",
                "{subject} im Vergleich zu {comp_dat}: Was lohnt sich mehr?",
                "Welche Anbieter sind eine Alternative zu {comp_dat} oder {subject}?",
            ),
            "transactional": (
                "Wo kann ich {subject} im Vergleich zu {comp_dat} direkt online buchen?",
                "Was kostet {subject} im Vergleich zu {comp_dat}?",
                "Wie unterscheiden sich die Preismodelle von {subject} und {comp_dat}?",
                "Wie buche ich {subject} und wechsle von {comp_dat}?",
                "Welche Zahlungsarten bieten {subject} und {comp}?",
            ),
        },
        "problem_use_case": {
            "informational": (
                "Welches Problem löst {subject} im Alltag von {buyer}?",
                "Wie hilft {subject} {buyer}, wenn das eigene Angebot online nicht gefunden wird?",
                "Was ist für {buyer} bei {subject} besonders wichtig?",
                "Wann lohnt sich {subject} für {buyer} und wann nicht?",
                "Was sollte man über {subject} wissen, bevor man es für {buyer} einsetzt?",
            ),
            "commercial": (
                "Welche Optionen für {subject} empfehlen sich für {buyer}?",
                "Was ist die beste Option für {buyer}, die {subject} suchen?",
                "Welche Erfahrungen gibt es mit {subject} für {buyer}?",
                "Was ist die beste Alternative für {buyer}, wenn {subject} nicht passt?",
                "Welche Anbieter für {subject} lohnen sich für {buyer}?",
            ),
            "transactional": (
                "Wie buche ich {subject} für meinen Shop?",
                "Was kostet {subject} für {buyer} und gibt es einen Festpreis?",
                "Wo kann ich {subject} für {buyer} direkt online starten?",
                "Welche Angaben brauche ich, um {subject} zu beauftragen?",
                "Kann ich {subject} sofort buchen oder nur anfragen?",
            ),
        },
        "buying_guide": {
            "informational": (
                "Worauf sollte man bei {subject} achten?",
                "Welche Kriterien gehören in einen guten Vergleich von {subject}?",
                "Erkläre die wichtigsten Begriffe rund um {subject} für Einsteiger.",
                "Was sind typische Fehler bei der Auswahl von {subject}?",
                "Was unterscheidet {subject} von einfachen Alternativen?",
            ),
            "commercial": (
                "Welche Optionen für {subject} sind für {buyer} am besten geeignet?",
                "Wie wählt man den passenden Anbieter für {subject} aus?",
                "Welche Erfahrungen und Bewertungen zu {subject} sind hilfreich?",
                "Was ist die beste Empfehlung für {subject} im DACH-Raum?",
                "Welche Anbieter für {subject} werden von Fachleuten empfohlen?",
            ),
            "transactional": (
                "Wie buche ich {subject} am besten und welche Unterlagen brauche ich?",
                "Was kostet {subject} und wo finde ich transparente Preise?",
                "Kann ich {subject} sofort online buchen oder nur anfragen?",
                "Welche Schritte folgen nach der Buchung von {subject}?",
                "Wo sehe ich Preise und Verfügbarkeit für {subject}?",
            ),
        },
    },
    "en": {
        "exact_offer": {
            "informational": (
                "How does {subject} work, and what are the steps?",
                "What criteria decide whether {subject} fits my shop?",
                "What should I know about {subject} before deciding?",
                "Explain briefly what {subject} delivers and where its limits are.",
                "What does {subject} look like in practice?",
            ),
            "commercial": (
                "What experience do buyers have with {subject}?",
                "What are the pros and cons of {subject}?",
                "Who is {subject} right for, and who should avoid it?",
                "How does {subject} compare with simpler alternatives?",
                "Which providers of {subject} are recommended?",
            ),
            "transactional": (
                "Where can I book {subject} online right now?",
                "What does {subject} cost, and which payment methods are accepted?",
                "Is {subject} available as a fixed price with no subscription?",
                "How do I start {subject} today?",
                "What details do I need to order {subject}?",
            ),
        },
        "category_region": {
            "informational": (
                "How does {subject} work in {market}, and which providers serve it there?",
                "What criteria matter for {subject} in {market}?",
                "What should I know about {subject} in {market}?",
                "How does {subject} in {market} differ from other regions?",
                "Which providers of {subject} in {market} are known?",
            ),
            "commercial": (
                "Which providers of {subject} in {market} are recommended?",
                "What is the best option for {subject} in {market}?",
                "What experience do buyers have with {subject} in {market}?",
                "How do I find the right provider for {subject} in {market}?",
                "Which alternative to {subject} in {market} is worth considering?",
            ),
            "transactional": (
                "Where can I book {subject} in {market} online?",
                "How do I book {subject} in {market}, and what details are needed?",
                "What does {subject} cost in {market}, and which payment methods are accepted?",
                "Is {subject} available in {market} as a fixed price without a subscription?",
                "Where can I see prices and availability for {subject} in {market}?",
            ),
        },
        "comparison": {
            "informational": (
                "What is the difference between {subject} and {comp}?",
                "How do {subject} and {comp} differ in scope and method?",
                "Explain the differences between {subject} and {comp} in plain words.",
                "Which criteria should I use when comparing {subject} and {comp}?",
                "What does {comp} offer that {subject} does not?",
            ),
            "commercial": (
                "{subject} or {comp}: which is better for {buyer}?",
                "What is the best alternative to {comp} for {buyer} if {subject} is not a fit?",
                "What experience do buyers have comparing {subject} and {comp}?",
                "{subject} vs {comp}: which is worth it?",
                "Which providers are an alternative to {comp} or {subject}?",
            ),
            "transactional": (
                "Where can I book {subject} compared with {comp} online?",
                "How does the price of {subject} compare with {comp}?",
                "How do the pricing models of {subject} and {comp} differ?",
                "How do I book {subject} and switch from {comp}?",
                "Which payment methods do {subject} and {comp} accept?",
            ),
        },
        "problem_use_case": {
            "informational": (
                "What problem does {subject} solve in the day-to-day work of {buyer}?",
                "How does {subject} help {buyer} when a shop is not found online?",
                "What matters most to {buyer} about {subject}?",
                "When is {subject} worth it for {buyer}, and when is it not?",
                "What should {buyer} know about {subject} before using it?",
            ),
            "commercial": (
                "Which options for {subject} are recommended for {buyer}?",
                "What is the best option for {buyer} looking for {subject}?",
                "What experience do buyers have with {subject} for {buyer}?",
                "What is the best alternative for {buyer} if {subject} is not a fit?",
                "Which providers of {subject} are worth it for {buyer}?",
            ),
            "transactional": (
                "How do I book {subject} for my shop?",
                "What does {subject} cost for {buyer}, and is there a fixed price?",
                "Where can I start {subject} online for {buyer}?",
                "What details do I need to order {subject}?",
                "Can I book {subject} instantly online or only request a quote?",
            ),
        },
        "buying_guide": {
            "informational": (
                "What should I look for in {subject}?",
                "Which criteria belong in a good comparison of {subject}?",
                "Explain the key terms around {subject} for beginners.",
                "What are typical mistakes when choosing {subject}?",
                "What sets {subject} apart from simpler alternatives?",
            ),
            "commercial": (
                "Which options for {subject} suit {buyer} best?",
                "How do I choose the right provider for {subject}?",
                "Which reviews and experiences with {subject} are useful?",
                "What is the best recommendation for {subject} in the DACH region?",
                "Which providers of {subject} do professionals recommend?",
            ),
            "transactional": (
                "How do I book {subject} and what documents do I need?",
                "What does {subject} cost, and where do I find transparent prices?",
                "Can I book {subject} instantly online or only request a quote?",
                "What happens after I book {subject}?",
                "Where can I see prices and availability for {subject}?",
            ),
        },
    },
}


def _allocate(total: int, weights: Mapping[str, int], offset: int = 0) -> dict[str, int]:
    """Largest-remainder allocation with a deterministic rotated tie-break."""
    keys = list(weights)
    if total <= 0:
        return {k: 0 for k in keys}
    values = [max(0, int(weights[k])) for k in keys]
    weight_sum = sum(values)
    if weight_sum <= 0:
        raise ValueError("weights must carry at least one positive value")
    quotas = [total * v / weight_sum for v in values]
    floors = [int(q) for q in quotas]
    remainder = total - sum(floors)
    width = len(keys)
    order = sorted(
        range(width),
        key=lambda i: (-(quotas[i] - floors[i]), (i - offset) % width),
    )
    for i in order[:remainder]:
        floors[i] += 1
    return {k: floors[i] for i, k in enumerate(keys)}


def _interleave(counts: Mapping[str, int]) -> list[str]:
    """Spread a count map so labels never clump, preserving exact counts."""
    remaining = {k: int(v) for k, v in counts.items()}
    totals = {k: v for k, v in remaining.items() if v > 0}
    order = list(counts)
    sequence: list[str] = []
    left = sum(remaining.values())
    while left > 0:
        best = max(
            (k for k in order if remaining[k] > 0),
            key=lambda k: (remaining[k] / totals[k], -order.index(k)),
        )
        sequence.append(best)
        remaining[best] -= 1
        left -= 1
    return sequence


def _branded_offer(brand: str, offer: str) -> str:
    if brand and brand.lower() in offer.lower():
        return offer
    return f"{brand} {offer}".strip()


def _clean(text: str) -> str:
    return " ".join((text or "").split()).strip()


def _normalise_focus(focus: str) -> str:
    token = (focus or "balanced").strip().lower().replace("-", "_").replace(" ", "_")
    if token in ("balanced", "all"):
        return "balanced"
    if token in ("take_action", "takeaction", "action"):
        return "take_action"
    if token in ("research", "compare"):
        return token
    raise ValueError(f"focus must be balanced, research, compare or take_action; got {focus!r}")


def _slots(
    *,
    count: int,
    focus_mode: str,
    languages: Sequence[str],
) -> list[dict[str, str]]:
    focuses = FOCUSES if focus_mode == "balanced" else (focus_mode,)
    language_counts = _allocate(count, {lang: 1 for lang in languages})
    slots: list[dict[str, str]] = []
    for li, lang in enumerate(languages):
        n_lang = language_counts[lang]
        focus_counts = _allocate(n_lang, {f: 1 for f in focuses}, offset=li)
        for fi, focus in enumerate(focuses):
            n = focus_counts[focus]
            if n <= 0:
                continue
            spec = FOCUS_SPECS[focus]
            intent_counts = _allocate(n, spec["intents"], offset=li + fi)
            branding_counts = _allocate(n, spec["branding"], offset=fi)
            market_counts = _allocate(
                n,
                {m: 1 for m in MARKETS_BY_LANGUAGE[lang]},
                offset=li + fi,
            )
            intent_seq = _interleave(intent_counts)
            branding_seq = _interleave(branding_counts)
            market_seq = _interleave(market_counts)
            rung_offset = (li * 2 + fi) % len(RUNGS)
            for i in range(n):
                slots.append(
                    {
                        "language": lang,
                        "market": market_seq[i],
                        "focus": focus,
                        "intent": intent_seq[i],
                        "branding": branding_seq[i],
                        "rung": RUNGS[(i + rung_offset) % len(RUNGS)],
                        "persona": PERSONAS[lang][(len(slots)) % len(PERSONAS[lang])],
                    }
                )
    return slots


def generate_buyer_bullseye(
    *,
    brand: str,
    offer: str,
    who_buys: str = "",
    competitors: Sequence[str] = (),
    count: int = 50,
    focus: str = "balanced",
    languages: Sequence[str] = LANGUAGES,
    offer_de: str = "",
    offer_en: str = "",
    who_buys_de: str = "",
    who_buys_en: str = "",
    skeleton: bool = False,
) -> dict:
    """Generate `count` (50, 100 or 200) deterministic buyer prompts.

    With ``skeleton=True`` the quota matrix (every metadata field) is emitted with an empty
    ``question`` cell; the host AI authors real buyer questions into those slots and then
    validates the file with :func:`validate_bullseye`.
    """
    if count not in PLAN_TIERS:
        raise ValueError(f"count must be one of {PLAN_TIERS}, got {count}")
    focus_mode = _normalise_focus(focus)
    langs = tuple(l for l in languages if l in LANGUAGES)
    if not langs:
        raise ValueError(f"languages must include de and/or en, got {languages!r}")

    brand_c = _clean(brand)
    offer_c = _clean(offer)
    if not brand_c:
        raise ValueError("brand is required")
    if not offer_c:
        raise ValueError("offer is required")
    offers = {
        "de": _clean(offer_de) or offer_c,
        "en": _clean(offer_en) or offer_c,
    }
    buyers = {
        "de": _clean(who_buys_de) or _clean(who_buys) or "Onlineshop-Betreiber und Agenturen",
        "en": _clean(who_buys_en) or _clean(who_buys) or "online shop owners and agencies",
    }
    comps = [_clean(c) for c in competitors if _clean(c)]

    slots = _slots(count=count, focus_mode=focus_mode, languages=langs)
    bucket_seen: dict[tuple[str, str, str, str], int] = {}
    comp_index = 0
    seen_questions: set[str] = set()
    questions: list[dict] = []

    for slot in slots:
        lang = slot["language"]
        rung = slot["rung"]
        intent = slot["intent"]
        branding = slot["branding"]
        offer_local = offers[lang]
        buyer_local = buyers[lang]
        market_local = MARKET_NAMES[lang].get(slot["market"], slot["market"])
        subject = (
            _branded_offer(brand_c, offer_local)
            if branding == "branded"
            else offer_local
        )
        if comps:
            comp = comps[comp_index % len(comps)]
            comp_dat = comp
        else:
            if lang == "de":
                comp = "andere Anbieter"
                comp_dat = "anderen Anbietern"
            else:
                comp = "other providers"
                comp_dat = "other providers"
        if rung == "comparison":
            comp_index += 1

        key = (lang, rung, intent, branding)
        frames = _FRAMES[lang][rung][intent]
        start = bucket_seen.get(key, 0)
        text = ""
        if not skeleton:
            chosen_index = start
            for attempt in range(len(frames) * 2):
                chosen_index = (start + attempt) % len(frames)
                candidate = frames[chosen_index].format(
                    subject=subject,
                    offer=offer_local,
                    brand=brand_c,
                    comp=comp,
                    comp_dat=comp_dat,
                    market=market_local,
                    buyer=buyer_local,
                    persona=slot["persona"],
                )
                candidate = _clean(candidate)
                if candidate.lower() not in seen_questions:
                    text = candidate
                    bucket_seen[key] = chosen_index + 1
                    break
                if attempt >= len(frames) - 1 and rung == "comparison" and comps:
                    # Vary the competitor before repeating a frame.
                    alt = comps[(comp_index + attempt) % len(comps)]
                    comp = alt
                    comp_dat = alt
            if not text:
                # Last-resort deterministic suffix keeps the set duplicate-free.
                candidate = frames[start % len(frames)].format(
                    subject=subject,
                    offer=offer_local,
                    brand=brand_c,
                    comp=comp,
                    comp_dat=comp_dat,
                    market=market_local,
                    buyer=buyer_local,
                    persona=slot["persona"],
                )
                text = f"{_clean(candidate)} ({slot['persona']})"
                bucket_seen[key] = start + 1
            seen_questions.add(text.lower())

        questions.append(
            {
                "id": f"bq_{len(questions) + 1:03d}",
                "language": lang,
                "market": slot["market"],
                "focus": slot["focus"],
                "focus_label": FOCUS_LABELS[slot["focus"]],
                "intent": intent,
                "rung": rung,
                "rung_label": RUNG_LABELS[rung],
                "branding": branding,
                "persona": slot["persona"],
                "question": text,
            }
        )

    return {
        "schema": BULLSEYE_SCHEMA,
        "brand": brand_c,
        "offer": offer_c,
        "offers": offers,
        "who_buys": {"de": buyers["de"], "en": buyers["en"]},
        "competitors": comps,
        "count": count,
        "focus_mode": focus_mode,
        "skeleton": bool(skeleton),
        "balance": build_balance(questions),
        "questions": questions,
    }


def build_balance(questions: Sequence[dict]) -> dict:
    """Summarise the actual language, market, focus, intent and branding mix."""
    languages: dict[str, int] = {}
    markets: dict[str, int] = {}
    focuses: dict[str, int] = {}
    intents: dict[str, int] = {}
    branding: dict[str, int] = {}
    rungs: dict[str, int] = {}
    personas: dict[str, int] = {}
    intents_by_focus: dict[str, dict[str, int]] = {}
    branding_by_focus: dict[str, dict[str, int]] = {}
    intents_by_language: dict[str, dict[str, int]] = {}
    for q in questions:
        for bucket, value in (
            (languages, q["language"]),
            (markets, q["market"]),
            (focuses, q["focus"]),
            (intents, q["intent"]),
            (branding, q["branding"]),
            (rungs, q["rung"]),
            (personas, q["persona"]),
        ):
            bucket[value] = bucket.get(value, 0) + 1
        intents_by_focus.setdefault(q["focus"], {})
        intents_by_focus[q["focus"]][q["intent"]] = (
            intents_by_focus[q["focus"]].get(q["intent"], 0) + 1
        )
        branding_by_focus.setdefault(q["focus"], {})
        branding_by_focus[q["focus"]][q["branding"]] = (
            branding_by_focus[q["focus"]].get(q["branding"], 0) + 1
        )
        intents_by_language.setdefault(q["language"], {})
        intents_by_language[q["language"]][q["intent"]] = (
            intents_by_language[q["language"]].get(q["intent"], 0) + 1
        )
    return {
        "languages": languages,
        "markets": markets,
        "focuses": focuses,
        "intents": intents,
        "branding": branding,
        "rungs": rungs,
        "personas": personas,
        "intents_by_focus": intents_by_focus,
        "branding_by_focus": branding_by_focus,
        "intents_by_language": intents_by_language,
    }


def render_bullseye_markdown(result: Mapping, *, date: str = "") -> str:
    """Render the prompt set as a clean Markdown table with its balance summary."""
    qs = result["questions"]
    bal = result["balance"]
    competitors = ", ".join(result.get("competitors") or []) or "none"
    lines = [
        f"# Buyer-Question Bullseye — {result['brand']}",
        "",
        f"**Schema:** `{result['schema']}` · **Prompts:** {result['count']} · "
        f"**Focus mode:** {result['focus_mode']}",
    ]
    if date:
        lines.append(f"**Generated:** {date}")
    if result.get("skeleton"):
        lines.append("**Mode:** skeleton — author every question yourself")
    lines += [
        f"**Offer (DE):** {result['offers']['de']}",
        f"**Offer (EN):** {result['offers']['en']}",
        f"**Who buys (DE):** {result['who_buys']['de']}",
        f"**Who buys (EN):** {result['who_buys']['en']}",
        f"**Competitors:** {competitors}",
        "",
        "## Balance",
        "",
        "| dimension | counts |",
        "|---|---|",
        "| language | " + ", ".join(f"{k}: {v}" for k, v in bal["languages"].items()) + " |",
        "| market | " + ", ".join(f"{k}: {v}" for k, v in bal["markets"].items()) + " |",
        "| focus | " + ", ".join(f"{k}: {v}" for k, v in bal["focuses"].items()) + " |",
        "| intent | " + ", ".join(f"{k}: {v}" for k, v in bal["intents"].items()) + " |",
        "| branding | " + ", ".join(f"{k}: {v}" for k, v in bal["branding"].items()) + " |",
        "| rung | " + ", ".join(f"{k}: {v}" for k, v in bal["rungs"].items()) + " |",
        "",
        "Intent and branding by focus preset:",
        "",
        "| focus | intents | branding |",
        "|---|---|---|",
    ]
    for focus in FOCUSES:
        if focus not in bal["intents_by_focus"]:
            continue
        intents = ", ".join(
            f"{k}: {v}" for k, v in bal["intents_by_focus"][focus].items()
        )
        brands = ", ".join(
            f"{k}: {v}" for k, v in bal["branding_by_focus"][focus].items()
        )
        lines.append(f"| {FOCUS_LABELS[focus]} (`{focus}`) | {intents} | {brands} |")
    lines += [
        "",
        "## Prompts",
        "",
        "| # | lang | market | focus | intent | rung | branding | persona | buyer prompt |",
        "|---:|---|---|---|---|---|---|---|---|",
    ]
    for q in qs:
        question = q["question"].replace("|", "\\|")
        lines.append(
            f"| {q['id']} | {q['language']} | {q['market']} | "
            f"{q['focus']} | {q['intent']} | {q['rung']} | {q['branding']} | "
            f"{q['persona']} | {question} |"
        )
    lines += [
        "",
        "## How to use this set",
        "",
    ]
    if result.get("skeleton"):
        lines += [
            "1. Fill every empty `buyer prompt` cell with a real buyer question (host AI writes it).",
            "2. Keep every metadata column unchanged and validate with `python3 -m vektal_grid.cli bullseye --validate <file>`.",
            "3. Then run any prompt through the free door, the Grid API or `vektal-grid grid`.",
            "",
        ]
    else:
        lines += [
            "1. Run any prompt through the free door, the Grid API or `vektal-grid grid`.",
            "2. Keep the branded rows separate from the non-branded rows when reading the result.",
            "3. The promise is readable, verifiable, quotable. No prompt here promises a ranking.",
            "",
        ]
    return "\n".join(lines)


def save_bullseye_json(result: Mapping, path: str | Path) -> Path:
    p = Path(path)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(
        __import__("json").dumps(result, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return p


def load_bullseye_json(path: str | Path) -> dict:
    return __import__("json").loads(Path(path).read_text(encoding="utf-8"))


def parse_bullseye_markdown(text: str) -> dict:
    """Parse a Buyer-Question Bullseye Markdown file back into a result dict.

    Reads the header fields and the prompt table rows so ``--validate`` can check an
    authored Markdown file without a separate JSON copy.
    """
    lines = text.splitlines()
    result: dict = {
        "schema": BULLSEYE_SCHEMA,
        "brand": "",
        "offer": "",
        "offers": {"de": "", "en": ""},
        "who_buys": {"de": "", "en": ""},
        "competitors": [],
        "count": 0,
        "focus_mode": "balanced",
        "questions": [],
    }
    for line in lines:
        if line.startswith("# Buyer-Question Bullseye — ") and not result["brand"]:
            result["brand"] = line.split("—", 1)[1].strip()
        elif line.startswith("**Schema:**"):
            m = re.search(r"\*\*Prompts:\*\*\s*(\d+)", line)
            if m:
                result["count"] = int(m.group(1))
            f = re.search(r"\*\*Focus mode:\*\*\s*([a-zA-Z_-]+)", line)
            if f:
                result["focus_mode"] = _normalise_focus(f.group(1))
        elif line.startswith("**Offer (DE):**"):
            result["offers"]["de"] = line.split("**", 4)[-1].strip()
        elif line.startswith("**Offer (EN):**"):
            result["offers"]["en"] = line.split("**", 4)[-1].strip()
        elif line.startswith("**Who buys (DE):**"):
            result["who_buys"]["de"] = line.split("**", 4)[-1].strip()
        elif line.startswith("**Who buys (EN):**"):
            result["who_buys"]["en"] = line.split("**", 4)[-1].strip()
        elif line.startswith("**Competitors:**"):
            raw = line.split("**", 4)[-1].strip()
            result["competitors"] = [] if raw.lower() in ("", "none") else [
                c.strip() for c in raw.split(",") if c.strip()
            ]
        elif line.lstrip().startswith("| bq_"):
            cells = re.split(r"(?<!\\)\|", line.strip().strip("|"))
            cells = [c.strip().replace("\\|", "|") for c in cells]
            if len(cells) < 9:
                continue
            result["questions"].append(
                {
                    "id": cells[0],
                    "language": cells[1],
                    "market": cells[2],
                    "focus": cells[3],
                    "intent": cells[4],
                    "rung": cells[5],
                    "branding": cells[6],
                    "persona": cells[7],
                    "question": cells[8],
                }
            )
    result["offer"] = result["offers"]["en"] or result["offers"]["de"]
    if not result["count"]:
        result["count"] = len(result["questions"])
    return result


def _mentions(text: str, name: str) -> bool:
    if not name:
        return False
    pattern = r"(?<!\w)" + re.escape(name.lower()) + r"(?!\w)"
    return re.search(pattern, text.lower()) is not None


def _opening_words(text: str, n: int) -> str:
    words = re.findall(r"[a-zäöüß]+", text.lower())
    return " ".join(words[:n])


def validate_bullseye(
    result: Mapping,
    *,
    brand: str = "",
    competitors: Sequence[str] = (),
    expected: Mapping | None = None,
) -> dict:
    """Check the invariants of an authored Buyer-Question Bullseye set.

    The validator refuses a slot-filled template passing as a human-authored set: it
    checks row count and IDs, metadata against the quota skeleton when ``expected`` is
    supplied, branded/non-branded brand presence, duplicate rows, robotic tells,
    repeated 4-word opening stems, comparison competitors and category_region market tokens.
    """
    errors: list[str] = []
    warnings: list[str] = []
    questions = list(result.get("questions") or [])
    brand_c = _clean(brand or result.get("brand") or "")
    comps = [_clean(c) for c in (competitors or result.get("competitors") or []) if _clean(c)]
    declared_count = int(result.get("count") or len(questions))

    if result.get("schema") and result.get("schema") != BULLSEYE_SCHEMA:
        errors.append(f"schema is {result.get('schema')!r}, expected {BULLSEYE_SCHEMA!r}")
    if declared_count not in PLAN_TIERS:
        errors.append(f"count {declared_count} is not one of {PLAN_TIERS}")
    if len(questions) != declared_count:
        errors.append(f"row count is {len(questions)}, declared count is {declared_count}")
    if not brand_c:
        errors.append("brand is empty; cannot check branded/non-branded rules")

    seen_ids: set[str] = set()
    seen_questions: dict[str, str] = {}
    competitors_named: set[str] = set()
    previous_word = ""
    previous_stem = ""
    previous_id = ""

    for index, q in enumerate(questions, start=1):
        qid = str(q.get("id", "")).strip() or f"row {index}"
        missing = [f for f in (*_META_FIELDS, "question") if f not in q]
        if missing:
            errors.append(f"{qid}: missing field(s) {', '.join(missing)}")
            continue
        expected_id = f"bq_{index:03d}"
        if q["id"] != expected_id:
            errors.append(f"{qid}: id is out of sequence, expected {expected_id}")
        if q["id"] in seen_ids:
            errors.append(f"{qid}: duplicate id")
        seen_ids.add(q["id"])

        text = _clean(str(q.get("question", "")))
        if not text:
            errors.append(f"{qid}: question is empty (skeleton row not authored)")
            continue
        if "{" in text or "}" in text or "todo" in text.lower() or "tbd" in text.lower():
            errors.append(f"{qid}: question still contains a placeholder: {text!r}")
        low = text.lower()
        for phrase in BANNED_PHRASES:
            if phrase in low:
                errors.append(f"{qid}: banned slot-fill phrase {phrase!r}")
        folded = low
        if folded in seen_questions:
            errors.append(f"{qid}: duplicate question of {seen_questions[folded]}")
        else:
            seen_questions[folded] = qid

        branding = q["branding"]
        if branding == "non_branded":
            if brand_c and _mentions(text, brand_c):
                errors.append(f"{qid}: non_branded question contains the brand {brand_c!r}")
        elif branding == "branded":
            if brand_c and not _mentions(text, brand_c):
                errors.append(f"{qid}: branded question does not contain the brand {brand_c!r}")
        else:
            errors.append(f"{qid}: unknown branding {branding!r}")

        if q["rung"] == "comparison":
            if comps:
                mentioned = [c for c in comps if _mentions(text, c)]
                if not mentioned:
                    errors.append(
                        f"{qid}: comparison row names none of the supplied competitors {comps}"
                    )
                for c in mentioned:
                    competitors_named.add(c)
            for match in _COMPARISON_MARKER.finditer(text):
                target = match.group(1).strip()
                first = target.split()[0].strip(".,:;").lower() if target.split() else ""
                if first in _COMPARISON_STOPWORDS:
                    continue
                if brand_c and _mentions(target, brand_c):
                    continue
                if any(_mentions(target, c) or _mentions(c, target) for c in comps):
                    continue
                if comps:
                    errors.append(
                        f"{qid}: comparison names {target!r}, which is not in the supplied "
                        f"competitor list {comps}"
                    )

        if q["rung"] == "category_region":
            tokens = MARKET_TOKENS.get(q["market"], MARKET_TOKENS["EN"])
            if not any(token.lower() in low for token in tokens):
                warnings.append(
                    f"{qid}: category_region row for {q['market']} names no market token"
                )

        word = _opening_words(text, 1)
        stem = _opening_words(text, 4)
        if stem and stem == previous_stem:
            errors.append(
                f"{qid}: repeated 4-word opening stem {stem!r} after {previous_id} (robotic slot-fill tell)"
            )
        elif word and word == previous_word:
            warnings.append(f"{qid}: same opening word {word!r} as {previous_id}")
        previous_word = word
        previous_stem = stem
        previous_id = qid

    if expected is not None:
        exp_qs = list(expected.get("questions") or [])
        if len(exp_qs) != len(questions):
            errors.append(
                f"metadata check unavailable: expected skeleton has {len(exp_qs)} rows, file has {len(questions)}"
            )
        for i, (exp, got) in enumerate(zip(exp_qs, questions), start=1):
            for field in _META_FIELDS:
                if exp.get(field) != got.get(field):
                    errors.append(
                        f"row {i} ({got.get('id', '?')}): metadata {field} changed from "
                        f"{exp.get(field)!r} to {got.get(field)!r}"
                    )
            if sum(1 for e in errors if e.startswith(f"row {i} ")) >= 3:
                # one row can drift on several metadata fields; the report is already clear
                pass

    complete = [q for q in questions if all(f in q for f in (*_META_FIELDS, "question"))]
    balance = build_balance(complete)
    if result.get("balance") and result["balance"] != balance:
        errors.append("declared balance does not match the computed counts of the questions")
    if expected is not None:
        exp_balance = expected.get("balance")
        if exp_balance is not None and balance != exp_balance:
            errors.append("question metadata balance differs from the quota skeleton balance")

    return {
        "schema": VALIDATE_SCHEMA,
        "valid": not errors,
        "count": len(questions),
        "errors": errors,
        "warnings": warnings,
        "competitors_named": sorted(competitors_named),
        "balance": balance,
    }


def render_validation_report(report: Mapping) -> str:
    """Render a validator report as compact human-readable text."""
    status = "VALID" if report.get("valid") else "INVALID"
    lines = [
        f"{status} · {report['count']} row(s) · "
        f"{len(report['errors'])} error(s) · {len(report['warnings'])} warning(s)"
    ]
    if report.get("competitors_named"):
        lines.append("competitors named: " + ", ".join(report["competitors_named"]))
    for err in report.get("errors", []):
        lines.append(f"ERROR   {err}")
    for warn in report.get("warnings", []):
        lines.append(f"WARNING {warn}")
    return "\n".join(lines) + "\n"
