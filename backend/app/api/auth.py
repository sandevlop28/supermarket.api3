from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select, update
from sqlalchemy.orm import Session
from app.dependencies import require_admin
from app.schemas.auth import CurrentUserResponse
from app.config import settings
from app.db import get_db
from fastapi import Response
from app.models import User
from app.schemas.auth import LoginRequest, TokenResponse
from app.security import (
    hash_password,
    verify_password,
    create_access_token,
)


router = APIRouter(
    prefix="/auth",
    tags=["Authentication"]
)


DUMMY_HASH = hash_password("dummy-verification-only")


@router.post("/login", response_model=TokenResponse)
def login(
    data: LoginRequest,
    db: Session = Depends(get_db)
):

    user = db.scalar(
        select(User).where(User.username == data.username)
    )

    password_hash = user.password_hash if user else DUMMY_HASH

    valid_password = verify_password(
        data.password.get_secret_value(),
        password_hash
    )

    if (
        user is None
        or not valid_password
        or not user.active
        or user.role != "admin"
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password"
        )

    access_token = create_access_token(
        user_id=user.id,
        token_version=user.token_version
    )

    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_MINUTES * 60
    )
@router.get("/me", response_model=CurrentUserResponse)
def get_me(
    current_user: User = Depends(require_admin)
):
    return CurrentUserResponse(
        id=current_user.id,
        employee_id=current_user.employee_id,
        username=current_user.username,
        role=current_user.role,
        active=current_user.active
    )
@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT
)
def logout(
    current_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    db.execute(
        update(User)
        .where(User.id == current_user.id)
        .values(token_version=User.token_version + 1)
    )

    db.commit()

    return Response(
        status_code=status.HTTP_204_NO_CONTENT
    )