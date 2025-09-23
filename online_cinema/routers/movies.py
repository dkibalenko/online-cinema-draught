from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio.session import AsyncSession

from online_cinema.schemas import FilmCreate, FilmRead, FilmUpdate, UserRead
from online_cinema.database import get_db
from online_cinema.crud import delete_film, get_films, add_film, get_film, update_film
from online_cinema.dependencies import require_admin

router = APIRouter()


@router.post("/movies/", response_model=FilmRead)
async def create_film(film: FilmCreate, db: AsyncSession = Depends(get_db)):
    new_film = await add_film(film=film, db=db)

    return new_film


@router.get("/movies/", response_model=list[FilmRead])
async def film_list(db: AsyncSession = Depends(get_db)):
    films = await get_films(db=db)

    if not films:
        raise HTTPException(
            status_code=404,
            detail="No films found."
        )

    return films


@router.get("/movies/{film_id}", response_model=FilmRead)
async def read_film(film_id: int, db: AsyncSession = Depends(get_db)):
    film = await get_film(film_id=film_id, db=db)

    if not film:
        raise HTTPException(status_code=404, detail="Film not found")
    return film


@router.put("/movies/{film_id}", response_model=FilmRead)
async def edit_film(film_id: int, film: FilmUpdate, db: AsyncSession = Depends(get_db)):
    updated_film = await update_film(db=db, film_id=film_id, film=film)

    if not updated_film:
        raise HTTPException(status_code=404, detail="Film not found")
    return updated_film


@router.delete("/movies/{film_id}", response_model=FilmRead)
async def remove_film(
    film_id: int,
    current_user: UserRead = Depends(require_admin),  # inject admin rights for deletion
    db: AsyncSession = Depends(get_db)
):
    """
    Delete a film by its id.
    Requires admin rights.
    """
    deleted_film = await delete_film(db=db, film_id=film_id)

    if not deleted_film:
        raise HTTPException(status_code=404, detail="Film not found")

    return deleted_film
