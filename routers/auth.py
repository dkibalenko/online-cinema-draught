from typing import Annotated
from datetime import timedelta
import secrets

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from online_cinema.models import User
from online_cinema.schemas import UserCreate, UserRead, Token
from online_cinema.crud import create_user, get_user_by_email
from online_cinema.security import (
    verify_password,
    create_access_token,
    decode_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    hash_password
)
from online_cinema.database import get_db
from online_cinema.dependencies import require_admin
from online_cinema.utils import send_email


router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


def generate_activation_token() -> str:
    return secrets.token_urlsafe(32)


def send_activation_email(user_email: str, token: str) -> None:
    subject = "Account Activation"
    body = (
        f"Please click the following link to activate "
        f"your account: https://activate?token={token}"
    )
    send_email(user_email, subject, body)


@router.post(
    "/register/",
    response_model=UserRead,
    status_code=status.HTTP_201_CREATED
)
async def register(user: UserCreate, db: AsyncSession = Depends(get_db)):
    """
    Register a new user.
    If the email address is already registered, a 400 error will be raised.
    """
    db_user = await get_user_by_email(db, user.email)

    if db_user:
        raise HTTPException(status_code=400, detail="Email already registered")

    db_user = await create_user(db, user)

    activation_token = generate_activation_token()
    send_activation_email(to_email=db_user.email, token=activation_token)

    return db_user


@router.post("/login/", response_model=Token, status_code=status.HTTP_200_OK)
async def login(
    form_data: Annotated[OAuth2PasswordRequestForm, Depends()],
    db: AsyncSession = Depends(get_db)
):
    """
    Login for an existing user.
    
    Parameters:
    form_data (OAuth2PasswordRequestForm): The login form data.
    db (AsyncSession): The database session.
    
    Returns:
    Token: The access token and its type.
    
    Raises:
    HTTPException: If the email or password is invalid.
    """
    # get a user object out of the database by email (username is email)
    db_user = await get_user_by_email(db, form_data.username)

    # if there is no use with the given username or password is wrong raise exc
    if not db_user or not verify_password(form_data.password, db_user.hashed_password):
        raise HTTPException(status_code=401, detail="Invalid email or password")

    access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)

    access_token = create_access_token(
        data={"sub": db_user.email}, expires_delta=access_token_expires
    )

    return {"access_token": access_token, "token_type": "bearer"}


@router.post("/reset_password/")
async def reset_password(
    email: str,
    new_password: str,
    db: AsyncSession = Depends(get_db)
):
    """
    Resets a user's password.

    Parameters:
    email (str): The user's email address.
    new_password (str): The new password.

    Returns:
    dict: A response with a "detail" key containing a message indicating that the password was updated.

    Raises:
    HTTPException: If the user with the given email is not found.
    """
    # in real world, this endpoint must be protected or work via email
    # link sending with the reset token
    db_user = await get_user_by_email(db, email)

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    db_user.hashed_password = hash_password(new_password)
    await db.commit()
    return {"detail": "Password updated"}


@router.post("/users/{user_id}/make_admin")
async def make_admin(
    user_id: int,
    db: AsyncSession = Depends(get_db),
    current_user = Depends(require_admin)  # inject dep for asking admin rights
):
    result = await db.execute(select(User).where(User.id == user_id))
    user_obj = result.scalar_one_or_none()
    if not user_obj:
        raise HTTPException(status_code=404, detail="User not found")
    user_obj.role = "admin"
    await db.commit()
    return {"detail": "User is now an admin"}
