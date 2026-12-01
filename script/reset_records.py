"""Wipe every clinic record but keep the logins and the fixed price list.

Keeps:  users (logins) and services (fixed price list).
Deletes: prescriptions, invoices, consultations, queue tickets, appointments,
        pets, clients, vets and inventory rows - children first, so foreign
        keys stay happy. Auto-increment counters restart at 1.
        The tables themselves stay; only their rows are removed.

Usage (from the project root):
    python script/reset_records.py          # shows counts, asks for DELETE
    python script/reset_records.py --yes    # no prompt (scripted demos)
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql  # noqa: E402

from config import DB_HOST, DB_NAME, DB_PASS, DB_USER  # noqa: E402

DELETE_ORDER = [
    "prescriptions_treatments",
    "invoices",
    "consultations",
    "clinic_queue",
    "appointments",
    "pets",
    "clients",
    "vets",
    "inventory",
]
KEEP = ["users", "services"]


def table_counts(cur, tables):
    counts = {}
    for table in tables:
        cur.execute(f"SELECT COUNT(*) FROM `{table}`")
        counts[table] = cur.fetchone()[0]
    return counts


def main():
    assume_yes = "--yes" in sys.argv[1:]
    try:
        conn = pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASS,
                               database=DB_NAME, charset="utf8mb4",
                               autocommit=True)
    except pymysql.MySQLError as e:
        print(f"Could not connect to `{DB_NAME}`: {e}\nIs XAMPP MySQL running?")
        raise SystemExit(1)
    try:
        with conn.cursor() as cur:
            before = table_counts(cur, DELETE_ORDER)
            kept = table_counts(cur, KEEP)
            print(f"Database: {DB_NAME}")
            print("\nWill delete:")
            for table in DELETE_ORDER:
                print(f"  {table:<26} {before[table]:>6} row(s)")
            print("\nWill keep:")
            for table in KEEP:
                print(f"  {table:<26} {kept[table]:>6} row(s)")
            if not any(before.values()):
                print("\nNothing to delete - the record tables are already empty.")
                return
            if not assume_yes:
                answer = input("\nType DELETE to wipe these records: ").strip()
                if answer != "DELETE":
                    print("Cancelled - nothing was deleted.")
                    return
            for table in DELETE_ORDER:
                cur.execute(f"DELETE FROM `{table}`")
                cur.execute(f"ALTER TABLE `{table}` AUTO_INCREMENT = 1")
            after = table_counts(cur, DELETE_ORDER)
        print("\nDone. Remaining records:")
        for table in DELETE_ORDER:
            print(f"  {table:<26} {after[table]:>6} row(s)")
        print("Kept: " + ", ".join(f"{t} ({kept[t]})" for t in KEEP))
    finally:
        conn.close()


if __name__ == "__main__":
    main()
