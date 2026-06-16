"""
Import tracking logic for DBL Ceramics.

This module sits between the user interface and the database.
Each function here performs one job: add a record, search records,
update a status, and so on. The UI calls these functions — it does
not talk to the database directly.
"""

from datetime import date
from typing import List, Union

from database import connect_database
from models import RawMaterialImport, IMPORT_STATUSES


def _row_to_import(row) -> RawMaterialImport:
    """
    Convert a single database row into a RawMaterialImport object.

    This is a helper used internally — other modules do not need to call it.
    """
    return RawMaterialImport(
        material_name=row["material_name"],
        supplier_country=row["supplier_country"],
        supplier_name=row["supplier_name"],
        quantity=row["quantity"],
        unit=row["unit"],
        arrival_date=date.fromisoformat(row["arrival_date"]),
        cost_usd=row["cost_usd"],
        status=row["status"],
        notes=row["notes"] or "",
        id=row["id"],
    )


def _fetch_imports(query: str, params: tuple = ()) -> List[RawMaterialImport]:
    """Run a SELECT query and return the results as RawMaterialImport objects."""
    with connect_database() as connection:
        rows = connection.execute(query, params).fetchall()
    return [_row_to_import(row) for row in rows]


def add_import(
    material_name: str,
    supplier_country: str,
    supplier_name: str,
    quantity: float,
    unit: str,
    arrival_date: Union[date, str],
    cost_usd: float,
    status: str,
    notes: str,
) -> int:
    """
    Add a new import record to the database.

    Creates a RawMaterialImport object first to validate the data,
    then saves it to the imports table.

    Args:
        material_name: Name of the raw material (e.g. "Ball Clay").
        supplier_country: Country where the supplier is based.
        supplier_name: Name of the supplier company.
        quantity: Amount being imported.
        unit: Unit of measurement (e.g. "tons", "kg").
        arrival_date: Arrival date as a date object or "YYYY-MM-DD" string.
        cost_usd: Total cost in US dollars.
        status: Shipment status (e.g. "pending", "received").
        notes: Optional extra details.

    Returns:
        The auto-generated id of the newly saved import record.
    """
    # Convert a string date to a date object if needed
    if isinstance(arrival_date, str):
        arrival_date = date.fromisoformat(arrival_date)

    # Validation happens inside RawMaterialImport.__init__
    record = RawMaterialImport(
        material_name=material_name,
        supplier_country=supplier_country,
        supplier_name=supplier_name,
        quantity=quantity,
        unit=unit,
        arrival_date=arrival_date,
        cost_usd=cost_usd,
        status=status,
        notes=notes,
    )

    insert_sql = """
        INSERT INTO imports (
            material_name, supplier_country, supplier_name, quantity, unit,
            arrival_date, cost_usd, status, notes
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
    """

    with connect_database() as connection:
        cursor = connection.execute(
            insert_sql,
            (
                record.material_name.strip(),
                record.supplier_country.strip(),
                record.supplier_name.strip(),
                record.quantity,
                record.unit.strip(),
                record.arrival_date.isoformat(),
                record.cost_usd,
                record.status,
                record.notes.strip(),
            ),
        )
        connection.commit()
        return cursor.lastrowid


def get_all_imports() -> List[RawMaterialImport]:
    """
    Return every import record in the database.

    Records are sorted by arrival date (newest first), then by id.

    Returns:
        A list of RawMaterialImport objects — empty list if no records exist.
    """
    return _fetch_imports(
        "SELECT * FROM imports ORDER BY arrival_date DESC, id DESC"
    )


def get_imports_by_status(status: str) -> List[RawMaterialImport]:
    """
    Return all imports that match a given status.

    Args:
        status: One of "pending", "in_transit", "received", or "cancelled".

    Returns:
        A list of matching RawMaterialImport objects.
    """
    if status not in IMPORT_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(IMPORT_STATUSES)}")

    return _fetch_imports(
        """
        SELECT * FROM imports
        WHERE status = ?
        ORDER BY arrival_date DESC, id DESC
        """,
        (status,),
    )


def get_imports_by_country(country: str) -> List[RawMaterialImport]:
    """
    Return all imports from a specific supplier country.

    Matching is case-insensitive and allows partial names
    (e.g. "china" will match "China").

    Args:
        country: Country name to filter by.

    Returns:
        A list of RawMaterialImport objects from that country.
    """
    pattern = f"%{country.strip()}%"
    return _fetch_imports(
        """
        SELECT * FROM imports
        WHERE supplier_country LIKE ?
        ORDER BY arrival_date DESC, id DESC
        """,
        (pattern,),
    )


def calculate_total_cost() -> float:
    """
    Calculate the total cost of all imports in USD.

    Returns:
        The sum of cost_usd across every record (0.0 if the table is empty).
    """
    with connect_database() as connection:
        row = connection.execute(
            "SELECT COALESCE(SUM(cost_usd), 0) AS total FROM imports"
        ).fetchone()
    return float(row["total"])


def get_pending_imports() -> List[RawMaterialImport]:
    """
    Return all imports that are still waiting to be processed.

    This is a shortcut for get_imports_by_status("pending").

    Returns:
        A list of RawMaterialImport objects with status = "pending".
    """
    return get_imports_by_status("pending")


def update_import_status(import_id: int, new_status: str) -> bool:
    """
    Change the status of an existing import record.

    Args:
        import_id: The id of the record to update.
        new_status: The new status value.

    Returns:
        True if a record was updated, False if no record has that id.
    """
    if new_status not in IMPORT_STATUSES:
        raise ValueError(f"Status must be one of: {', '.join(IMPORT_STATUSES)}")

    with connect_database() as connection:
        cursor = connection.execute(
            "UPDATE imports SET status = ? WHERE id = ?",
            (new_status, import_id),
        )
        connection.commit()
        return cursor.rowcount > 0


def delete_import(import_id: int) -> bool:
    """
    Permanently remove an import record from the database.

    Args:
        import_id: The id of the record to delete.

    Returns:
        True if a record was deleted, False if no record has that id.
    """
    with connect_database() as connection:
        cursor = connection.execute(
            "DELETE FROM imports WHERE id = ?", (import_id,)
        )
        connection.commit()
        return cursor.rowcount > 0


def search_imports(search_term: str) -> List[RawMaterialImport]:
    """
    Search for imports by material name or supplier name.

    Matching is case-insensitive and allows partial text
    (e.g. "clay" will match "Ball Clay").

    Args:
        search_term: Text to look for in material_name or supplier_name.

    Returns:
        A list of matching RawMaterialImport objects.
    """
    pattern = f"%{search_term.strip()}%"
    return _fetch_imports(
        """
        SELECT * FROM imports
        WHERE material_name LIKE ? OR supplier_name LIKE ?
        ORDER BY arrival_date DESC, id DESC
        """,
        (pattern, pattern),
    )
