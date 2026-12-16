"""PyInstaller entry point for the standalone masrishield executable."""

from masrishield.cli import main

if __name__ == "__main__":
    raise SystemExit(main())
