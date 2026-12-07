"""SMTP transport; no token logging, file outbox or simulated success."""
import smtplib
import ssl
from contextlib import contextmanager
from email.message import EmailMessage
from urllib.parse import urlencode
import httpx

from app.core.config import get_settings
from app.core.errors import DomainError


def local_delivery():
    settings = get_settings()
    return settings.email_transport == "smtp" and settings.smtp_host.lower() in {"127.0.0.1", "localhost", "::1", "mailpit"} and settings.smtp_port == 1025


@contextmanager
def smtp_session():
    settings = get_settings()
    if settings.smtp_ssl and settings.smtp_starttls:
        raise DomainError(503, "email_configuration", "La configuration e-mail active deux modes TLS incompatibles. Choisissez SMTP_SSL ou SMTP_STARTTLS.")
    try:
        connection = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=10, context=ssl.create_default_context()) if settings.smtp_ssl else smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=10)
        with connection as smtp:
            if settings.smtp_starttls:
                smtp.starttls(context=ssl.create_default_context())
            if settings.smtp_username:
                smtp.login(settings.smtp_username, settings.smtp_password)
            yield smtp
    except smtplib.SMTPAuthenticationError:
        raise DomainError(503, "email_authentication", "Le serveur e-mail a refusé les identifiants SMTP. Vérifiez le nom d’utilisateur et le mot de passe d’application ou la clé SMTP du fournisseur.") from None
    except (OSError, smtplib.SMTPException):
        raise DomainError(503, "email_delivery_failed", "L’envoi de l’invitation a échoué. Vérifiez le serveur SMTP ou démarrez la boîte e-mail locale, puis réessayez.") from None


def send_invitation(email, organization_name, role, token):
    settings = get_settings()
    if settings.email_transport == "disabled":
        raise DomainError(503, "email_disabled", "L’envoi d’invitations n’est pas configuré. Activez un fournisseur e-mail HTTPS pour ce déploiement.")
    url = settings.frontend_url.rstrip("/") + "/accept-invite#" + urlencode({"token": token})
    message = EmailMessage()
    message["Subject"] = "Invitation à rejoindre FactuScan"
    message["From"], message["To"] = settings.smtp_from, email
    label = "administrateur" if role == "admin" else "membre"
    message.set_content(f"Vous êtes invité(e) à rejoindre {organization_name} en tant que {label}.\n\n"
                        f"Acceptez l’invitation :\n{url}\n\n"
                        f"Ce lien personnel expire dans {settings.invitation_hours} heures. "
                        "Si vous n’attendiez pas cette invitation, ignorez ce message.")
    if settings.email_transport == "resend":
        if not settings.resend_api_key:
            raise DomainError(503, "email_configuration", "La clé du fournisseur e-mail HTTPS n’est pas configurée.")
        try:
            response = httpx.post("https://api.resend.com/emails",
                headers={"Authorization": f"Bearer {settings.resend_api_key}"},
                json={"from": settings.smtp_from, "to": [email], "subject": str(message["Subject"]),
                      "text": message.get_content()}, timeout=10)
            response.raise_for_status()
            if not response.json().get("id"):
                raise ValueError("No delivery receipt")
        except (httpx.HTTPError, ValueError):
            # Provider responses can contain personal information; never echo them or the key.
            raise DomainError(503, "email_delivery_failed", "Le fournisseur e-mail HTTPS a refusé l’envoi. Vérifiez la clé, le domaine expéditeur et le quota du fournisseur.") from None
        return
    with smtp_session() as smtp:
        if smtp.send_message(message):
            raise smtplib.SMTPException("Recipient refused")

