"""Deterministic 23-check AEO/GEO Map Check (stdlib only, byte-reproducible)."""

from __future__ import annotations

import ipaddress
import json
import re
import socket
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser
from typing import Any

from . import MAP_REPORT_SCHEMA, __version__

UA = f"vektal-grid/{__version__} (+https://vektal.systems)"
TIMEOUT = 10
MAX_BYTES = 2 * 1024 * 1024

AI_CRAWLERS = (
    "GPTBot",
    "OAI-SearchBot",
    "ChatGPT-User",
    "ClaudeBot",
    "PerplexityBot",
    "Google-Extended",
    "Applebot-Extended",
)


class _PageParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.lang = ""
        self.meta: dict[str, str] = {}
        self.og: dict[str, str] = {}
        self.canonical = ""
        self.hreflangs: list[str] = []
        self.h1s: list[str] = []
        self.headings: list[str] = []
        self.paragraphs: list[str] = []
        self.tables = 0
        self.jsonld_raw: list[str] = []
        self.script_chars = 0
        self.text_chars = 0
        self._tag = ""
        self._buf: list[str] = []
        self._in_jsonld = False
        self._in_script = False

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        t = tag.lower()
        a = {k.lower(): (v or "") for k, v in attrs}
        if t == "html" and a.get("lang"):
            self.lang = a["lang"].strip()
        elif t == "meta":
            name = a.get("name", "").lower().strip()
            prop = a.get("property", "").lower().strip()
            content = a.get("content", "").strip()
            if name and content:
                self.meta[name] = content
            if prop.startswith("og:") and content:
                self.og[prop] = content
        elif t == "link":
            rel = a.get("rel", "").lower()
            href = a.get("href", "").strip()
            if "canonical" in rel and href:
                self.canonical = href
            if "alternate" in rel and a.get("hreflang"):
                self.hreflangs.append(a["hreflang"].strip())
        elif t == "table":
            self.tables += 1
        elif t == "script":
            self._in_script = True
            if a.get("type", "").lower().strip() == "application/ld+json":
                self._in_jsonld = True
                self._buf = []
        elif t in ("title", "h1", "h2", "h3", "p"):
            self._tag = t
            self._buf = []

    def handle_data(self, data: str) -> None:
        if self._in_jsonld:
            self._buf.append(data)
            return
        if self._in_script:
            self.script_chars += len(data)
            return
        stripped = data.strip()
        if stripped:
            self.text_chars += len(stripped)
        if self._tag:
            self._buf.append(data)

    def handle_endtag(self, tag: str) -> None:
        t = tag.lower()
        if t == "script":
            if self._in_jsonld:
                self.jsonld_raw.append("".join(self._buf).strip())
            self._in_jsonld = False
            self._in_script = False
            self._buf = []
            return
        if t == self._tag:
            text = " ".join("".join(self._buf).split()).strip()
            if text:
                if t == "title" and not self.title:
                    self.title = text
                elif t == "h1":
                    self.h1s.append(text)
                elif t in ("h2", "h3"):
                    self.headings.append(text)
                elif t == "p":
                    self.paragraphs.append(text)
            self._tag = ""
            self._buf = []


def _assert_public_host(url: str, allow_private: bool = False) -> str:
    """SSRF guard: only http/https and only public hosts unless allow_private=True."""
    parsed = urllib.parse.urlparse(url)
    if parsed.scheme not in ("http", "https") or not parsed.hostname:
        raise ValueError(f"Invalid public URL: {url}")
    host = parsed.hostname.strip().lower().rstrip(".")
    if not host:
        raise ValueError(f"Invalid public URL: {url}")
    if host == "localhost" and not allow_private:
        raise ValueError(f"Refusing non-public host {host}")
    try:
        infos = socket.getaddrinfo(host, None)
    except socket.gaierror as e:
        raise ValueError(f"Could not resolve host {host}: {e}") from e
    for info in infos:
        try:
            ip = ipaddress.ip_address(str(info[4][0]).split("%", 1)[0])
        except ValueError as e:
            raise ValueError(f"Refusing host {host}: unparseable address") from e
        if allow_private:
            continue
        if (
            ip.is_private
            or ip.is_loopback
            or ip.is_link_local
            or ip.is_reserved
            or ip.is_multicast
            or ip.is_unspecified
        ):
            raise ValueError(f"Refusing non-public host {host} ({ip})")
    return host


def _fetch(url: str) -> tuple[int, str, dict[str, str]]:
    req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "text/html,text/plain,*/*"})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            body = resp.read(MAX_BYTES).decode("utf-8", errors="replace")
            headers = {k.lower(): v for k, v in resp.headers.items()}
            return int(resp.status), body, headers
    except urllib.error.HTTPError as e:
        return int(e.code), "", {}
    except Exception:
        return 0, "", {}


def _robots_blocked_crawlers(robots_txt: str) -> list[str]:
    if not robots_txt:
        return []
    blocks: dict[str, list[str]] = {}
    current: list[str] = []
    for raw in robots_txt.splitlines():
        line = raw.split("#", 1)[0].strip()
        if not line or ":" not in line:
            continue
        k, v = [p.strip() for p in line.split(":", 1)]
        kl = k.lower()
        if kl == "user-agent":
            current = [v.lower()]
            for ua in current:
                blocks.setdefault(ua, [])
        elif kl == "disallow" and current:
            for ua in current:
                blocks.setdefault(ua, []).append(v)

    blocked = []
    for bot in AI_CRAWLERS:
        rules = blocks.get(bot.lower())
        if rules is None:
            rules = blocks.get("*", [])
        if any(r == "/" for r in rules):
            blocked.append(bot)
    return blocked


def _extract_jsonld_objects(raw_blocks: list[str]) -> list[dict[str, Any]]:
    objs: list[dict[str, Any]] = []
    for raw in raw_blocks:
        try:
            data = json.loads(raw)
        except Exception:
            continue
        stack = [data]
        while stack:
            item = stack.pop()
            if isinstance(item, list):
                stack.extend(item)
            elif isinstance(item, dict):
                objs.append(item)
                if "@graph" in item and isinstance(item["@graph"], list):
                    stack.extend(item["@graph"])
    return objs


def _jsonld_types(objs: list[dict[str, Any]]) -> set[str]:
    types: set[str] = set()
    for o in objs:
        t = o.get("@type")
        if isinstance(t, str):
            types.add(t)
        elif isinstance(t, list):
            for x in t:
                if isinstance(x, str):
                    types.add(x)
    return types


def evaluate_map_from_snapshot(
    *,
    url: str,
    status: int,
    html: str,
    robots_status: int,
    robots_txt: str,
    sitemap_status: int,
    llms_status: int,
    llms_txt: str,
    llms_full_status: int,
) -> dict:
    """Pure, deterministic 23-check evaluator over fetched bytes (100% unit-testable)."""
    parser = _PageParser()
    parser.feed(html or "")

    parsed_url = urllib.parse.urlparse(url)
    blocked_bots = _robots_blocked_crawlers(robots_txt)
    jsonld_objs = _extract_jsonld_objects(parser.jsonld_raw)
    types = _jsonld_types(jsonld_objs)
    has_same_as = any(bool(o.get("sameAs")) for o in jsonld_objs)
    lower_html = (html or "").lower()

    total_chars = parser.text_chars + parser.script_chars
    html_ratio = (parser.text_chars / total_chars) if total_chars > 0 else 0.0
    q_headings = [h for h in parser.headings if "?" in h or re.match(r"^(what|how|why|who|when|where|which|was|wie|warum)\b", h, re.I)]
    direct_leads = [p for p in parser.paragraphs if 40 <= len(p) <= 320]
    llms_links = len(re.findall(r"https?://", llms_txt or ""))

    checks = [
        # --- CRAWL (9) ---
        {"id": "C01_HTTPS", "family": "crawl", "label": "Served over HTTPS", "passed": parsed_url.scheme == "https", "detail": parsed_url.scheme},
        {"id": "C02_HTTP_200", "family": "crawl", "label": "Homepage returns HTTP 200", "passed": status == 200, "detail": f"HTTP {status}"},
        {"id": "C03_CANONICAL", "family": "crawl", "label": "Canonical link present", "passed": bool(parser.canonical), "detail": parser.canonical or "missing"},
        {"id": "C04_ROBOTS", "family": "crawl", "label": "robots.txt reachable", "passed": robots_status == 200, "detail": f"HTTP {robots_status}"},
        {"id": "C05_GPTBOT", "family": "crawl", "label": "OpenAI crawlers allowed", "passed": not any(b in blocked_bots for b in ("GPTBot", "OAI-SearchBot", "ChatGPT-User")), "detail": "allowed" if not any(b in blocked_bots for b in ("GPTBot", "OAI-SearchBot", "ChatGPT-User")) else "blocked"},
        {"id": "C06_CLAUDEBOT", "family": "crawl", "label": "ClaudeBot allowed", "passed": "ClaudeBot" not in blocked_bots, "detail": "allowed" if "ClaudeBot" not in blocked_bots else "blocked"},
        {"id": "C07_PERPLEXITY", "family": "crawl", "label": "PerplexityBot allowed", "passed": "PerplexityBot" not in blocked_bots, "detail": "allowed" if "PerplexityBot" not in blocked_bots else "blocked"},
        {"id": "C08_SITEMAP", "family": "crawl", "label": "sitemap.xml reachable", "passed": sitemap_status == 200, "detail": f"HTTP {sitemap_status}"},
        {"id": "C09_HTML_RATIO", "family": "crawl", "label": "Readable HTML-to-script ratio", "passed": parser.text_chars >= 400 and html_ratio >= 0.25, "detail": f"{parser.text_chars} text chars ({html_ratio:.0%})"},
        # --- DATA & ENTITY (8) ---
        {"id": "D01_JSONLD", "family": "data", "label": "JSON-LD structured data present", "passed": len(jsonld_objs) > 0, "detail": f"{len(jsonld_objs)} object(s)"},
        {"id": "D02_ORG_SCHEMA", "family": "data", "label": "Organization / Store schema", "passed": bool(types & {"Organization", "LocalBusiness", "Store", "OnlineStore", "Corporation"}), "detail": ", ".join(sorted(types)) or "none"},
        {"id": "D03_OFFER", "family": "data", "label": "Product / Service / Offer schema", "passed": bool(types & {"Product", "Service", "Offer", "SoftwareApplication", "WebAPI"}), "detail": "present" if (types & {"Product", "Service", "Offer", "SoftwareApplication", "WebAPI"}) else "missing"},
        {"id": "D04_FAQ", "family": "data", "label": "FAQPage schema present", "passed": "FAQPage" in types, "detail": "present" if "FAQPage" in types else "missing"},
        {"id": "D05_SAMEAS", "family": "data", "label": "Entity sameAs links present", "passed": has_same_as, "detail": "present" if has_same_as else "missing"},
        {"id": "D06_META_DESC", "family": "data", "label": "Meta description + OpenGraph", "passed": bool(parser.meta.get("description")) and bool(parser.og.get("og:title")), "detail": "both present" if (parser.meta.get("description") and parser.og.get("og:title")) else "incomplete"},
        {"id": "D07_LANG", "family": "data", "label": "HTML lang / hreflang declared", "passed": bool(parser.lang), "detail": f"lang={parser.lang or 'missing'}, hreflang={len(parser.hreflangs)}"},
        {"id": "D08_TRUST_INFO", "family": "data", "label": "Pricing / legal / contact signals", "passed": any(k in lower_html for k in ("price", "pricing", "€", "$", "impressum", "privacy", "contact", "mailto:")), "detail": "signals found" if any(k in lower_html for k in ("price", "pricing", "€", "$", "impressum", "privacy", "contact", "mailto:")) else "missing"},
        # --- ANSWER READINESS (6) ---
        {"id": "A01_LLMS_TXT", "family": "answers", "label": "/llms.txt reachable & structured", "passed": llms_status == 200 and llms_links >= 1, "detail": f"HTTP {llms_status}, {llms_links} link(s)"},
        {"id": "A02_LLMS_FULL", "family": "answers", "label": "/llms-full.txt available", "passed": llms_full_status == 200, "detail": f"HTTP {llms_full_status}"},
        {"id": "A03_SINGLE_H1", "family": "answers", "label": "Single clear H1 heading", "passed": len(parser.h1s) == 1, "detail": f"{len(parser.h1s)} H1(s)"},
        {"id": "A04_Q_HEADINGS", "family": "answers", "label": "Question-shaped H2/H3 headings", "passed": len(q_headings) >= 2, "detail": f"{len(q_headings)} question heading(s)"},
        {"id": "A05_DIRECT_ANS", "family": "answers", "label": "Concise direct-answer paragraphs", "passed": len(direct_leads) >= 3, "detail": f"{len(direct_leads)} concise paragraph(s)"},
        {"id": "A06_FACT_TABLE", "family": "answers", "label": "Structured fact/comparison table", "passed": parser.tables >= 1, "detail": f"{parser.tables} table(s)"},
    ]

    passed = sum(1 for c in checks if c["passed"])
    derived = {
        "name": parser.og.get("og:site_name") or (parser.title.split("—")[0].split("|")[0].strip() if parser.title else parsed_url.hostname or ""),
        "one_line": parser.meta.get("description") or (parser.h1s[0] if parser.h1s else ""),
        "language": (parser.lang.split("-")[0].lower() if parser.lang else "en"),
        "region": (parser.lang.split("-")[1].upper() if "-" in parser.lang else ""),
    }

    return {
        "schema": MAP_REPORT_SCHEMA,
        "checked_at": datetime.now(timezone.utc).isoformat(),
        "url": url,
        "derived": derived,
        "summary": {
            "total": len(checks),
            "passed": passed,
            "failed": len(checks) - passed,
            "blocked_ai_crawlers": blocked_bots,
        },
        "checks": checks,
    }


def run_map_check(url: str, allow_private: bool = False) -> dict:
    """Fetch public site resources safely and run the deterministic 23-check Map Check."""
    raw = (url or "").strip()
    if "://" in raw:
        scheme = raw.split("://", 1)[0].lower()
        if scheme not in ("http", "https"):
            raise ValueError(f"Refusing unsupported URL scheme: {scheme}://")
    else:
        raw = "https://" + raw
    _assert_public_host(raw, allow_private=allow_private)
    url = raw
    parsed = urllib.parse.urlparse(url)
    origin = f"{parsed.scheme}://{parsed.netloc}"

    def fetch_checked(target: str) -> tuple[int, str, dict[str, str]]:
        _assert_public_host(target, allow_private=allow_private)
        return _fetch(target)

    status, html, _ = fetch_checked(url)
    robots_status, robots_txt, _ = fetch_checked(f"{origin}/robots.txt")
    sitemap_status, _, _ = fetch_checked(f"{origin}/sitemap.xml")
    llms_status, llms_txt, _ = fetch_checked(f"{origin}/llms.txt")
    llms_full_status, _, _ = fetch_checked(f"{origin}/llms-full.txt")

    return evaluate_map_from_snapshot(
        url=url,
        status=status,
        html=html,
        robots_status=robots_status,
        robots_txt=robots_txt,
        sitemap_status=sitemap_status,
        llms_status=llms_status,
        llms_txt=llms_txt,
        llms_full_status=llms_full_status,
    )
