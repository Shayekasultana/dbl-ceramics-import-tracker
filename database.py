"""
Database connection and setup for the Raw Material Import Tracker.

SQLite stores all data in a single file on your computer — no database
server or extra packages are required. Python's built-in sqlite3 module
handles everything.
"""

import sqlite3
from pathlib import Path

# Path to the database file (relative to this script's folder)
DB_PATH = Path(__file__).parent / "output" / "imports.db"


def connect_database() -> sqlite3.Connection:
    """
    Open a connection to the SQLite database at output/imports.db.

    If the output/ folder does not exist yet, it is created automatically.
    The connection uses row_factory so you can read columns by name,
    for example: row["material_name"].

    Returns:
        An active sqlite3.Connection object ready for queries.

    Example:
        connection = connect_database()
        rows = connection.execute("SELECT * FROM imports").fetchall()
        connection.close()
    """
    # Make sure the output folder exists before we try to save the database file
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)

    # Connect to the file — SQLite creates imports.db if it does not exist yet
    connection = sqlite3.connect(DB_PATH)

    # Lets us access each column by name instead of by index number
    connection.row_factory = sqlite3.Row

    return connection


def create_tables() -> None:
    """
    Create the imports table if it does not already exist.

    Call this once when the application starts. Running it again is safe —
    CREATE TABLE IF NOT EXISTS skips creation when the table is already there.

    Table columns:
        id              — Auto-generated unique ID for each record
        material_name   — Name of the raw material (e.g. "Ball Clay")
        supplier_country— Country the supplier is based in
        supplier_name   — Name of the supplier company
        quantity        — Amount being imported
        unit            — Unit of measurement (e.g. "tons", "kg")
        arrival_date    — Expected or actual arrival date (stored as YYYY-MM-DD text)
        cost_usd        — Total cost in US dollars
        status          — Shipment status (defaults to "pending")
        notes           — Optional extra details
    """
    create_imports_table = """
        CREATE TABLE IF NOT EXISTS imports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            material_name TEXT NOT NULL,
            supplier_country TEXT NOT NULL,
            supplier_name TEXT NOT NULL,
            quantity REAL NOT NULL,
            unit TEXT NOT NULL,
            arrival_date TEXT NOT NULL,
            cost_usd REAL NOT NULL,
            status TEXT NOT NULL DEFAULT 'pending',
            notes TEXT DEFAULT ''
        );
    """

    # "with" automatically closes the connection when the block finishes
    with connect_database() as connection:
        connection.execute(create_imports_table)
        connection.commit()  # Save the changes to the database file
