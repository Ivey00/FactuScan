import subprocess
import sys

from app.core.config import BACKEND_ROOT


def test_worker_can_resolve_model_foreign_keys_in_fresh_process():
    result = subprocess.run([sys.executable, "-c",
        "from app.processing.tasks import process; from app.db.base import Base; "
        "assert {'users', 'client_folders', 'invoices', 'processing_jobs'} "
        "<= {table.name for table in Base.metadata.sorted_tables}"],
        cwd=BACKEND_ROOT, capture_output=True, text=True, timeout=45)
    assert result.returncode == 0, result.stderr
