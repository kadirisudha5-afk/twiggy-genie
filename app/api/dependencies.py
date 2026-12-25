"""Shared FastAPI dependencies for authentication and database sessions."""

from __future__ import annotations

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import TokenValidationError, decode_access_token
from app.db.session import get_db
from app.models.user import User
from app.services.exceptions import AuthenticationError

_bearer_scheme = HTTPBearer(auto_error=False)


def _resolve_user_from_token(token: str, session: Session) -> User:
    try:
        payload = decode_access_token(token)
    except TokenValidationError as exc:
        raise AuthenticationError(str(exc)) from exc

    user_id = str(payload.get("sub", ""))
    user = session.get(User, user_id)
    if user is None:
        raise AuthenticationError("Authenticated user no longer exists.")
    if not user.is_active:
        raise AuthenticationError("User account is disabled.")
    return user


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    session: Session = Depends(get_db),
) -> User:
    """Require a valid JWT bearer token and return the authenticated User."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AuthenticationError("Missing or invalid Authorization Bearer token.")
    return _resolve_user_from_token(credentials.credentials, session)


def get_optional_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
    session: Session = Depends(get_db),
) -> User | None:
    """Resolve authenticated User if Bearer token is provided; raise 401 if malformed."""
    if credentials is None:
        return None
    if credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise AuthenticationError("Malformed Authorization Bearer header.")
    return _resolve_user_from_token(credentials.credentials, session)
