"""Migrate once, supervise API + UI, and stop both if either child exits."""
import os
from pathlib import Path
import signal
import subprocess
import sys
import time
from urllib.error import URLError
from urllib.request import urlopen

ROOT = Path("/opt/factuscan")


def main():
    env = os.environ.copy()
    if not env.get("DATABASE_URL"):
        raise SystemExit("DATABASE_URL is required. Connect your Render Postgres database.")
    public = env.get("FRONTEND_URL") or env.get("RENDER_EXTERNAL_URL")
    if not public:
        raise SystemExit("Set FRONTEND_URL for local testing, or deploy as a Render web service.")
    env["FRONTEND_URL"] = public.rstrip("/")
    env.setdefault("CORS_ORIGINS", env["FRONTEND_URL"])
    # Free services have no pre-deploy command. Migrations must succeed before serving traffic.
    subprocess.run([sys.executable, "-m", "alembic", "upgrade", "head"],
                   cwd=ROOT / "backend", env=env, check=True)
    children, stopping = [], False

    def stop(*_):
        nonlocal stopping
        stopping = True
        for process in children:
            if process.poll() is None:
                process.terminate()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        api = subprocess.Popen([sys.executable, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1",
            "--port", "8000", "--workers", "1", "--timeout-graceful-shutdown", "20"],
            cwd=ROOT / "backend", env=env)
        children.append(api)
        deadline = time.monotonic() + 90
        while time.monotonic() < deadline and not stopping:
            if api.poll() is not None:
                raise RuntimeError("The API exited during startup; inspect the preceding logs.")
            try:
                with urlopen("http://127.0.0.1:8000/ready", timeout=2) as response:
                    if response.status == 200:
                        break
            except (URLError, TimeoutError, OSError):
                pass
            time.sleep(0.25)
        else:
            if not stopping:
                raise RuntimeError("API readiness timed out. Check database connectivity and migrations.")
            return 0
        env["HOSTNAME"] = "0.0.0.0"
        children.append(subprocess.Popen(["node", "server.js"], cwd=ROOT / "frontend", env=env))
        while not stopping:
            for child in children:
                if child.poll() is not None:
                    raise RuntimeError("An application process exited; stopping the service so Render can restart it.")
            time.sleep(0.5)
        return 0
    finally:
        stop()
        deadline = time.monotonic() + 25
        for child in children:
            try:
                child.wait(timeout=max(0.1, deadline - time.monotonic()))
            except subprocess.TimeoutExpired:
                child.kill()
                child.wait()


if __name__ == "__main__":
    raise SystemExit(main())
