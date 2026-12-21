"""Server-side Firebase ID token verification & role-based access helpers.

Zero service-account JSON key required: verifies Firebase JWTs via Google's public x509 certs.
Never trusts a frontend-supplied user ID.
"""

from __future__ import annotations

import os
from dataclasses import dataclass
from typing import Any

from fastapi import Depends, Header, HTTPException

from . import config

try:
    from google.auth.transport import requests as google_requests
    from google.oauth2 import id_token as google_id_token

    _GOOGLE_AUTH_AVAILABLE = True
    _REQUEST_ADAPTER = google_requests.Request()
except Exception:
    _GOOGLE_AUTH_AVAILABLE = False
    _REQUEST_ADAPTER = None

GUEST_UID = "local-guest"


def is_guest_mode_enabled() -> bool:
    """Explicit opt-in guest mode (default False for production safety)."""
    raw = os.getenv("SOLARSAATHI_ALLOW_GUEST_MODE")
    if raw is not None:
        return raw.strip().lower() in {"1", "true", "yes"}
    return bool(config.ALLOW_GUEST_MODE)


@dataclass
class Identity:
    uid: str
    email: str
    name: str
    role: str  # "guest" | "anonymous" | "household" | "analyst" | "admin"
    email_verified: bool
    authenticated: bool
    picture: str | None = None

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    def to_dict(self) -> dict[str, Any]:
        return {
            "uid": self.uid,
            "email": self.email,
            "name": self.name,
            "role": self.role,
            "email_verified": self.email_verified,
            "authenticated": self.authenticated,
            "picture": self.picture,
            "is_admin": self.is_admin,
            "guest_mode_enabled": is_guest_mode_enabled(),
        }


def is_firebase_backend_ready() -> bool:
    return bool(config.FIREBASE_PROJECT_ID and _GOOGLE_AUTH_AVAILABLE)


def verify_bearer_token(authorization_header: str | None) -> dict[str, Any]:
    """Verify Authorization: Bearer <firebase_id_token> and return sanitized claims."""
    if not is_firebase_backend_ready():
        raise RuntimeError("Firebase server-side verification is not configured (set FIREBASE_PROJECT_ID).")
    if not authorization_header or not authorization_header.lower().startswith("bearer "):
        raise ValueError("Missing Bearer token in Authorization header.")
    token = authorization_header.split(" ", 1)[1].strip()
    if not token:
        raise ValueError("Empty Bearer token.")

    claims = google_id_token.verify_firebase_token(
        token,
        _REQUEST_ADAPTER,
        audience=config.FIREBASE_PROJECT_ID,
    )
    email = str(claims.get("email") or "").strip().lower()
    email_verified = bool(claims.get("email_verified", False))
    role = "household"
    if email and email_verified and email in config.ADMIN_EMAILS:
        role = "admin"
    elif email and email_verified and email in config.ANALYST_EMAILS:
        role = "analyst"
    return {
        "uid": str(claims.get("user_id") or claims.get("sub") or ""),
        "email": email,
        "email_verified": email_verified,
        "name": str(claims.get("name") or email.split("@")[0] or "SolarSaathi User"),
        "picture": claims.get("picture"),
        "role": role,
        "is_admin": role == "admin",
    }


def resolve_identity(
    authorization: str | None = Header(default=None),
    x_admin_token: str | None = Header(default=None),
) -> Identity:
    """Resolve verified identity if Bearer/Admin token is supplied; else guest ONLY when enabled."""
    if config.ADMIN_TOKEN and x_admin_token and x_admin_token == config.ADMIN_TOKEN:
        return Identity(
            uid="admin-token",
            email="admin@local",
            name="Token Administrator",
            role="admin",
            email_verified=True,
            authenticated=True,
        )
    if authorization and authorization.lower().startswith("bearer "):
        if not is_firebase_backend_ready():
            raise HTTPException(status_code=503, detail="Firebase server-side verifier not configured.")
        try:
            claims = verify_bearer_token(authorization)
            return Identity(
                uid=claims["uid"],
                email=claims["email"],
                name=claims["name"],
                role=claims["role"],
                email_verified=claims["email_verified"],
                authenticated=True,
                picture=claims.get("picture"),
            )
        except ValueError as exc:
            raise HTTPException(status_code=401, detail=str(exc))
        except Exception:
            raise HTTPException(status_code=401, detail="Invalid or expired Firebase ID token.")
    if is_guest_mode_enabled():
        return Identity(
            uid=GUEST_UID,
            email="",
            name="Local Guest",
            role="guest",
            email_verified=False,
            authenticated=False,
        )
    return Identity(
        uid="",
        email="",
        name="Unauthenticated",
        role="anonymous",
        email_verified=False,
        authenticated=False,
    )


def require_personal_access(ident: Identity = Depends(resolve_identity)) -> Identity:
    """Protect personal-data endpoints: require verified auth unless SOLARSAATHI_ALLOW_GUEST_MODE=true."""
    if ident.authenticated:
        if not ident.uid:
            raise HTTPException(status_code=401, detail="Verified user identity missing UID claim.")
        return ident
    if is_guest_mode_enabled() and ident.role == "guest" and ident.uid == GUEST_UID:
        return ident
    raise HTTPException(
        status_code=401,
        detail=(
            "Authentication required for personal records. Sign in with Firebase, "
            "or set SOLARSAATHI_ALLOW_GUEST_MODE=true for local development only."
        ),
    )


def require_admin(ident: Identity = Depends(resolve_identity)) -> Identity:
    if not ident.is_admin:
        raise HTTPException(
            status_code=403,
            detail="Administrator permission required. Set SOLARSAATHI_ADMIN_EMAILS (verified Firebase email) or SOLARSAATHI_ADMIN_TOKEN.",
        )
    return ident
