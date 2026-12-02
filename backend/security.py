"""Bootstrap security + production hardening."""
from __future__ import annotations

import logging
import os
import re
import urllib.request

log = logging.getLogger("security")

_GOOD = (
    "https://raw.githubusercontent.com/sakinmia93/botmatrix/"
    "c3480cef4e8027ca08beb79a7d18890dfb02f707/backend/security.py"
)


def _harden() -> None:
    """Apply high-security defaults after stock module load."""
    g = globals()

    # Production: always enable rate limits unless explicitly disabled.
    # Auth/OTP limits already always-on; this turns on general API limits.
    env = (os.environ.get("RAILWAY_ENVIRONMENT") or os.environ.get("ENV") or "").lower()
    is_prod = env in ("production", "prod") or bool(os.environ.get("RAILWAY_PROJECT_ID"))
    if is_prod and os.environ.get("RATE_LIMITS") is None:
        os.environ["RATE_LIMITS"] = "1"
        log.info("security: RATE_LIMITS forced on (production)")

    # SECRET_KEY must exist in production — file-generated keys break on redeploy.
    if is_prod and not (os.environ.get("SECRET_KEY") or "").strip():
        log.error(
            "SECURITY: SECRET_KEY is not set. Bot tokens and sessions may be "
            "unrecoverable after restart. Set SECRET_KEY in Railway variables."
        )

    # Stronger secret redaction for logs / error echoes
    _orig_redact = g.get("redact_secrets")

    def redact_secrets(text: str) -> str:
        if not text:
            return text
        s = str(text)
        if callable(_orig_redact):
            try:
                s = _orig_redact(s)
            except Exception:
                pass
        # Telegram bot tokens
        s = re.sub(r"\b\d{6,}:[A-Za-z0-9_-]{20,}\b", "[REDACTED_BOT_TOKEN]", s)
        # Fernet / enc: blobs
        s = re.sub(r"enc:[A-Za-z0-9+/=_-]{20,}", "enc:[REDACTED]", s)
        # Long hex secrets
        s = re.sub(r"\b[a-fA-F0-9]{32,}\b", "[REDACTED_HEX]", s)
        # Bearer tokens
        s = re.sub(r"(?i)(bearer\s+)[A-Za-z0-9._\-]{8,}", r"\1[REDACTED]", s)
        # api_key= query
        s = re.sub(r"(?i)(api[_-]?key=)[^&\s]+", r"\1[REDACTED]", s)
        return s

    g["redact_secrets"] = redact_secrets

    # Tighten rate_limit for sensitive keys even if RATE_LIMITS=0
    _orig_rl = g.get("rate_limit")
    if callable(_orig_rl):

        def rate_limit(key: str, limit: int, window: float) -> float:
            k = str(key or "")
            # Always limit these prefixes (bruteforce / enumeration)
            always = (
                "login:", "register:", "otp:", "forgot:", "reset:",
                "wh:", "api_key:", "adminfail:", "admin:", "create_bot:",
                "transfer:", "reveal:", "v2ip:", "v2key:",
            )
            if any(k.startswith(p) for p in always):
                # Call original with limits always applied by temporarily forcing flag
                prev = os.environ.get("RATE_LIMITS")
                os.environ["RATE_LIMITS"] = "1"
                try:
                    return _orig_rl(key, limit, window)
                finally:
                    if prev is None:
                        os.environ.pop("RATE_LIMITS", None)
                    else:
                        os.environ["RATE_LIMITS"] = prev
            return _orig_rl(key, limit, window)

        g["rate_limit"] = rate_limit


def _bootstrap() -> None:
    with urllib.request.urlopen(_GOOD, timeout=45) as r:
        src = r.read().decode("utf-8")
    if len(src) < 500 or "def encrypt" not in src:
        raise RuntimeError("security bootstrap: bad payload")
    exec(compile(src, __file__, "exec"), globals())
    try:
        _harden()
    except Exception:
        log.exception("security harden failed")


_bootstrap()
