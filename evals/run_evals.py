"""Entry point for running the evaluation suite."""

import subprocess
import sys
import os


def main():
    evals_dir = os.path.dirname(os.path.abspath(__file__))
    result = subprocess.run(
        [sys.executable, "-m", "pytest", evals_dir, "-v", "--tb=short"],
        cwd=os.path.join(evals_dir, ".."),
    )
    sys.exit(result.returncode)


if __name__ == "__main__":
    main()
