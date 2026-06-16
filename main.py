"""
Raw Material Import Tracker — DBL Ceramics

Main entry point. Run this file to start the application:

    python main.py
"""

from database import create_tables
from ui import run


def main() -> None:
    """Set up the database and launch the terminal interface."""
    print("\n  Starting Raw Material Import Tracker...")
    create_tables()
    run()


if __name__ == "__main__":
    main()
