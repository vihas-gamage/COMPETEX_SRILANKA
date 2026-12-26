import logging
import smtplib
from email.message import EmailMessage

import httpx

from app.core.config import get_settings

logger = logging.getLogger("competex.email")


class EmailDeliveryResult:
    def __init__(self, delivered: bool, provider: str, detail: str = ""):
        self.delivered = delivered
        self.provider = provider
        self.detail = detail


def send_email(
    *,
    to_email: str,
    subject: str,
    text_body: str,
    html_body: str | None = None,
    unsubscribe_url: str | None = None,
) -> EmailDeliveryResult:
    settings = get_settings()
    provider = settings.email_provider.lower()

    if unsubscribe_url:
        text_body = f"{text_body}\n\n---\nUnsubscribe in one click: {unsubscribe_url}"
        if html_body:
            html_body = (
                f"{html_body}<hr/><p style='font-size:12px;color:#666'>"
                f"<a href='{unsubscribe_url}'>One-click unsubscribe</a> from COMPETEX Sri Lanka alerts.</p>"
            )

    if provider == "console":
        logger.info(f"[EMAIL:console] To={to_email} Subject={subject}")
        return EmailDeliveryResult(delivered=True, provider="console", detail="Logged to console")

    if provider == "resend":
        if not settings.resend_api_key:
            logger.warning("RESEND_API_KEY not configured; falling back to console log")
            return EmailDeliveryResult(delivered=False, provider="resend_disabled", detail="Missing RESEND_API_KEY")
        resp = httpx.post(
            "https://api.resend.com/emails",
            headers={"Authorization": f"Bearer {settings.resend_api_key}"},
            json={
                "from": settings.email_from,
                "to": [to_email],
                "subject": subject,
                "text": text_body,
                **({"html": html_body} if html_body else {}),
            },
            timeout=10.0,
        )
        return EmailDeliveryResult(
            delivered=resp.status_code in (200, 201),
            provider="resend",
            detail=f"HTTP {resp.status_code}",
        )

    # Default: SMTP (Mailpit in local dev / Docker)
    msg = EmailMessage()
    msg["From"] = settings.email_from
    msg["To"] = to_email
    msg["Subject"] = subject
    if unsubscribe_url:
        msg["List-Unsubscribe"] = f"<{unsubscribe_url}>"
        msg["List-Unsubscribe-Post"] = "List-Unsubscribe=One-Click"
    msg.set_content(text_body)
    if html_body:
        msg.add_alternative(html_body, subtype="html")

    try:
        with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10) as server:
            if settings.smtp_user and settings.smtp_password:
                server.starttls()
                server.login(settings.smtp_user, settings.smtp_password)
            server.send_message(msg)
        return EmailDeliveryResult(delivered=True, provider="smtp", detail=f"{settings.smtp_host}:{settings.smtp_port}")
    except Exception as exc:
        logger.warning(f"SMTP delivery failed ({settings.smtp_host}:{settings.smtp_port}): {exc}")
        return EmailDeliveryResult(delivered=False, provider="smtp", detail=str(exc))
