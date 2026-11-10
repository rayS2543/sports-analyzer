import os
from pathlib import Path
import sqlite3
import subprocess
import sys


def test_running_tests_does_not_clear_the_development_cache(tmp_path):
    sentinel = tmp_path / "development.db"
    with sqlite3.connect(sentinel) as conn:
        conn.execute("CREATE TABLE api_cache (key TEXT PRIMARY KEY, value TEXT, expires_at REAL, updated_at REAL)")
        conn.execute("INSERT INTO api_cache VALUES ('keep-me', '{}', NULL, 0)")
    result = subprocess.run(
        [sys.executable, "-m", "pytest", "backend/tests/test_cache_and_overview.py::test_db_cache_basic_lifecycle", "-q"],
        cwd=Path(__file__).resolve().parents[2],
        env={**os.environ, "SPORTS_ANALYZER_DB_PATH": str(sentinel)},
        capture_output=True,
        text=True,
        timeout=30,
    )
    assert result.returncode == 0, result.stdout + result.stderr
    with sqlite3.connect(sentinel) as conn:
        assert conn.execute("SELECT key FROM api_cache WHERE key = 'keep-me'").fetchone() is not None
