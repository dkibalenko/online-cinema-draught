import os
from fastapi import APIRouter, Depends, File, UploadFile, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError

from online_cinema.dependencies import get_current_user
from online_cinema.schemas import UserRead
from online_cinema.database import get_db
from online_cinema.models import User


router = APIRouter()

@router.get("/users/")
async def read_users():
    return {"message": "List of users"}


@router.get("/users/me/", response_model=UserRead)
def read_me(current_user: UserRead = Depends(get_current_user)):  # inject devepndency for Authentication
    """
    Get the current user.
    Requires authentication.
    """
    return current_user


@router.post("/users/me/upload-avatar/")
async def upload_avatar(
    db: AsyncSession = Depends(get_db),
    file: UploadFile = File(...),  # UploadFile is a wrapper around an uploaded file
    current_user: UserRead = Depends(get_current_user)  # get the user who is authenticated. this way we give access to avatar only this user
) -> dict:
    contents = await file.read()  # reads the entire file into memory as bytes

    # file type - it is advisable to accept only images, otherwiese error
    if not file.content_type.startswith("image/"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File is not an image"
        )

    # generate a file name & path, user_{id}.jpg
    filename = f"user_{current_user.id}.jpg"
    file_path = os.path.join("static", "avatars", filename)  # "/static/avatars/user_1.jpg"

    # create folders if they do not exist yet
    os.makedirs(os.path.dirname(file_path), exist_ok=True)  # /static/avatars/

    # read file content in bytes
    contents = await file.read()

    # save file content to the new file
    with open(file_path, "wb") as f:
        f.write(contents)

    # update the user record in db, saving the path to the avatar
    stmt = select(User).where(User.id == current_user.id)
    result = await db.execute(stmt)

    db_user = result.scalar_one_or_none()

    if not db_user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User not found"
        )

    try:
        db_user.avatar_url = f"/static/avatars/{filename}"
        await db.commit()
    except SQLAlchemyError:
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail="Database error while updating avatar"
        )

    return {
        "detail": "Avatar uploaded successfully",
        "avatar_url": db_user.avatar_url
    }
