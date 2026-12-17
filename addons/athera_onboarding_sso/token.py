"""SSO token Athera ERP -> Athera Onboarding. Must stay identical to the verifier in athera-onboarding
`src/lib/sso.ts`. Same construction as athera_insight `token.py`, own prefix and audience:

    aot1.<payload_b64url>.<sig_b64url>

- payload = canonical JSON (sort_keys, separators "," ":", ensure_ascii=True), base64url without "=" padding.
- sig = HMAC-SHA256(key, ASCII("aot1." + payload_b64url)), base64url without padding.
- key = the ASCII bytes of the hex string as stored (not hex-decoded), at least 64 hex characters.
- claims: v, aud, iss, sub (user id), name, iat, exp (= iat + 60), jti, and pm = true only for a member of the group
  Athera Onboarding PM (absent otherwise, so a consultant token is unchanged). No login or email (data minimisation).

Pure functions (no ORM) so a fixed test vector covers the format on both sides.
"""

import base64
import hashlib
import hmac
import json
import re

PREFIX = "aot1"
AUDIENCE = "athera-onboarding"
ISSUER = "athera-erp"
TTL_SECONDS = 60
MAX_NAME = 64
_KEY_RE = re.compile(r"[0-9a-fA-F]{64,}")


def b64url(raw):
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def is_valid_key(key):
    return isinstance(key, str) and bool(_KEY_RE.fullmatch(key))


def build_token(key, uid, name, now, jti, pm=False):
    if not is_valid_key(key):
        raise ValueError("invalid key")
    payload = {
        "v": 1,
        "aud": AUDIENCE,
        "iss": ISSUER,
        "sub": int(uid),
        "name": " ".join(str(name or "").split())[:MAX_NAME],
        "iat": int(now),
        "exp": int(now) + TTL_SECONDS,
        "jti": jti,
    }
    if pm:
        payload["pm"] = True
    body = b64url(json.dumps(payload, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii"))
    signing_input = f"{PREFIX}.{body}"
    sig = hmac.new(key.encode("ascii"), signing_input.encode("ascii"), hashlib.sha256).digest()
    return f"{signing_input}.{b64url(sig)}"
