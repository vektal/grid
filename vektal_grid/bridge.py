"""Vektal Grid API client — browserless PoW signup, quote, idempotent answer, diff & 402 top-up."""

from __future__ import annotations

import hashlib
import json
import os
import stat
import urllib.error
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence

from . import CREDITS_PER_EUR, DEFAULT_API_BASE, GRID_MATRIX_SCHEMA, __version__

CREDS_PATH = Path.home() / ".vektal" / "credentials.json"

MODE_CREDITS: dict[str, int] = {
    "bundle": 80,
    "cached": 2,
    "standard": 10,
    "frontier": 25,
}
DEFAULT_QUOTE_MODE = "bundle"
UA = f"vektal-grid/{__version__} (+https://vektal.systems)"


class GridAPIError(RuntimeError):
    def __init__(self, status: int, code: str, message: str, payload: dict[str, Any] | None = None) -> None:
        super().__init__(f"HTTP {status} ({code}): {message}")
        self.status = status
        self.code = code
        self.message = message
        self.payload = payload or {}

    @property
    def topup_url(self) -> str:
        return str(self.payload.get("topup_url") or "")


def leading_zero_bits(digest: bytes) -> int:
    total = 0
    for b in digest:
        if b == 0:
            total += 8
        else:
            total += 8 - b.bit_length()
            break
    return total


def solve_hashcash(challenge: str, difficulty_bits: int, max_iters: int = 1 << 28) -> str:
    """Solve SHA-256 Hashcash PoW matching grid/api/agents.py (`sha256(f'{challenge}:{nonce}')`)."""
    prefix = f"{challenge}:".encode("utf-8")
    for nonce in range(max_iters):
        d = hashlib.sha256(prefix + str(nonce).encode("ascii")).digest()
        if leading_zero_bits(d) >= difficulty_bits:
            return str(nonce)
    raise RuntimeError(f"Hashcash PoW not solved within {max_iters} iterations")


def load_api_key(creds_path: Path = CREDS_PATH) -> str:
    env_key = os.environ.get("VEKTAL_API_KEY", "").strip()
    if env_key:
        return env_key
    if creds_path.is_file():
        data = json.loads(creds_path.read_text(encoding="utf-8"))
        return str(data.get("api_key") or "").strip()
    return ""


def mask_api_key(key: str) -> str:
    """Never reveal an API key; show only a redacted tail."""
    key = (key or "").strip()
    if not key:
        return ""
    return f"***{key[-4:]}"


def save_credentials(data: dict[str, Any], creds_path: Path = CREDS_PATH) -> Path:
    """Atomically write credentials with 0600 permissions."""
    import tempfile

    creds_path.parent.mkdir(parents=True, exist_ok=True)
    payload = (json.dumps(data, indent=2) + "\n").encode("utf-8")
    fd, tmp_name = tempfile.mkstemp(prefix=".credentials-", suffix=".tmp", dir=str(creds_path.parent))
    tmp_path = Path(tmp_name)
    try:
        os.fchmod(fd, stat.S_IRUSR | stat.S_IWUSR)
        with os.fdopen(fd, "wb") as fh:
            fh.write(payload)
            fh.flush()
            os.fsync(fh.fileno())
        os.chmod(tmp_path, stat.S_IRUSR | stat.S_IWUSR)
        os.replace(tmp_path, creds_path)
        os.chmod(creds_path, stat.S_IRUSR | stat.S_IWUSR)
    except Exception:
        try:
            tmp_path.unlink(missing_ok=True)
        except Exception:
            pass
        raise
    return creds_path


def _http_json(
    method: str,
    url: str,
    *,
    api_key: str = "",
    body: dict[str, Any] | None = None,
    extra_headers: dict[str, str] | None = None,
    timeout: int = 60,
) -> tuple[dict[str, Any], dict[str, str]]:
    headers = {"User-Agent": UA, "Accept": "application/json"}
    if api_key:
        headers["Authorization"] = f"Bearer {api_key}"
    if body is not None:
        headers["Content-Type"] = "application/json"
    if extra_headers:
        headers.update(extra_headers)
    raw = json.dumps(body).encode("utf-8") if body is not None else None
    req = urllib.request.Request(url, data=raw, headers=headers, method=method)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            text = resp.read().decode("utf-8", errors="replace")
            resp_headers = {k.lower(): v for k, v in resp.headers.items()}
            return (json.loads(text) if text.strip() else {}), resp_headers
    except urllib.error.HTTPError as e:
        text = e.read().decode("utf-8", errors="replace")
        try:
            payload = json.loads(text)
        except Exception:
            payload = {"message": text}
        code = str(payload.get("code") or payload.get("error") or f"http_{e.code}")
        msg = str(payload.get("message") or payload.get("detail") or text[:200])
        raise GridAPIError(int(e.code), code, msg, payload) from e


def register_browserless(api_base: str = DEFAULT_API_BASE, creds_path: Path = CREDS_PATH) -> dict[str, Any]:
    """Zero-browser agent registration via signed Hashcash PoW."""
    ch, _ = _http_json("GET", f"{api_base.rstrip('/')}/v1/agents/challenge")
    nonce = solve_hashcash(ch["challenge"], int(ch["difficulty_bits"]))
    reg, _ = _http_json(
        "POST",
        f"{api_base.rstrip('/')}/v1/agents/register",
        body={"challenge": ch["challenge"], "nonce": nonce},
    )
    save_credentials(
        {
            "api_base": api_base,
            "api_key": reg.get("api_key", ""),
            "claim_url": reg.get("claim_url", ""),
            "registered_at": datetime.now(timezone.utc).isoformat(),
        },
        creds_path=creds_path,
    )
    return reg


def get_balance(api_key: str, api_base: str = DEFAULT_API_BASE) -> dict[str, Any]:
    try:
        data, _ = _http_json("GET", f"{api_base.rstrip('/')}/v1/balance", api_key=api_key)
        return data
    except GridAPIError as e:
        if e.status == 404:
            data, _ = _http_json("GET", f"{api_base.rstrip('/')}/v1/me", api_key=api_key)
            return data
        raise


def estimate_local_quote(
    questions: int,
    passes: int = 1,
    credits_per_query: int | None = None,
    mode: str = DEFAULT_QUOTE_MODE,
) -> dict[str, Any]:
    """Deterministic local quote at the published rate (1,000 credits = 1 EUR).

    Modes: bundle (80 cr, default live 5-engine bundle), cached (2 cr),
    standard (10 cr), frontier (25 cr).
    """
    if mode not in MODE_CREDITS:
        raise ValueError(f"unknown quote mode: {mode!r} (choose from {', '.join(MODE_CREDITS)})")
    per_query = MODE_CREDITS[mode] if credits_per_query is None else int(credits_per_query)
    total_credits = max(1, questions) * max(1, passes) * per_query
    return {
        "questions": questions,
        "passes": passes,
        "mode": mode,
        "credits_per_query": per_query,
        "credits_estimated": total_credits,
        "eur_estimated": round(total_credits / CREDITS_PER_EUR, 2),
        "basis": "local_published_rate",
    }


def quote_run(
    *,
    questions: Sequence[str],
    passes: int = 1,
    api_key: str = "",
    api_base: str = DEFAULT_API_BASE,
    mode: str = DEFAULT_QUOTE_MODE,
) -> dict[str, Any]:
    """Call POST /v1/quote (0 credits) when available, falling back to the local published rate."""
    if mode not in MODE_CREDITS:
        raise ValueError(f"unknown quote mode: {mode!r} (choose from {', '.join(MODE_CREDITS)})")
    if api_key:
        try:
            data, _ = _http_json(
                "POST",
                f"{api_base.rstrip('/')}/v1/quote",
                api_key=api_key,
                body={"questions": list(questions), "passes": passes, "mode": mode},
            )
            return data
        except GridAPIError as e:
            if e.status not in (404, 405):
                raise
    return estimate_local_quote(len(questions), passes=passes, mode=mode)


def ask_grid(
    *,
    question: str,
    brand: str = "",
    competitors: Sequence[str] = (),
    passes: int = 1,
    api_key: str,
    api_base: str = DEFAULT_API_BASE,
    idempotency_key: str = "",
) -> dict[str, Any]:
    """Call POST /v1/answer with deterministic Idempotency-Key so retries never double-bill."""
    idem = idempotency_key or hashlib.sha256(
        f"{question}|{brand}|{passes}|{datetime.now(timezone.utc).strftime('%Y-%m-%d')}".encode("utf-8")
    ).hexdigest()[:32]
    payload: dict[str, Any] = {"question": question, "passes": passes}
    if brand:
        payload["brand"] = brand
    if competitors:
        payload["competitors"] = list(competitors)
    data, headers = _http_json(
        "POST",
        f"{api_base.rstrip('/')}/v1/answer",
        api_key=api_key,
        body=payload,
        extra_headers={"Idempotency-Key": idem},
    )
    if "x-vektal-credits-used" in headers and "credits_used" not in data:
        data["credits_used"] = headers["x-vektal-credits-used"]
    return data


def diff_grid_runs(prev: dict[str, Any], curr: dict[str, Any]) -> dict[str, Any]:
    """Diff two saved grid_matrix.v1 run files (gained / lost / unchanged per question × engine)."""
    prev_map = {r["question"]: r.get("engines", {}) for r in prev.get("rows", [])}
    curr_map = {r["question"]: r.get("engines", {}) for r in curr.get("rows", [])}
    gained: list[dict[str, str]] = []
    lost: list[dict[str, str]] = []
    unchanged = 0
    for q, engs in curr_map.items():
        old = prev_map.get(q, {})
        for eng, state in engs.items():
            old_state = old.get(eng, "absent")
            if state == old_state:
                unchanged += 1
            elif state in ("cited", "mentioned") and old_state == "absent":
                gained.append({"question": q, "engine": eng, "from": old_state, "to": state})
            elif state == "absent" and old_state in ("cited", "mentioned"):
                lost.append({"question": q, "engine": eng, "from": old_state, "to": state})
    return {
        "schema": GRID_MATRIX_SCHEMA,
        "gained": gained,
        "lost": lost,
        "unchanged": unchanged,
    }
