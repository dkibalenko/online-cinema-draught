from fastapi import Depends, HTTPException
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.ext.asyncio import AsyncSession

from online_cinema.database import get_db
from online_cinema.crud import get_user_by_email
from online_cinema.security import decode_token
from online_cinema.schemas import UserRead


oauth2_scheme = OAuth2PasswordBearer(tokenUrl="login")


async def get_current_user(
    token: str = Depends(oauth2_scheme),  # give the user's token
    db: AsyncSession = Depends(get_db)
) -> UserRead:

    """
    Dependency that gets the current user from the database using the token provided.
    
    First, it decodes the token and checks if it is valid. If the token is invalid, it raises an HTTPException with status code 401.
    
    Then, it retrieves the user's email from the payload and checks if the email is present in the token. If the email is not present, it raises an HTTPException with status code 401.
    
    Finally, it retrieves the user from the database using the email and checks if the user exists. If the user does not exist, it raises an HTTPException with status code 404.
    
    If the user is found, it returns the user in the form of a UserRead object.
    """
    payload = decode_token(token)
    if payload is None:
        raise HTTPException(
            status_code=401,
            detail="Invalid token"
        )

    email = payload.get("sub")

    if email is None:  # if there is no email under 'sub'
        raise HTTPException(status_code=401, detail="Invalid token")

    db_user = await get_user_by_email(db, email)

    if not db_user:  # if there is no user with such email
        raise HTTPException(status_code=404, detail="User not found")

    return UserRead.model_validate(db_user)


async def require_admin(current_user: UserRead = Depends(get_current_user)):
    """
    Dependency that checks if the user is an admin.
    
    If the user is not an admin, it raises an HTTPException with status code 403 
    and detail "Access forbidden: admins only".
    
    If the user is an admin, it returns the user in the form of a UserRead object.
    """

    if current_user.role != "admin":
        raise HTTPException(
            status_code=403,
            detail="Access forbidden: admins only"
        )

    return current_user
