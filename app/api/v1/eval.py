"""Mandatory automated evaluation token endpoint."""

from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.schemas.auth import EvalTokenRequest, EvalTokenResponse
from app.services.auth_service import create_eval_user_and_token

router = APIRouter(tags=["Evaluation"])


@router.post("/api/eval/token", response_model=EvalTokenResponse)
def issue_eval_token(
    payload: EvalTokenRequest,
    session: Session = Depends(get_db),
) -> EvalTokenResponse:
    token = create_eval_user_and_token(session, payload)
    return EvalTokenResponse(token=token)
