from fastapi import FastAPI

from online_cinema.routers import users, movies, auth


app = FastAPI()

app.include_router(users.router)
app.include_router(movies.router)
app.include_router(auth.router)
