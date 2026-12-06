# Run and share FactuScan with Docker

Install Docker Desktop on Windows/macOS (Linux containers), or Docker Engine with
Compose v2 on Linux. Python, Node.js, PostgreSQL, Redis and Tesseract are installed
inside the images; the recipient needs only Docker. The first build needs Internet
access for base images, Debian/Python/npm packages and the Next.js Google fonts.
Running already downloaded images does not need those package registries.

## Start the full application

From the **FactuScan repository root**, next to `compose.yaml`:

```powershell
docker compose up -d --build --wait
```

The first build takes several minutes. Subsequent starts reuse cached layers.
Open:

- Application: http://localhost:3000/register
- API documentation: http://localhost:8000/docs
- API readiness: http://localhost:8000/ready
- Local invitation inbox: http://localhost:8025

Use `localhost` consistently for the browser and API cookie sessions.
Close any manually started frontend/API servers using ports 3000/8000 first.
If the previous local Mailpit container is running, stop that inbox first:

```powershell
docker compose -f factu-scan-saas-backend/compose.mail.yaml stop
```

The existing local PostgreSQL/Redis containers can stay running: the new stack
does not publish their ports. Docker uses the separate `factuscan-docker` project
and creates fresh named volumes. Existing local accounts, database volumes and
host `storage/uploads` are not imported; register a new account in the Docker app.

From the backend directory instead, explicitly select both root files:

```powershell
docker compose -f ../compose.yaml -f ../compose.override.yaml up -d --build --wait
```

## What is packaged

| Service | Image / purpose |
| --- | --- |
| `backend` | FastAPI on Python 3.12, pinned Python requirements, PDFium/OpenCV and the synthetic confidence model |
| `worker` | Same backend image, Celery OCR worker and durable job dispatcher |
| `migrate` | Same backend image, applies Alembic migrations once before API/worker startup |
| `frontend` | Next.js standalone production server on Node 24, bundled assets/fonts/PDF worker |
| `postgres` | PostgreSQL 16, persistent database volume |
| `redis` | Redis 7, persistent queue volume with append-only persistence |
| `mailpit` | Local email inbox; messages stay on this computer |

The backend image contains **Tesseract plus French (`fra`) and English (`eng`)
language data**. The API and worker share the persistent `uploads` volume.
The model and its checksum metadata in `storage/models/` must be included when
sharing the source repository. They were trained on fictitious invoices.
Host `.env` files, virtual environments, `node_modules`, private documents and
training datasets are excluded from the Docker build contexts.

Health checks and dependency conditions wait for PostgreSQL/Redis, successful
migrations and the API before starting dependent services. This follows the
[Compose startup-order contract](https://docs.docker.com/compose/how-tos/startup-order/).
The migration container exiting with code **0** is normal.
Both application images run as non-root users.

`compose.yaml` contains runnable image references only. Docker automatically
merges `compose.override.yaml` to add source builds in this checkout.

## Start only the backend and OCR services

```powershell
docker compose up -d --build --wait backend worker mailpit
```

Compose also starts PostgreSQL, Redis and migrations. The frontend is omitted.

## Check and stop

```powershell
docker compose ps -a
docker compose logs --tail=100 backend worker migrate
docker compose exec -T backend tesseract --list-langs
docker compose exec -T backend python check_docker.py
docker compose down
```

The smoke check registers a uniquely named test tenant, creates and rasterizes a
fictitious invoice, uploads the PNG, waits for actual Celery/Tesseract OCR, checks
the extracted TTC and original download, and checks logout/login. It also checks
the packaged model checksum/library compatibility. It deletes its test tenant and
original afterward. No Python installation is needed on the host.

`down` keeps database, queue and original uploads in named volumes. Start again
with `docker compose up -d --wait`. **`down -v` deletes those data volumes**.

## Share prebuilt images without sharing the source

The prepared delivery is in `dist/docker/`: `factuscan-images.tar`, `compose.yaml`,
`RUN.txt` and `SHA256SUMS.txt`. This folder is ignored by Git because image archives
are large. Copy the whole folder to the recipient. Regenerate the archive after
future code/image changes using the command below.

After building successfully, export all five distinct images:

```powershell
docker image save -o factuscan-images.tar factuscan-backend:local factuscan-frontend:local postgres:16 redis:7-alpine axllent/mailpit:v1.33.0
```

Give the recipient **`factuscan-images.tar` and the root `compose.yaml`** in a new
folder. Do not include `compose.override.yaml` for this image-only distribution.
The recipient runs:

```powershell
docker image load -i factuscan-images.tar
docker compose -f compose.yaml up -d --pull never --wait
```

After the initial import, starting the entire application is one command. The
archive includes dependencies, so pulling/building is unnecessary. Each recipient
gets their own persistent volumes, accounts and invoices. Images do not contain
your existing database, uploaded documents or SMTP credentials.

The built archive is platform-specific (here, Linux/AMD64). For native ARM64
delivery, build the application images on that architecture and save matching
dependency images, or publish multi-platform application images with Buildx.
Native ARM64 builds have not been verified here.

## Share through a registry instead

Replace `YOUR_DOCKERHUB_NAME` with your account and choose an immutable version tag:

```powershell
docker tag factuscan-backend:local YOUR_DOCKERHUB_NAME/factuscan-backend:1.0.0
docker tag factuscan-frontend:local YOUR_DOCKERHUB_NAME/factuscan-frontend:1.0.0
docker login
docker push YOUR_DOCKERHUB_NAME/factuscan-backend:1.0.0
docker push YOUR_DOCKERHUB_NAME/factuscan-frontend:1.0.0
```

Give recipients `compose.yaml` and a root `.env` containing these image references:

```dotenv
BACKEND_IMAGE=YOUR_DOCKERHUB_NAME/factuscan-backend:1.0.0
FRONTEND_IMAGE=YOUR_DOCKERHUB_NAME/factuscan-frontend:1.0.0
```

They run `docker compose -f compose.yaml up -d --pull always --wait`. Private
registries also require their own `docker login`. Publishing is a separate action;
the repository setup does not upload images or credentials.

## Optional configuration

Defaults work without an environment file. Copy `.env.docker.example` to **`.env`
at the repository root** only if you want overrides. Local backend `.env` and
frontend `.env.local` remain for the manual development workflow and are not used
by the Docker builds or containers.

- To change the browser-facing API port, update `BACKEND_PORT` and
  `NEXT_PUBLIC_API_URL` together, then rebuild the frontend. `NEXT_PUBLIC_API_URL`
  is compiled into browser JavaScript; runtime variables cannot change it.
- To change the frontend port, update `FRONTEND_PORT` and `FRONTEND_URL` together.
- For a host port conflict on the inbox, set `MAILPIT_HTTP_PORT=8026`.
- For real email, set your SMTP variables; see [Gmail SMTP](gmail-smtp.md).
- The PostgreSQL password is used in a connection URL: use URL-safe characters
  (letters, digits, `_`, `-`) in `POSTGRES_PASSWORD`. Set it before initializing
  the database. Changing it later also requires changing the database role password.

This setup serves a local demo over HTTP with ports bound to `127.0.0.1`.
For access from another machine, bind the application ports to the intended network
interface, build with a browser-reachable API URL, and set the matching frontend
origin. A public deployment also needs HTTPS, `COOKIE_SECURE=true`, its own database
password and real SMTP configuration. The same prebuilt localhost frontend works
for recipients running Docker on their own computer.

## Verification on 20 November 2026

Verified with Docker Desktop Linux/AMD64 and Docker Compose v5.5.1:

- Backend Linux image build, pinned requirements installation and `pip check`.
- Next.js standalone Linux production build, including TypeScript checks.
- Full `up -d --build --wait`, automatic migrations and all service health checks.
- Real PNG upload through FastAPI, shared storage, Celery, French Tesseract,
  expected extracted TTC, authenticated original download and model loading.
- Edge browser registration, reload/session persistence, logout, invalid-password
  feedback, login and the 390px mobile layout.
- Image-only Compose startup using the delivery Compose file, without builds.
- Database record and uploaded file persistence across `down` and `up`.
- Host environment files and private host uploads excluded from images.
- Exported five-image archive successfully imported with `docker image load`.

The verification stack used ports 13000/18000/18025 to coexist with the existing
local application; the delivery uses 3000/8000/8025. Generated test accounts and
probe data were removed. The previous manually started application was preserved.
