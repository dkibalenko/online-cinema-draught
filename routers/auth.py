from typing import Annotated, cast
from datetime import timedelta, datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm, OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import SQLAlchemyError

from online_cinema.models import User
from online_cinema.schemas import UserCreate, UserRead, Token
from online_cinema.crud import (
    create_user,
    get_user_by_email,
    get_user_by_token,
    save_reset_token,
    get_reset_token_record
)
from online_cinema.security import (
    verify_password,
    create_access_token,
    decode_token,
    ACCESS_TOKEN_EXPIRE_MINUTES,
    hash_password,
    generate_activation_token
)
from online_cinema.database import get_db
from online_cinema.dependencies import require_admin
from online_cinema.emails import (
    send_activation_email,
    send_password_reset_email
)
from online_cinema.celery_worker import write_log_celery


router = APIRouter()

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")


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
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Email already registered"
        )

    activation_token = generate_activation_token()

    db_user = await create_user(db, user, activation_token)

    await send_activation_email(
        user_email=db_user.email,
        token=db_user.activation_token
    )

    return db_user


@router.get(
    "/activate/",
    response_model=UserRead,
    status_code=status.HTTP_200_OK
)
async def activate(token: str, db: AsyncSession = Depends(get_db)):
    """
    Activate a user by their token.

    Parameters:
    token (str): The activation token obtained through email notification.
    db (AsyncSession): The database session.

    Returns:
    UserRead: The activated user.

    Raises:
    HTTPException: If the token is not found.
    """
    db_user = await get_user_by_token(
        db=db,
        token=token,
        token_name="activation_token"
    )

    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Token not found"
        )

    db_user.status = "active"
    await db.commit()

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
    token: str,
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
    
    # get token record
    token_record = await get_reset_token_record(db, token)
    # validate token
    if not token_record:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid token."
        )
    # validate token expiry date
    expires_at = cast(datetime, token_record.expires_at).replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Token has expired."
        )
    
    # get user by token
    db_user = await db.get(User, token_record.user_id)
    # validate user
    if not db_user or db_user.status == "inactive":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="User not found or inactive"
        )

    try:
        db_user.hashed_password = hash_password(new_password)
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="An error occurred while resetting the password."
        )
    return {"detail": "Password updated"}


@router.post(
    "/password-reset/request/",
    summary="Request Password Reset Token",
    status_code=status.HTTP_200_OK
)
async def request_password_reset(email: str, db: AsyncSession = Depends(get_db)):
    db_user = await get_user_by_email(db, email)

    if not db_user:
        raise HTTPException(status_code=404, detail="User not found")

    reset_token = generate_activation_token()

    await save_reset_token(db, db_user.id, reset_token)
    await send_password_reset_email(email, reset_token)

    return {"detail": "Password reset email sent"}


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



@router.post("/notify/")
async def notify_user(email: str):
    """Endpoint that triggers the background task in Celery."""
    # use .dealy method to call Celery task
    task = write_log_celery.delay(f"Notification sent to {email}")
    # task is a AsyncResult, a promise to a result that will be available later.
    return {"message": f"Email will be sent to {email}", "task_id": task.id}


@router.get("/task_status/{task_id}")
async def get_task_status(task_id: str):
    """Endpoint to check the status of the task."""
    task_result = AsyncResult(task_id)  # Get the task result using the task ID
    if task_result.ready():  # If the task is done
        return {"task_id": task_id, "status": "completed", "result": task_result.result}
    elif task_result.failed():  # If the task failed
        return {"task_id": task_id, "status": "failed"}
    else:  # If the task is still in progress
        return {"task_id": task_id, "status": "in progress"}