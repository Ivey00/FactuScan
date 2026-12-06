import smtplib
from unittest.mock import MagicMock

import pytest

from app.core.config import get_settings
from app.core.errors import DomainError
from app.modules.invitations.delivery import send_invitation, smtp_session
from scripts.check_smtp import main


@pytest.fixture
def transport(monkeypatch):
    settings = get_settings().model_copy(update={"smtp_host": "smtp.example.com", "smtp_port": 587,
        "smtp_username": "sender@example.com", "smtp_password": "private-test-password", "smtp_from": "sender@example.com",
        "smtp_starttls": True, "smtp_ssl": False})
    monkeypatch.setattr("app.modules.invitations.delivery.get_settings", lambda: settings)
    monkeypatch.setattr("scripts.check_smtp.get_settings", lambda: settings)
    client = MagicMock()
    client.send_message.return_value = {}
    client.noop.return_value = (250, b"OK")
    connection = MagicMock()
    connection.__enter__.return_value = client
    plain, tls = MagicMock(return_value=connection), MagicMock(return_value=connection)
    monkeypatch.setattr(smtplib, "SMTP", plain)
    monkeypatch.setattr(smtplib, "SMTP_SSL", tls)
    return settings, client, plain, tls


@pytest.mark.parametrize("implicit_tls", [False, True])
def test_smtp_modes_authenticate_and_send_with_correct_tls(transport, implicit_tls):
    settings, client, plain, tls = transport
    settings.smtp_ssl, settings.smtp_starttls = implicit_tls, not implicit_tls
    settings.smtp_port = 465 if implicit_tls else 587
    send_invitation("recipient@example.com", "Cabinet Test", "member", "x" * 64)
    assert tls.called == implicit_tls and plain.called != implicit_tls
    assert client.starttls.called != implicit_tls
    client.login.assert_called_once_with("sender@example.com", "private-test-password")
    message = client.send_message.call_args.args[0]
    assert message["To"] == "recipient@example.com" and "accept-invite#token=" in message.get_content()


def test_authentication_failure_is_actionable_and_does_not_expose_password(transport):
    _, client, _, _ = transport
    client.login.side_effect = smtplib.SMTPAuthenticationError(535, b"invalid")
    with pytest.raises(DomainError) as error:
        send_invitation("recipient@example.com", "Cabinet", "member", "x" * 64)
    assert error.value.code == "email_authentication"
    assert "private-test-password" not in error.value.message
    client.send_message.assert_not_called()


def test_conflicting_tls_flags_fail_before_connecting(transport):
    settings, _, plain, tls = transport
    settings.smtp_ssl = True
    with pytest.raises(DomainError) as error:
        with smtp_session():
            pass
    assert error.value.code == "email_configuration"
    plain.assert_not_called()
    tls.assert_not_called()


def test_connection_check_authenticates_without_sending_email(transport, capsys):
    _, client, _, _ = transport
    assert main() == 0
    assert "No email was sent" in capsys.readouterr().out
    client.login.assert_called_once()
    client.noop.assert_called_once()
    client.send_message.assert_not_called()
