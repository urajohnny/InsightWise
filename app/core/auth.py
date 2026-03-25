import logging

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

logger = logging.getLogger(__name__)

_bearer_scheme = HTTPBearer()


async def require_auth(
    credentials: HTTPAuthorizationCredentials = Depends(_bearer_scheme),
) -> str:
    """Reusable dependency — rejects requests without a non-empty Bearer token."""
    token = credentials.credentials
    if not token or not token.strip():
        logger.warning("Authentication failed: empty bearer token")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="A valid Bearer token is required",
        )
    # TODO: In production, verify the token against an identity provider
    logger.debug("Authenticated with token ending …%s", token[-4:])
    return token
