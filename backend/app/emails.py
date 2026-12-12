
import smtplib
import logging
from email.message import EmailMessage
from email.utils import formataddr

from .config import settings

logger = logging.getLogger(__name__)


def send_email(to: str, subject: str, body: str) -> bool:
    """Send an email through the configured SMTP server."""

    if not to or "@" not in to:
        logger.error("Invalid recipient email address.")
        return False

    if not settings.smtp_host or not settings.smtp_user:
        logger.error("SMTP is not configured.")
        return False

    if not settings.smtp_pass:
        logger.error("SMTP password is missing.")
        return False

    if not settings.smtp_from:
        logger.error("SMTP sender address is missing.")
        return False

    if not getattr(settings, "email_notifications_enabled", True):
        logger.info("Email notifications are disabled.")
        return False

    msg = EmailMessage()
    msg["From"] = formataddr((
        getattr(settings, "smtp_from_name", "Global Logistics"),
        settings.smtp_from
    ))
    msg["To"] = to
    msg["Subject"] = subject
    msg.set_content(body)

    timeout = getattr(settings, "smtp_timeout_seconds", 20)

    try:
        if settings.smtp_port == 465:
            with smtplib.SMTP_SSL(
                settings.smtp_host,
                settings.smtp_port,
                timeout=timeout
            ) as server:
                server.login(settings.smtp_user, settings.smtp_pass)
                server.send_message(msg)

        else:
            with smtplib.SMTP(
                settings.smtp_host,
                settings.smtp_port,
                timeout=timeout
            ) as server:

                if getattr(settings, "smtp_starttls", True):
                    server.starttls()

                server.login(settings.smtp_user, settings.smtp_pass)
                server.send_message(msg)

        logger.info("Email sent successfully to %s", to)
        return True

    except (smtplib.SMTPException, OSError) as exc:
        logger.exception("Email delivery failed: %s", exc)
        return False


def send_contact_notification(
    name: str,
    email: str,
    subject: str,
    message: str
) -> bool:
    """Notify Global Logistics about a customer enquiry."""

    admin_email = settings.admin_email

    body = f"""
GLOBAL LOGISTICS
NEW CUSTOMER ENQUIRY

Customer Name: {name}
Customer Email: {email}

Subject: {subject}

Message:
{message}

Please reply directly to the customer at:
{email}

--------------------------------
Global Logistics Customer Support
"""

    return send_email(
        to=admin_email,
        subject=f"New Customer Enquiry: {subject}",
        body=body
    )


def send_customer_acknowledgement(
    name: str,
    email: str,
    subject: str
) -> bool:
    """Send an automatic acknowledgement to a customer."""

    body = f"""
Hello {name},

Thank you for contacting Global Logistics.

We have successfully received your enquiry regarding:

{subject}

Our team will review your message and get back to you.

Thank you for choosing Global Logistics.

Best regards,
Customer Support
GLOBAL LOGISTICS
Worldwide Shipping Solutions
"""

    return send_email(
        to=email,
        subject="We received your enquiry - Global Logistics",
        body=body
    )

