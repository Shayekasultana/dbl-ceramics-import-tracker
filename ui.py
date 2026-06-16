"""
Simple terminal interface for the Raw Material Import Tracker.

Provides a menu-driven CLI so users can manage imports without a web browser.
"""

from datetime import date

from models import IMPORT_STATUSES
import tracker


def _prompt(text: str) -> str:
    """Read a line of text from the user."""
    return input(text).strip()


def _prompt_float(text: str) -> float:
    """Keep asking until the user enters a valid number."""
    while True:
        value = _prompt(text)
        try:
            return float(value)
        except ValueError:
            print("  Please enter a valid number (e.g. 10 or 1500.50).")


def _prompt_date(text: str) -> date:
    """Keep asking until the user enters a date in YYYY-MM-DD format."""
    while True:
        value = _prompt(text + " (YYYY-MM-DD): ")
        try:
            return date.fromisoformat(value)
        except ValueError:
            print("  Please use the format YYYY-MM-DD (e.g. 2026-06-15).")


def _print_imports(records) -> None:
    """Display a list of import records in a readable table format."""
    if not records:
        print("\n  No import records found.\n")
        return

    print()
    print(f"  {'ID':<4} {'Material':<16} {'Supplier':<14} {'Country':<10} {'Qty':<8} {'Unit':<6} {'Arrival':<12} {'Status':<12} {'USD':<10}")
    print("  " + "-" * 104)

    for record in records:
        print(
            f"  {record.id:<4} "
            f"{record.material_name[:15]:<16} "
            f"{record.supplier_name[:13]:<14} "
            f"{record.supplier_country[:9]:<10} "
            f"{record.quantity:<8.2f} "
            f"{record.unit[:5]:<6} "
            f"{record.arrival_date.isoformat():<12} "
            f"{record.status:<12} "
            f"{record.cost_usd:<10.2f}"
        )
    print()


def _find_import_by_id(import_id: int):
    """Look up a single import by id from all records."""
    for record in tracker.get_all_imports():
        if record.id == import_id:
            return record
    return None


def _handle_add_import() -> None:
    """Collect details from the user and save a new import record."""
    print("\n--- Add New Import ---")

    try:
        new_id = tracker.add_import(
            material_name=_prompt("Material name: "),
            supplier_country=_prompt("Supplier country: "),
            supplier_name=_prompt("Supplier name: "),
            quantity=_prompt_float("Quantity: "),
            unit=_prompt("Unit (e.g. tons, kg, bags): "),
            arrival_date=_prompt_date("Arrival date"),
            cost_usd=_prompt_float("Total cost (USD): "),
            status=_prompt_status(),
            notes=_prompt("Notes (optional, press Enter to skip): "),
        )
    except ValueError as error:
        print(f"\n  Error: {error}\n")
        return

    print(f"\n  Import saved successfully with ID {new_id}.\n")


def _prompt_status(default: str = "pending") -> str:
    """Let the user pick a valid status from the list."""
    print(f"  Status options: {', '.join(IMPORT_STATUSES)}")
    while True:
        value = _prompt(f"Status [{default}]: ") or default
        if value in IMPORT_STATUSES:
            return value
        print(f"  Invalid status. Choose one of: {', '.join(IMPORT_STATUSES)}")


def _handle_list_imports() -> None:
    """Show all import records."""
    print("\n--- All Imports ---")
    _print_imports(tracker.get_all_imports())


def _handle_search() -> None:
    """Search imports by material name or supplier."""
    keyword = _prompt("\nSearch keyword (material or supplier): ")
    if not keyword:
        print("  Search cancelled.\n")
        return

    print(f"\n--- Results for '{keyword}' ---")
    _print_imports(tracker.search_imports(keyword))


def _handle_update_status() -> None:
    """Change the status of an existing import."""
    print("\n--- Update Import Status ---")
    import_id = _prompt_int("Enter import ID: ")
    record = _find_import_by_id(import_id)

    if record is None:
        print(f"\n  No import found with ID {import_id}.\n")
        return

    print(f"\n  Current: {record.material_name} — status is '{record.status}'")
    new_status = _prompt_status(default=record.status)

    if tracker.update_import_status(import_id, new_status):
        print(f"\n  Status updated to '{new_status}'.\n")
    else:
        print("\n  Update failed.\n")


def _handle_delete() -> None:
    """Delete an import record after confirmation."""
    print("\n--- Delete Import ---")
    import_id = _prompt_int("Enter import ID to delete: ")
    record = _find_import_by_id(import_id)

    if record is None:
        print(f"\n  No import found with ID {import_id}.\n")
        return

    confirm = _prompt(
        f"Delete '{record.material_name}' from {record.supplier_name}? (yes/no): "
    ).lower()

    if confirm == "yes":
        if tracker.delete_import(import_id):
            print("\n  Record deleted.\n")
        else:
            print("\n  Delete failed.\n")
    else:
        print("\n  Delete cancelled.\n")


def _handle_summary() -> None:
    """Show summary statistics."""
    records = tracker.get_all_imports()
    total_cost = tracker.calculate_total_cost()
    pending = tracker.get_pending_imports()

    print("\n--- Import Summary ---")
    print(f"  Total records : {len(records)}")
    print(f"  Total cost (USD): {total_cost:.2f}")
    print(f"  Pending imports: {len(pending)}")

    if records:
        print("\n  By status:")
        for status in IMPORT_STATUSES:
            count = len(tracker.get_imports_by_status(status))
            if count:
                print(f"    {status:<12}: {count}")
    print()


def _handle_export() -> None:
    """Export all records to a CSV file."""
    import csv
    from pathlib import Path

    filename = _prompt("\nCSV filename [imports_export.csv]: ") or "imports_export.csv"
    if not filename.endswith(".csv"):
        filename += ".csv"

    output_dir = Path(__file__).parent / "output"
    output_dir.mkdir(parents=True, exist_ok=True)
    file_path = output_dir / filename
    records = tracker.get_all_imports()

    fieldnames = [
        "id", "material_name", "supplier_country", "supplier_name",
        "quantity", "unit", "arrival_date", "cost_usd", "status", "notes",
    ]

    with file_path.open("w", newline="", encoding="utf-8") as csv_file:
        writer = csv.DictWriter(csv_file, fieldnames=fieldnames)
        writer.writeheader()
        for record in records:
            writer.writerow({
                "id": record.id,
                "material_name": record.material_name,
                "supplier_country": record.supplier_country,
                "supplier_name": record.supplier_name,
                "quantity": record.quantity,
                "unit": record.unit,
                "arrival_date": record.arrival_date.isoformat(),
                "cost_usd": record.cost_usd,
                "status": record.status,
                "notes": record.notes,
            })

    print(f"\n  Exported to: {file_path}\n")


def _prompt_int(text: str) -> int:
    """Keep asking until the user enters a whole number."""
    while True:
        value = _prompt(text)
        try:
            return int(value)
        except ValueError:
            print("  Please enter a whole number (e.g. 1, 2, 3).")


def _print_menu() -> None:
    """Display the main menu options."""
    print("=" * 50)
    print("  DBL Ceramics — Raw Material Import Tracker")
    print("=" * 50)
    print("  1. Add new import")
    print("  2. List all imports")
    print("  3. Search imports")
    print("  4. Update import status")
    print("  5. Delete import")
    print("  6. View summary")
    print("  7. Export to CSV")
    print("  0. Exit")
    print("-" * 50)


def run() -> None:
    """Main UI loop — show menu and handle user choices."""
    actions = {
        "1": _handle_add_import,
        "2": _handle_list_imports,
        "3": _handle_search,
        "4": _handle_update_status,
        "5": _handle_delete,
        "6": _handle_summary,
        "7": _handle_export,
    }

    while True:
        _print_menu()
        choice = _prompt("Choose an option: ")

        if choice == "0":
            print("\n  Goodbye!\n")
            break

        action = actions.get(choice)
        if action:
            action()
        else:
            print("\n  Invalid option. Please try again.\n")
