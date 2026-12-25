"""Start the site on a server: update the database, then serve with production settings.

    uv sync --extra postgres --extra server --no-dev
    uv run python scripts/start_server.py

Reads `.env` (see `.env.example`). Safe to run on every deploy. On a test server set
DEMO_USERS=1 to create the demo logins; never do that on a public site.
"""

import os
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def main():
    os.chdir(ROOT)
    os.environ.setdefault("DJANGO_SETTINGS_MODULE", "config.settings.prod")
    populate = ["populate"]
    if os.environ.get("DEMO_USERS") == "1":
        populate.append("--demo-users")
    for command in (["migrate", "--noinput"], populate, ["collectstatic", "--noinput"]):
        print(f"[run] manage.py {' '.join(command)}", flush=True)
        subprocess.run([sys.executable, "manage.py", *command], check=True)
    port = os.environ.get("PORT", "8000")
    if sys.platform == "win32":
        serve = ["waitress-serve", f"--port={port}", "config.wsgi:application"]
    else:
        workers = os.environ.get("WEB_CONCURRENCY", "3")
        serve = ["gunicorn", "config.wsgi", "--bind", f"0.0.0.0:{port}"]
        serve += ["--workers", workers, "--access-logfile", "-"]
    program = shutil.which(serve[0], path=str(Path(sys.executable).parent))
    program = program or shutil.which(serve[0])
    if program is None:
        sys.exit("Server packages are missing: uv sync --extra postgres --extra server")
    print(f"[serve] port {port}", flush=True)
    if sys.platform == "win32":
        sys.exit(subprocess.call([program, *serve[1:]]))
    os.execv(program, serve)


if __name__ == "__main__":
    main()
