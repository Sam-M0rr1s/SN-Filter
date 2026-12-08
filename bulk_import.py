import pandas as pd

from SN_filter import parse_scan
from device_type import get_warranty_info
from database import save_serial


# Any header containing "serial" (or matching one of these exactly) is treated as the serial number column
SERIAL_COLUMN_HINTS = ["serial number", "serial_number", "serial", "s/n", "sn"]


def find_serial_column(df):
    """Looks through a DataFrame's column headers for one that looks like a serial number column."""
    for column in df.columns:
        cleaned = column.strip().lower()
        if cleaned in SERIAL_COLUMN_HINTS or "serial" in cleaned:
            return column
    return None


def extract_serials(csv_path):
    """Reads a CSV and returns a clean list of serial numbers, whatever the column's exact name."""
    df = pd.read_csv(csv_path, dtype=str)  # dtype=str stops pandas guessing numbers and mangling serials

    column = find_serial_column(df)
    if column is None:
        raise ValueError(f"Couldn't find a serial number column. Columns found: {list(df.columns)}")

    raw_values = df[column].dropna()  # drops empty cells

    serials = []
    for raw in raw_values:
        # Handles both a full barcode-style scan and a bare serial sitting in the cell
        serial = parse_scan(raw)
        if serial is None:
            serial = raw.strip().upper()
        serials.append(serial)

    return serials


def bulk_import(csv_path, batch_name):
    """Runs every serial found in a CSV through the same Lenovo lookup a live scan uses, saving recognised devices."""
    serials = extract_serials(csv_path)

    recognised = []
    unrecognised = []

    for serial in serials:
        try:
            result = get_warranty_info(serial)
        except Exception:
            unrecognised.append(serial)
            continue

        info = result.get("data")

        if not info:
            save_serial(batch_name, serial)  # saved with make/model left blank, for review in the GUI later
            unrecognised.append(serial)
            continue

        machine = info["machineInfo"]
        warranty = info["currentWarranty"]

        save_serial(
            batch_name, serial,
            make="Lenovo",
            model=machine["productName"],
            warranty_status=info["warrantyStatus"],
            warranty_end_date=warranty["endDate"],
            days_remaining=warranty["remainingDays"]
        )
        recognised.append(serial)

    return recognised, unrecognised