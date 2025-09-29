from celery.result import AsyncResult

from online_cinema.utils import send_email


async def send_activation_email(user_email: str, token: str) -> AsyncResult:
    subject = "Account Activation"
    body = (
        f"Please click the following link to activate "
        f"your account: https://127.0.0.1:8000/activate?token={token}"
    )
    await send_email(
        to_email=user_email,
        subject=subject,
        body=body
    )


async def send_password_reset_email(user_email: str, token: str):
    subject = "Rest Password Request"
    body = (
        f"Please click the following link to reset "
        f"your password: https://127.0.0.1:8000/password-reset/request?token={token}"
    )
    await send_email(
        to_email=user_email,
        subject=subject,
        body=body
    )
