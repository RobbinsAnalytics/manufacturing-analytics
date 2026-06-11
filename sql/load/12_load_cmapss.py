"""
Load C-MAPSS turbofan engine data into CascadiaMES.cmapss schema.

Source: nested zip at
  C:\\Users\\Ajayr\\OneDrive\\Claude Projects\\Portfolio Project\\data\\cmapss\\
  6.+Turbofan+Engine+Degradation+Simulation+Data+Set.zip
  └─ 6. Turbofan Engine Degradation Simulation Data Set/CMAPSSData.zip
      ├─ train_FD001.txt .. train_FD004.txt   (space-delimited, 26 cols, no header)
      ├─ test_FD001.txt  .. test_FD004.txt
      └─ RUL_FD001.txt   .. RUL_FD004.txt    (one RUL value per line)

Connection: localhost, Windows auth, TrustServerCertificate=yes
"""

import io
import re
import sys
import zipfile

try:
    import pyodbc
except ImportError:
    sys.exit("pyodbc not found. Run:  pip install pyodbc")

OUTER_ZIP = (
    r"C:\Users\Ajayr\OneDrive\Claude Projects\Portfolio Project"
    r"\data\cmapss\6.+Turbofan+Engine+Degradation+Simulation+Data+Set.zip"
)
INNER_MEMBER = "6. Turbofan Engine Degradation Simulation Data Set/CMAPSSData.zip"

DRIVERS = [
    "ODBC Driver 18 for SQL Server",
    "ODBC Driver 17 for SQL Server",
    "ODBC Driver 13 for SQL Server",
    "SQL Server Native Client 11.0",
]

INSERT_CYCLES = """
INSERT INTO cmapss.engine_cycles
    (dataset_id, split,
     unit_id, cycle,
     op_setting_1, op_setting_2, op_setting_3,
     sensor_1,  sensor_2,  sensor_3,  sensor_4,  sensor_5,
     sensor_6,  sensor_7,  sensor_8,  sensor_9,  sensor_10,
     sensor_11, sensor_12, sensor_13, sensor_14, sensor_15,
     sensor_16, sensor_17, sensor_18, sensor_19, sensor_20, sensor_21)
VALUES (?,?, ?,?, ?,?,?, ?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)
"""

INSERT_RUL = """
INSERT INTO cmapss.engine_rul (dataset_id, unit_id, rul_cycles)
VALUES (?,?,?)
"""


def get_conn():
    for drv in DRIVERS:
        try:
            cs = (
                f"DRIVER={{{drv}}};SERVER=localhost;DATABASE=CascadiaMES;"
                "Trusted_Connection=yes;TrustServerCertificate=yes;"
            )
            conn = pyodbc.connect(cs, autocommit=False)
            print(f"Connected using: {drv}")
            return conn
        except pyodbc.Error:
            continue
    sys.exit("No suitable ODBC driver found. Install 'ODBC Driver 18 for SQL Server'.")


def parse_cycles(raw_bytes: bytes) -> list:
    """Parse space-delimited file; each valid row has exactly 26 numeric tokens."""
    rows = []
    for lineno, line in enumerate(raw_bytes.decode("ascii", errors="replace").splitlines(), 1):
        parts = line.strip().split()
        if len(parts) == 26:
            rows.append(tuple(float(v) for v in parts))
        elif parts:
            print(f"  [warn] line {lineno}: {len(parts)} tokens — skipped")
    return rows


def parse_rul(raw_bytes: bytes, dataset_id: str) -> list:
    rows = []
    for unit_id, line in enumerate(raw_bytes.decode("ascii").splitlines(), start=1):
        v = line.strip()
        if v:
            rows.append((dataset_id, unit_id, int(float(v))))
    return rows


def main():
    conn = get_conn()
    cur = conn.cursor()

    print("Clearing existing cmapss data...")
    cur.execute("DELETE FROM cmapss.engine_cycles")
    cur.execute("DELETE FROM cmapss.engine_rul")
    conn.commit()

    outer = zipfile.ZipFile(OUTER_ZIP)
    inner = zipfile.ZipFile(io.BytesIO(outer.read(INNER_MEMBER)))

    total_cycles = 0
    total_rul    = 0

    for name in sorted(inner.namelist()):
        data = inner.read(name)

        m = re.fullmatch(r"train_(FD\d{3})\.txt", name)
        if m:
            rows = parse_cycles(data)
            batch = [(m.group(1), "train") + r for r in rows]
            cur.executemany(INSERT_CYCLES, batch)
            conn.commit()
            total_cycles += len(rows)
            print(f"  {name}: {len(rows):,} rows")
            continue

        m = re.fullmatch(r"test_(FD\d{3})\.txt", name)
        if m:
            rows = parse_cycles(data)
            batch = [(m.group(1), "test") + r for r in rows]
            cur.executemany(INSERT_CYCLES, batch)
            conn.commit()
            total_cycles += len(rows)
            print(f"  {name}: {len(rows):,} rows")
            continue

        m = re.fullmatch(r"RUL_(FD\d{3})\.txt", name)
        if m:
            rows = parse_rul(data, m.group(1))
            cur.executemany(INSERT_RUL, rows)
            conn.commit()
            total_rul += len(rows)
            print(f"  {name}: {len(rows)} units")
            continue

    conn.close()
    print(f"\nC-MAPSS load complete: {total_cycles:,} cycle rows, {total_rul} RUL rows.")


if __name__ == "__main__":
    main()
