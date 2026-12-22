import subprocess
import sys
from pathlib import Path


BACKEND_DIR = Path(__file__).resolve().parent.parent / 'backend'


def main():
    subprocess.run(
        [sys.executable, str(BACKEND_DIR / 'manage.py'), 'run_telegram_bot'],
        cwd=BACKEND_DIR,
        check=True,
    )


if __name__ == '__main__':
    main()
