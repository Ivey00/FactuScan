# Deploy FactuScan on Render Free

This repository includes a tested free demo profile. It runs Next.js, FastAPI and one sequential OCR processor inside one Render web service. PostgreSQL stores accounts, sessions, invoice data, the existing processing jobs and original PDF/image bytes. No paid worker, Redis instance, persistent disk or external storage bucket is provisioned.

This prepares deployment files; it does not create resources in your Render account or push your code to GitHub.

## Free hosting limits

Render currently provides 750 monthly free web-service hours per workspace. One service uses about 744 hours in a 31-day month if continuously active; other free services share that allowance. Idle services sleep after 15 minutes. Free PostgreSQL is limited to 1GB and expires after 30 days, without managed backups. Normal SMTP ports are blocked. Bandwidth and build usage have separate quotas. These limits make this a demo profile, not permanent production hosting. Check your workspace's actual usage and billing settings, especially if a payment method is attached. [Render free-tier documentation](https://render.com/docs/free)

## 1. Commit and push the project

Use the existing repository and your normal Git workflow. Your current branch was `master` when this guide was prepared.

```powershell
git status
git add .
git commit -m "Prepare free Render demo deployment"
git push origin master
```

Review the staged changes before committing. The required files include `render.yaml`, `deploy/render/`, the backend storage/processing changes and migration, the frontend configuration, and both frontend package files. Local `.env` files, uploads, `.qa` reports and backups are excluded by `.gitignore`. Never commit database URLs, email keys or private originals. Existing local Docker data is not copied to Render; the new database starts empty.

## 2. Create a Blueprint in Render

1. Sign in at [dashboard.render.com](https://dashboard.render.com/) and connect the Git provider containing this repository.
2. Select **New → Blueprint** and choose the repository and branch containing these changes.
3. Use **`render.yaml`** from the repository root. Leave the root directory at the repository root; do not select the frontend or backend subdirectory.
4. Review the proposed resources: `factuscan-free` must be a **Free web service**, and `factuscan-free-db` must be **Free PostgreSQL**. There should be no worker, disk, Key Value, cron or paid preview resource.
5. Create/deploy the Blueprint. Render builds the included combined Dockerfile and connects the internal database URL automatically.

The Blueprint sets both plans explicitly to `free`; Render's paid defaults are not used. It pins PostgreSQL 16 and places both services in Frankfurt. Its structure was checked against [Render's official Blueprint schema](https://render.com/schema/render.yaml.json). Render still validates repository/account availability during creation. See the [Blueprint reference](https://render.com/docs/blueprint-spec) for field behavior.

If you already have a free PostgreSQL instance, Render only allows one active free instance per workspace. Do not delete another application's data to make space. Use a dedicated existing FactuScan database with a separately reviewed connection configuration, or choose another database arrangement before deploying. If resources with these names already exist, review them before letting a Blueprint modify them.

## 3. Wait for the first deployment

The expected runtime sequence in the service logs is:

1. Alembic applies migrations, including `0007_database_originals`.
2. FastAPI starts on the container's private loopback port 8000.
3. The supervisor waits for API/database readiness.
4. Next.js starts on Render's public `$PORT`.
5. Render checks `/ready` through Next.js and marks the service healthy.

No dashboard shell, paid pre-deploy command or separate migration service is needed. If migrations fail, the service fails startup instead of serving an incomplete database.

Use the URL displayed by Render, such as `https://factuscan-free-xxxx.onrender.com`. The actual generated hostname may differ. Open `/register`, create an account, and then open `/dashboard`.

The service obtains `FRONTEND_URL` from Render's `RENDER_EXTERNAL_URL`. API requests, document downloads and session cookies use the same public origin; there is no separate API hostname or cross-site cookie configuration. The build uses a relative `/api/v1` URL and forwards it to the internal API. API documentation is available at `/docs`.

For a custom domain, set `FRONTEND_URL=https://your-domain.example` in the service environment and redeploy. Set `CORS_ORIGINS` to the intended browser origins if additional origins are needed. Keep `COOKIE_SECURE=true` on Render.

## 4. Verify the deployed app

Try a small, non-sensitive test invoice first:

1. Register and refresh the page to verify the session persists.
2. Create a client folder and upload a one-page PDF.
3. Wait for it to leave the pending state and inspect the extracted fields.
4. Download the original and compare it to the uploaded file.
5. Try a small PNG/JPEG scan to exercise Tesseract, not only the PDF text layer.
6. Verify and validate fields; the dashboard's validated TTC totals should update.
7. Use Render's manual restart/redeploy action, then confirm your account, invoice and original remain available.

Sequential OCR is deliberate on the free instance. Large or difficult documents can be slow. The profile reduces the PDF render pixel budget and accepts images up to four megapixels; higher-resolution images receive an explicit resize error. Existing format, 20MB and 20-page limits otherwise remain. Start with one or two pages rather than treating this free demo as a batch-processing service.

If Render stops the container while an invoice is processing, the existing database lease/retry mechanism recovers the job after the lease expires, which can take up to about 15 minutes. There is no guaranteed processing while the web service is asleep, and no keep-alive workaround is configured.

## 5. Optional invitation email over HTTPS

Registration and login do not require an email provider. Outgoing invitations default to a clearly disabled state. Local Mailpit and normal SMTP settings are not used by this hosted profile.

An optional Resend HTTPS transport is implemented using the existing `httpx` dependency. To enable it:

1. Set up an account and an allowed sender with Resend. Check its current sending/domain restrictions and quota in the provider dashboard.
2. In the Render web service's **Environment** settings, set:

```text
EMAIL_TRANSPORT=resend
RESEND_API_KEY=your-secret-key
SMTP_FROM=FactuScan <invitations@your-verified-domain.example>
```

3. Save and redeploy. The team invitation screen will report HTTPS delivery mode.

The historical `SMTP_FROM` setting supplies the sender address for both transports. Requests use `https://api.resend.com/emails`; no provider SDK or SMTP connection is needed. A failed or unconfigured provider returns an actionable error and never pretends that delivery succeeded. Provider acceptance still does not guarantee inbox delivery. [Resend send-email API](https://resend.com/docs/api-reference/emails/send-email)

## 6. Back up before the free database expires

Invoice originals are stored in PostgreSQL for this profile, so a complete database backup includes them as well as accounts, sessions, extracted data and audit history. The application limits original bytes to 500MiB to leave room inside the 1GB database; this is a deployment capacity limit, separate from subscription page quotas. Soft deletion preserves originals for audit and does not reclaim that capacity.

To make a backup from Windows with Docker Desktop:

1. In the database's Render dashboard, temporarily allow your current public IP under external connection access. The Blueprint starts with external connections blocked.
2. Copy the **External Database URL** into the `RENDER_DATABASE_URL` environment variable in your local PowerShell session. Do not put it in a tracked file or share it in screenshots.
3. Run the included helper:

```powershell
# Set this locally using the secret URL from Render:
$env:RENDER_DATABASE_URL = 'paste-your-external-database-url-here'
powershell -ExecutionPolicy Bypass -File .\scripts\backup-render.ps1
Remove-Item Env:\RENDER_DATABASE_URL
```

The execution-policy override applies only to that helper process. It does not change your system policy. The helper uses PostgreSQL 16 `pg_dump`, requires TLS, and writes a custom-format dump into the ignored `backups/` directory. Restore external connection restrictions afterward. Store the dump securely outside Git and verify a restore to a separate test database before relying on it.

Before expiry, choose a database with an appropriate longer-term plan or export your data and end the demo. Do not treat the free database as a permanent archive. To switch to an externally managed database, supply its connection URL and plan the migration explicitly; this Blueprint does not automatically migrate data or create external accounts.

## 7. Subsequent releases

Automatic deploys are disabled to avoid consuming build allowance on every push. After pushing an update, use **Manual Deploy → Deploy latest commit** for the web service. Sync the Blueprint when you intentionally change its resource/environment definitions. Keep the root build context and combined Dockerfile settings.

The existing local workflow remains:

```powershell
docker compose up -d --build --wait
```

It continues to use separate frontend/API/Celery services, Redis, filesystem storage, and the full optional confidence-model dependencies. The free image disables trained ML confidence and omits its heavy optional Python packages; it retains real OCR, heuristic confidence, arithmetic checks, validation, audit and exports. Moving to paid/scaled hosting should use the normal worker deployment and shared storage rather than scaling this embedded single-processor profile.

## Implementation and verification

Deployment support lives in `render.yaml` and `deploy/render/`. The supervisor runs migrations, monitors both server processes and terminates the service if either exits. It handles termination signals so Render can restart the complete unit.

Optional backends are selected by environment:

| Setting | Normal local default | Render free profile |
| --- | --- | --- |
| `STORAGE_BACKEND` | `local` | `database` |
| `PROCESSING_MODE` | `celery` | `embedded` |
| `EMAIL_TRANSPORT` | `smtp` | `disabled`, optional `resend` |
| `ML_CONFIDENCE_ENABLED` | `true` | `false` |
| `COOKIE_SECURE` | `false` locally | `true` |
| `DATABASE_STORAGE_LIMIT_MB` | `0` (no added cap) | `500` |
| `OCR_MAX_PIXELS` | `16000000` | `4000000` |
| `MAX_IMAGE_PIXELS` | `25000000` | `4000000` |
| `OCR_TIMEOUT_SECONDS` | `30` | `120` |

Database originals are committed in the same transaction as the invoice and quota reservation. Failure rolls them back together. Temporary files for downloads and OCR are released afterward. The existing document authorization and immutable audit rules remain authoritative. Existing local originals are not silently imported into a different storage backend.

Validation completed locally:

- Official Render JSON Schema validation of the free-only Blueprint.
- Combined Docker image build using the committed package lock, including the Next.js production build.
- Frontend lint and TypeScript checks.
- Next.js updated to 16.5.x; npm audit reported zero known vulnerabilities at verification time.
- 74 backend checks across the new profile, invoice workflows, authentication, reviews, invitations, exports, API keys, dashboard and normal Celery bootstrap.
- A disposable integration deployment with a 512MiB memory limit and a 0.1 CPU quota: startup migrations, cookie-based registration/session, real PDF extraction and image OCR, authenticated original downloads, dashboard data, and persistence after deleting/recreating the application container all passed. The sample workload peaked at approximately 211MiB. This is a small-document test, not a guarantee for arbitrary documents or concurrent users.

Reproduce the constrained integration check without touching your application database:

```powershell
docker build -f deploy/render/Dockerfile -t factuscan-render-free:check .
node scripts/check-render-free.mjs
```

The script creates uniquely named temporary containers and an isolated test database, then removes them. It sends no email. Its report is `.qa/render-free-check.json`. This checks the local container under free-like limits; a deployment in your actual Render account has not been performed by the agent.

## Troubleshooting

| Symptom | Action |
| --- | --- |
| First visit takes a long time | Allow the sleeping service to wake up; check deployment status and logs. |
| Database unavailable at startup | Check database expiry/status and the automatically supplied internal `DATABASE_URL`. |
| Build cannot find frontend/backend files | Use repository root context and `deploy/render/Dockerfile`, not a subdirectory root. |
| Build fails copying `/ui/public` | Deploy the latest Dockerfile, which creates this optional directory during the build. Git does not preserve empty directories. |
| Login works locally but fails on the hosted URL | Use the single Render URL; remove old direct-API overrides; check `FRONTEND_URL` and secure cookies. |
| Invoice remains pending after restart | Allow lease recovery; inspect logs; ensure `PROCESSING_MODE=embedded`. |
| Image rejected for resolution | Resize below four megapixels for this free profile. |
| Deployment storage is full | Back up and move to adequate storage; page quota and storage capacity are different. |
| Invitations unavailable | Configure the optional HTTPS provider; activating the app's Pro plan does not configure email hosting. |
| Service exceeds memory on a large document | Use a smaller test document or adequate paid compute; the free profile is intended for a small demo. |
