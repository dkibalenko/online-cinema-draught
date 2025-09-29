import datetime
from datetime import timedelta, timezone
import secrets

from passlib.context import CryptContext
from jose import JWTError, jwt


SECRET_KEY = "mysecretkey"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain_password: str, hashed_password: str) -> bool:
    return pwd_context.verify(plain_password, hashed_password)


def create_access_token(data: dict, expires_delta: timedelta = None) -> str:
    """
    Creates an access token given a dictionary of data and an optional 
    timedelta for expiration.
    If expires_delta is not provided, the token will expire in 15 minutes.
    """
    to_encode = data.copy()

    if expires_delta:
        expire = datetime.datetime.now(tz=timezone.utc) + expires_delta
    else:
        expire = datetime.datetime.now(tz=timezone.utc) + timedelta(minutes=15)

    to_encode.update({"exp": expire})
    encoded_jwt = jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

    return encoded_jwt


def decode_token(token: str) -> dict | None:
    """
    Decodes a given JWT token and returns its payload if successful.
    Returns None if an error occurs during decoding.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        return None


def generate_activation_token() -> str:
    return secrets.token_urlsafe(32)
