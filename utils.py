import smtplib, os
from email.mime.text import MIMEText

from dotenv import load_dotenv
import aiosmtplib


load_dotenv()

SMTP_SERVER = os.getenv("SMTP_SERVER")
SMTP_PORT = int(os.getenv("SMTP_PORT", 587))
SMTP_USERNAME = os.getenv("SMTP_USERNAME")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD")


async def send_email(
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
        smtp = aiosmtplib.SMTP(hostname=SMTP_SERVER, port=SMTP_PORT, start_tls=True)
        await smtp.connect()
        # await smtp.starttls()
        await smtp.login(SMTP_USERNAME, SMTP_PASSWORD)
        await smtp.sendmail(from_email, [to_email], msg.as_string())
        await smtp.quit()
        print("Email sent successfully!")
        return True
    except aiosmtplib.SMTPException as e:
        print(f"Error sending email: {e}")
        return False
