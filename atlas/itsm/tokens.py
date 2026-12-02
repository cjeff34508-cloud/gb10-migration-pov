"""Approval tokens: HMAC-SHA256 over (approval id, action, canonical args, expiry). Single use is enforced by the ITSM."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import time

TTL_S = 15 * 60
PRIVILEGED_ACTIONS = ("reset_mfa", "unlock_account", "grant_group")


class TokenError(ValueError):
    pass


def secret() -> bytes:
    s = os.environ.get("ATLAS_APPROVAL_SECRET")
    if not s:
        from atlas.gen.client import secret as read_secret

        s = read_secret("ATLAS_APPROVAL_SECRET")
    if not s or len(s) < 32:
        raise TokenError("ATLAS_APPROVAL_SECRET missing or shorter than 32 characters")
    return s.encode()


def args_digest(action: str, args: dict) -> str:
    return hashlib.sha256(json.dumps({"action": action, "args": args}, sort_keys=True).encode()).hexdigest()


def sign(approval_id: str, action: str, args: dict, key: bytes, now: float | None = None) -> str:
    claims = {
        "aid": approval_id,
        "act": action,
        "dig": args_digest(action, args),
        "exp": int((time.time() if now is None else now) + TTL_S),
    }
    body = base64.urlsafe_b64encode(json.dumps(claims, sort_keys=True).encode()).decode()
    mac = hmac.new(key, body.encode(), hashlib.sha256).hexdigest()
    return f"{body}.{mac}"


def verify(token: str, action: str, args: dict, key: bytes, now: float | None = None) -> str:
    """Return the approval id if the token is authentic, unexpired and bound to exactly this action + args."""
    try:
        body, mac = token.rsplit(".", 1)
        claims = json.loads(base64.urlsafe_b64decode(body))
    except (ValueError, json.JSONDecodeError) as e:
        raise TokenError("malformed token") from e
    if not hmac.compare_digest(mac, hmac.new(key, body.encode(), hashlib.sha256).hexdigest()):
        raise TokenError("bad signature")
    if claims["act"] != action or claims["dig"] != args_digest(action, args):
        raise TokenError("token is for a different action or target")
    if claims["exp"] < (time.time() if now is None else now):
        raise TokenError("token expired")
    return claims["aid"]
