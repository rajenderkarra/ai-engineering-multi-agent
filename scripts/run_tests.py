"""Run the credential-free unit suite with the active Python interpreter."""

import subprocess
import sys
from pathlib import Path

if __name__ == "__main__":
    repository_root = Path(__file__).resolve().parents[1]
    raise SystemExit(
        subprocess.call(
            [sys.executable, "-m", "pytest", "tests/unit", "-v"],
            cwd=repository_root,
        )
    )
