from datetime import datetime, timedelta, timezone

from sqlalchemy import Column, Integer, String, Float, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship


Base = declarative_base()


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(String, nullable=False, default="user")
    status = Column(String, nullable=False, default="inactive")
    activation_token = Column(String, unique=True, nullable=False)
    avatar_url = Column(String(255), nullable=True)
    password_resets = relationship(  # creates a virtual column
        "PasswordReset",
        back_populates="user",
        cascade="all, delete-orphan"
    )


class Film(Base):
    __tablename__ = "films"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, index=True, nullable=False)
    genre = Column(String, index=True, nullable=False)
    price = Column(Float, nullable=False)


class PasswordReset(Base):
    __tablename__ = "password_resets"

    id = Column(Integer, primary_key=True, index=True)
    reset_token = Column(String, unique=True, nullable=False)
    expires_at = Column(
        DateTime(timezone=True),  # field should store the date and time in UTC timezone
        nullable=False,
        default=lambda: datetime.now(timezone.utc) + timedelta(days=1)  # default expiration is 1 day
    )
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"))  # set One-to-Many relationship
    user = relationship("User", back_populates="password_resets")  # creates a 'user' attribute
