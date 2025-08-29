from __future__ import annotations
import time
from typing import Optional, Dict, Any
import jwt
from fastapi import Header, HTTPException, Depends

from .config import settings

class JWTAuth:
    def __init__(self, secret: str, algorithm: str = "HS256", issuer: str | None = None, audience: str | None = None):
        self.secret = secret
        self.algorithm = algorithm
        self.issuer = issuer
        self.audience = audience

    def encode(self, sub: str, expires_in_seconds: int = 3600, extra_claims: Optional[Dict[str, Any]] = None) -> str:
        now = int(time.time())
        payload = {
            "sub": sub,
            "iat": now,
            "exp": now + expires_in_seconds,
        }
        if self.issuer:
            payload["iss"] = self.issuer
        if self.audience:
            payload["aud"] = self.audience
        if extra_claims:
            payload.update(extra_claims)
        return jwt.encode(payload, self.secret, algorithm=self.algorithm)

    def decode(self, token: str) -> Dict[str, Any]:
        options = {"require": ["exp", "iat", "sub"]}
        return jwt.decode(token, self.secret, algorithms=[self.algorithm], audience=self.audience, issuer=self.issuer, options=options)

_auth = JWTAuth(
    secret=settings.JWT_SECRET or "dev-secret",
    algorithm=settings.JWT_ALGORITHM,
    issuer=settings.JWT_ISSUER,
    audience=settings.JWT_AUDIENCE,
)

def verify_jwt(authorization: str | None = Header(default=None)) -> Dict[str, Any]:
    if settings.JWT_SECRET is None:
        # JWT not enforced if secret not set
        return {"sub": "anonymous"}
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Missing Bearer token in Authorization header.")
    token = authorization.split(" ", 1)[1].strip()
    try:
        claims = _auth.decode(token)
        return claims
    except Exception as e:
        raise HTTPException(status_code=401, detail=f"Invalid token: {e}")

def mint_demo_token(sub: str = "demo-user", expires_in_seconds: int = 3600, extra_claims: Optional[Dict[str, Any]] = None) -> str:
    return _auth.encode(sub=sub, expires_in_seconds=expires_in_seconds, extra_claims=extra_claims)
