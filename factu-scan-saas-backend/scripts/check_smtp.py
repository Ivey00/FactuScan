"""Check SMTP connection/TLS/authentication without sending any email."""
from app.core.config import get_settings
from app.core.errors import DomainError
from app.modules.invitations.delivery import local_delivery, smtp_session


def main():
    settings = get_settings()
    try:
        with smtp_session() as smtp:
            status, _ = smtp.noop()
            if status != 250:
                print("SMTP check failed: server did not acknowledge the connection. No email was sent.")
                return 1
    except DomainError as error:
        print(f"SMTP check failed: {error.message} No email was sent.")
        return 1
    if local_delivery():
        print("Local test inbox connected: http://localhost:8025. Gmail/external delivery is not configured. No email was sent.")
    else:
        print(f"SMTP connection{' and authentication' if settings.smtp_username else ''} succeeded. No email was sent.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
