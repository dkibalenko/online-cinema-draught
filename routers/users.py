from fastapi import APIRouter, Depends

from online_cinema.dependencies import get_current_user
from online_cinema.schemas import UserRead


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
