import smtplib
from email.message import EmailMessage

from .config import settings


def send_email(to: str, subject: str, body: str) -> None:
    """Silently skips if SMTP not configured or address invalid."""
    if not settings.smtp_host or not to or "@" not in to:
        return
    try:
        msg = EmailMessage()
        msg["From"], msg["To"], msg["Subject"] = settings.smtp_from, to, subject
        msg.set_content(body)
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port) as server:
            server.starttls()
            server.login(settings.smtp_user, settings.smtp_pass)
            server.send_message(msg)
    except Exception as exc:  # never break a request because email failed
        print(f"[email] send failed: {exc}")
