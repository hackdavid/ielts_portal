"""Set up everything needed to run locally: database, content, media, demo logins.

    uv run python scripts/setup_demo_data.py
    uv run python manage.py runserver

Safe to run again. An existing database is upgraded, not replaced; a copy is kept
as `db.sqlite3.bak` first. Nothing is downloaded or generated: the audio and images
are already in `data/media/seed/`.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main() -> int:
    db = Path(os.environ.get("DJANGO_SQLITE_PATH", ROOT / "db.sqlite3"))
    db = db if db.is_absolute() else ROOT / db
    if not os.environ.get("DATABASE_URL") and db.exists() and db.stat().st_size:
        shutil.copy2(db, db.with_name(db.name + ".bak"))
        print(f"[backup] {db.name}.bak", flush=True)
    for command in (["migrate", "--noinput"], ["populate", "--demo-users"]):
        print(f"[run] manage.py {' '.join(command)}", flush=True)
        subprocess.run([sys.executable, "manage.py", *command], cwd=ROOT, check=True)
    print(
        "\nStart with: uv run python manage.py runserver\n"
        "Then open http://127.0.0.1:8000/accounts/login/\n"
        "  admin   / admin12345     Admin: all clients, /manage/ and /admin/\n"
        "  teacher / teacher12345   Client: Kathmandu Demo Institute, /client/\n"
        "  anjali  / anjali12345    Student of that client, with history (IELTS)\n"
        "  learner / learner12345   Student of that client (PTE)\n"
        "  student / student12345   Student from the website (default client, IELTS)"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
