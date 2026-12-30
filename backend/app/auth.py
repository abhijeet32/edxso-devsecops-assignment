import hmac
import uuid
from fastapi import Header, HTTPException, status
from app.config import settings

DEMO_USER_ID = uuid.UUID("11111111-1111-1111-1111-111111111111")
SECOND_DEMO_USER_ID = uuid.UUID("22222222-2222-2222-2222-222222222222")


def authenticate(authorization: str | None = Header(default=None)) -> uuid.UUID:
    """Authenticate a local demo bearer token and return its server-side identity.

    This is deliberately a small, deterministic assessment fixture, not a production
    identity provider. Production should validate OIDC/JWT issuer, audience and claims.
    """
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                            detail="Bearer token required", headers={"WWW-Authenticate": "Bearer"})
    supplied = authorization[7:].strip()
    if hmac.compare_digest(supplied, settings.demo_user_token):
        return DEMO_USER_ID
    if hmac.compare_digest(supplied, settings.second_demo_user_token):
        return SECOND_DEMO_USER_ID
    raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED,
                        detail="Invalid credentials", headers={"WWW-Authenticate": "Bearer"})
