# Gmail delivery and invitation troubleshooting

## Why the email did not reach Gmail

The initial development configuration sends invitations to the **local Mailpit
inbox**, not an external email provider. With `SMTP_HOST=127.0.0.1` and port 1025,
messages are visible at http://localhost:8025. Sending from a Pro organization to
an existing Free account is supported. The destination account keeps its own
Free organization when it joins the Pro cabinet.

The UI now states the delivery destination explicitly. Local mode has a persistent
notice and an **Ouvrir la boîte de test** link. Success messages distinguish
local capture from handoff to an external SMTP server.

## Configure Gmail

Gmail needs an **app password**, rather than a generic API key or your normal
Google password. Enable [2-Step Verification and create an app password](https://support.google.com/accounts/answer/185833?hl=en),
then open [Google App passwords](https://myaccount.google.com/apppasswords).
If your account does not offer app passwords, follow Google's account-policy
guidance on that page; an administrator may need to allow them.

In **`factu-scan-saas-backend/.env`**, add or replace the SMTP entries together:

```dotenv
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_STARTTLS=true
SMTP_SSL=false
SMTP_USERNAME=your-address@gmail.com
SMTP_FROM=your-address@gmail.com
SMTP_PASSWORD=your-16-character-app-password
```

Use your full sender address for username/from, and paste the app password
without the grouping spaces. Enter credentials only in the backend environment
file, never the frontend environment, a tracked example file or chat. Keep your
existing database, Redis, OCR and other settings. The implementation does not
replace your working `.env` with placeholders.

Port 587 uses STARTTLS. An alternative is port 465 with `SMTP_SSL=true` and
`SMTP_STARTTLS=false`; never enable both TLS modes. See
[Google's SMTP documentation](https://developers.google.com/workspace/gmail/imap/imap-smtp).

From the backend directory, check connection, TLS and authentication:

```powershell
.\.venv\Scripts\python.exe -m scripts.check_smtp
```

This command sends **no email**. It uses the same SMTP connection logic as
invitations and never prints credentials. It distinguishes a connected local
test inbox from an external SMTP connection and reports authentication failures
without exposing provider responses or passwords.

After saving the settings, restart FastAPI in its terminal so it reads the new
environment. An existing `--reload` process need not watch `.env` changes.
Restart with your usual command, for example:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Refresh the frontend, open **Équipe → Invitations**, and confirm it shows the
configured email server instead of the local test notice. Click **Renvoyer**
on the pending invitation (wait a minute after the previous send if necessary).
Changing settings does not forward messages that were already captured locally.
Use the newest link; resending invalidates the old one. Check Gmail's spam folder
if authentication/send succeed but no message appears.

The sender can send to a different address/account; the recipient does not need
Pro. For testing on this computer, keep `FRONTEND_URL=http://localhost:3000`.
For recipients using another computer, it must instead be a reachable frontend
URL, because localhost links point to the recipient's own computer.

## Notifications inside FactuScan

Existing accounts now have a **notification bell** and **Équipe → Invitations
reçues**. Pending invitations addressed to that account appear regardless of the
active organization or its plan. The bell refreshes every 15 seconds while active
and when the window receives focus. The personal list also has **Actualiser**.
Open the recipient account in another browser/private window to test two accounts
without sharing one browser session.

Choose **Rejoindre**, then paste the invitation link received by email, or open
that email link directly. The notification does not grant membership on its own:
email-link confirmation is still required. This preserves the existing recipient
proof even though regular account registration does not verify email ownership.
New and existing accounts can still accept directly from `/accept-invite#token=...`.

Acceptance selects the invited Pro organization and preserves the recipient's
other organizations. Expired, revoked or accepted invitations leave the pending
list. Users with no remaining membership can also view their received invitations.

## Engineering changes and verification

- SMTP transport supports STARTTLS and implicit TLS, rejects conflicting flags,
  and provides an actionable authentication error. `scripts.check_smtp` reuses
  that connection code for a check without sending mail.
- Authenticated delivery metadata exposes only local/SMTP mode and the local
  inbox link, to authorized organization managers. No credentials are returned.
- `GET /api/v1/invitations/received` is paginated and uses the signed-in account's
  email, never an organization/email supplied by the caller.
- `POST /api/v1/invitations/received/{id}/accept` additionally requires
  `{token}` from the email. It checks the exact recipient, token, expiry, state
  and destination quota under the existing organization/invitation locks.
- Shared TypeScript contracts now include delivery and received-invitation
  schemas. No database migration is needed.

Regression coverage includes personal invitation isolation, wrong/missing token,
revoked/expired links, Free-to-Pro joining with retained personal organization,
TLS modes, credential rejection and the check command's no-send behavior.
The browser notification test uses guarded disposable local fixtures and does
not send email. The outgoing browser email test refuses external SMTP to avoid
sending QA messages through your Gmail account.

Verified: **129 backend tests passed** (including 14 focused invitation/SMTP
tests), frontend lint/typecheck/production build passed, and the real browser
received-invitation flow passed on desktop/mobile. The connection check detected
the current local inbox configuration and sent no email.

```powershell
# Backend directory
.\.venv\Scripts\python.exe -m pytest tests/test_team_invitations.py tests/test_email_delivery.py -q
# Repository root
node scripts/check-auth-ui.mjs --received-flow
```

Real Gmail delivery remains dependent on your credentials and must be verified
after configuring them. Local SMTP success does not verify Gmail delivery.
