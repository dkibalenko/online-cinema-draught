from celery import Celery
import time
from datetime import datetime
import smtplib, os
from email.mime.text import MIMEText

from dotenv import load_dotenv


load_dotenv()

SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")

# Configure Celery to use Redis as the message broker
celery = Celery(
    "worker",  # name of your Celery application
    broker="redis://localhost:6379/0",  # Redis connection string
    backend="redis://localhost:6379/0"  # Optional, for storing task results
)


@celery.task
def send_email(
    to_email: str,
    subject: str,
    body: str,
    from_email: str = None
) -> None:

    if not from_email:
        from_email = SMTP_USERNAME

    # Create the email message
    msg = MIMEText(body)
    msg["Subject"] = subject
    msg["From"] = from_email
    msg["To"] = to_email

    try:
        # Connect to the SMTP server
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()  # Upgrade connection to secure TLS
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)
        print("Email sent successfully!")
        return True
    except smtplib.SMTPException as e:
        print(f"Error sending email: {e}")
        return False


@celery.task
def write_log_celery(message: str):
    time.sleep(30)
    with open("log_celery.txt", "a") as f:
        f.write(f"{message} - {datetime.now()}\n")
    return f"Task completed: {message}"
