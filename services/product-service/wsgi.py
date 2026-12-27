"""Entry point for gunicorn. Waits for the database, then starts the app."""
import time

from app import app, init_db

for attempt in range(1, 31):
    try:
        init_db()
        break
    except Exception as error:  # the database may still be starting
        print(f"Database not ready (attempt {attempt}/30): {error}", flush=True)
        time.sleep(2)
else:
    raise SystemExit("The database never became available")

__all__ = ["app"]
