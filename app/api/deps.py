"""FastAPI authentication and database dependencies."""

from __future__ import annotations

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenValidationError, decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.services.exceptions import AuthenticationError

bearer_scheme = HTTPBearer(auto_error=False)


def _resolve_user_from_credentials(
    credentials: HTTPAuthorizationCredentials | None,
    session: Session,
) -> User | None:
    if credentials is None:
        return None
    if credentials.scheme.lower() != "bearer":
        raise AuthenticationError("Unsupported authentication scheme.")
    try:
        payload = decode_access_token(credentials.credentials)
    except TokenValidationError as exc:
        raise AuthenticationError(str(exc)) from exc

    user = session.get(User, payload["sub"])
    if user is None or not user.is_active:
        raise AuthenticationError("Authenticated user no longer exists or is inactive.")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_db),
) -> User:
    """Require a valid JWT bearer token and return the active User."""
    user = _resolve_user_from_credentials(credentials, session)
    if user is None:
        raise AuthenticationError("Authentication credentials were not provided.")
    return user


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    session: Session = Depends(get_db),
) -> User | None:
    """Return authenticated User when a valid Bearer token is present, else None."""
    return _resolve_user_from_credentials(credentials, session)
