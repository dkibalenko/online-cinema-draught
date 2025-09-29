from typing import Sequence
from fastapi import HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from online_cinema.models import Film, User, PasswordReset
from online_cinema.security import hash_password
from online_cinema.schemas import FilmCreate, FilmUpdate, UserCreate


async def add_film(
    db: AsyncSession,
    film: FilmCreate
) -> Film:

    new_film = Film(**film.model_dump())
    db.add(new_film)

    try:
        await db.commit()
        await db.refresh(new_film)
    except Exception as exc:
        await db.rollback()
        raise HTTPException(
            status_code=500,
            detail=f"Error creating city: {str(exc)}"
        )

    return new_film


async def get_films(db: AsyncSession) -> Sequence[Film]:
    result = await db.execute(select(Film))
    films = result.scalars().all()
    return films


async def get_film(db: AsyncSession, film_id: int) -> Film | None:
    stmt = select(Film).where(Film.id == film_id)
    result = await db.execute(stmt)
    film = result.scalar_one_or_none()
    return film


async def update_film(
    db: AsyncSession,
    film_id: int,
    film: FilmUpdate
) -> Film | None:

    stmt = select(Film).where(Film.id == film_id)
    result = await db.execute(stmt)
    db_film = result.scalar_one_or_none()
    if not db_film:
        return None

    db_film.title = film.title
    db_film.genre = film.genre
    db_film.price = film.price
    await db.commit()
    await db.refresh(db_film)
    return db_film


async def delete_film(db: AsyncSession, film_id: int):
    stmt = select(Film).where(Film.id == film_id)
    result = await db.execute(stmt)
    db_film = result.scalar_one_or_none()

    if not db_film:
        return None

    await db.delete(db_film)
    await db.commit()
    return db_film


async def create_user(db: AsyncSession, user: UserCreate, token: str):
    """
    Creates a new user.

    Parameters:
    db (AsyncSession): The database session.
    user (UserCreate): The user to be created.

    Returns:
    User: The created user.
    """
    hashed = hash_password(user.password)
    db_user = User(
        email=user.email,
        hashed_password=hashed,
        role=user.role,
        activation_token=token
    )
    db.add(db_user)
    await db.commit()
    await db.refresh(db_user)
    return db_user


async def get_user_by_email(db: AsyncSession, email: str) -> User:
    stmt = select(User).where(User.email == email)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def get_user_by_token(db: AsyncSession, token: str, token_name: str) -> User:
    """
    Retrieves a user by their token.

    Parameters:
    db (AsyncSession): The database session.
    token (str): The token to search for.
    token_name (str): The name of the token field in the User model.

    Returns:
    User: The user associated with the token, or None if no user is found.
    """
    stmt = select(User).where(getattr(User, token_name) == token)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()


async def save_reset_token(db: AsyncSession, user_id: int, token: str) -> PasswordReset:
    password_reset = PasswordReset(reset_token=token, user_id=user_id)

    db.add(password_reset)
    await db.commit()
    await db.refresh(password_reset)
    return password_reset


async def get_reset_token_record(db: AsyncSession, token: str) -> PasswordReset:
    stmt = select(PasswordReset).where(PasswordReset.reset_token == token)
    result = await db.execute(stmt)
    return result.scalar_one_or_none()
