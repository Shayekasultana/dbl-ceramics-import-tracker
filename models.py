"""
Data models for the Raw Material Import Tracker.

A "model" is a Python class that describes what one record looks like —
similar to a row in a spreadsheet. The RawMaterialImport class represents
a single raw material shipment that DBL Ceramics is tracking.
"""

from datetime import date
from typing import Optional


# Valid status values for an import shipment
IMPORT_STATUSES = ("pending", "in_transit", "received", "cancelled")


class RawMaterialImport:
    """
    Represents one raw material import record for DBL Ceramics.

    Each object holds the details of a single shipment: what material
    is being imported, who is supplying it, how much, when it arrives,
    and how much it costs.
    """

    def __init__(
        self,
        material_name: str,
        supplier_country: str,
        supplier_name: str,
        quantity: float,
        unit: str,
        arrival_date: date,
        cost_usd: float,
        status: str = "pending",
        notes: str = "",
        id: Optional[int] = None,
    ) -> None:
        """
        Create a new RawMaterialImport object.

        Args:
            material_name: Name of the raw material (e.g. "Ball Clay").
            supplier_country: Country where the supplier is based.
            supplier_name: Name of the supplier company.
            quantity: Amount being imported (must be greater than 0).
            unit: Unit of measurement (e.g. "tons", "kg", "bags").
            arrival_date: Expected or actual arrival date.
            cost_usd: Total cost in US dollars.
            status: Shipment status (defaults to "pending").
            notes: Optional extra details about the shipment.
            id: Database ID (None for new records not yet saved).
        """
        # Store each value on the object so other parts of the app can use them
        self.id = id
        self.material_name = material_name
        self.supplier_country = supplier_country
        self.supplier_name = supplier_name
        self.quantity = quantity
        self.unit = unit
        self.arrival_date = arrival_date
        self.cost_usd = cost_usd
        self.status = status
        self.notes = notes

        # Check that the data makes sense before saving it to the database
        self._validate()

    def _validate(self) -> None:
        """Check that all required fields have valid values."""
        if not self.material_name.strip():
            raise ValueError("Material name cannot be empty.")
        if not self.supplier_country.strip():
            raise ValueError("Supplier country cannot be empty.")
        if not self.supplier_name.strip():
            raise ValueError("Supplier name cannot be empty.")
        if self.quantity <= 0:
            raise ValueError("Quantity must be greater than 0.")
        if not self.unit.strip():
            raise ValueError("Unit cannot be empty.")
        if self.cost_usd < 0:
            raise ValueError("Cost cannot be negative.")
        if self.status not in IMPORT_STATUSES:
            raise ValueError(
                f"Status must be one of: {', '.join(IMPORT_STATUSES)}"
            )

    def toString(self) -> str:
        """
        Return a clean, human-readable summary of this import record.

        Useful for displaying a single record in the terminal or in log messages.

        Returns:
            A formatted string describing the import.
        """
        id_label = f"#{self.id}" if self.id is not None else "(new)"
        date_str = self.arrival_date.isoformat()
        notes_part = f" | Notes: {self.notes}" if self.notes.strip() else ""

        return (
            f"Import {id_label}: {self.material_name} — "
            f"{self.quantity:.2f} {self.unit} from {self.supplier_name} "
            f"({self.supplier_country}), arriving {date_str}, "
            f"${self.cost_usd:,.2f} USD [{self.status}]{notes_part}"
        )

    def __str__(self) -> str:
        """Allow print(record) to use the same format as toString()."""
        return self.toString()
