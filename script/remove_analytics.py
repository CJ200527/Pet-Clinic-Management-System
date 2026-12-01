"""Delete only the demo records added by inject_analytics.py.

Reads script/_analytics_manifest.json, removes exactly the rows that were
injected (children first), then resets each table's AUTO_INCREMENT to
MAX(id) + 1 of the records that remain - that is, your own records.
Nothing you created yourself is touched.

Usage (from the project root):
    python script/remove_analytics.py          # shows counts, asks for REMOVE
    python script/remove_analytics.py --yes    # no prompt (scripted demos)
"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql  # noqa: E402

from config import DB_HOST, DB_NAME, DB_PASS, DB_USER  # noqa: E402

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "_analytics_manifest.json")
DELETE_ORDER = ["invoices", "consultations", "clinic_queue", "appointments",
                "pets", "clients", "vets"]


def main():
    assume_yes = "--yes" in sys.argv[1:]
    if not os.path.exists(MANIFEST):
        print(f"No analytics manifest at {MANIFEST}")
        print("Nothing to remove - run script/inject_analytics.py first.")
        raise SystemExit(1)
    try:
        with open(MANIFEST, encoding="utf-8") as fh:
            manifest = json.load(fh)
        ids = manifest["ids"]
    except (OSError, ValueError, KeyError) as e:
        print(f"Manifest is unreadable - nothing was removed: {e}")
        raise SystemExit(1)

    try:
        conn = pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASS,
                               database=DB_NAME, charset="utf8mb4",
                               autocommit=True)
    except pymysql.MySQLError as e:
        print(f"Could not connect to `{DB_NAME}`: {e}\nIs XAMPP MySQL running?")
        raise SystemExit(1)
    try:
        with conn.cursor() as cur:
            print(f"Database: {DB_NAME}")
            print(f"Manifest created: {manifest.get('created_at', 'unknown')}")
            print("\nWill delete only these injected rows:")
            present = {}
            for table in DELETE_ORDER:
                table_ids = ids.get(table) or []
                if table_ids:
                    marks = ", ".join(["%s"] * len(table_ids))
                    cur.execute(f"SELECT COUNT(*) FROM `{table}`"
                                f" WHERE id IN ({marks})", table_ids)
                    present[table] = cur.fetchone()[0]
                else:
                    present[table] = 0
                print(f"  {table:<16} {present[table]:>4} row(s)")
            if not any(present.values()):
                print("\nThose rows are already gone. Resetting numbering only.")
            if not assume_yes:
                answer = input("\nType REMOVE to delete only these demo rows: ")
                if answer.strip() != "REMOVE":
                    print("Cancelled - nothing was deleted.")
                    return
            for table in DELETE_ORDER:
                table_ids = ids.get(table) or []
                if not table_ids:
                    continue
                marks = ", ".join(["%s"] * len(table_ids))
                cur.execute(f"DELETE FROM `{table}` WHERE id IN ({marks})",
                            table_ids)
            print("\nNumbering reset to follow your last real record:")
            for table in DELETE_ORDER:
                cur.execute(f"SELECT COALESCE(MAX(id), 0) AS m FROM `{table}`")
                next_id = cur.fetchone()[0] + 1
                cur.execute(f"ALTER TABLE `{table}` AUTO_INCREMENT = %s",
                            (next_id,))
                print(f"  {table:<16} next id {next_id}")
    except pymysql.MySQLError as e:
        print(f"Cleanup failed part-way: {e}")
        print("Fix the cause and run the script again - it only touches")
        print("ids from the manifest, so re-running is safe.")
        raise SystemExit(1)
    finally:
        conn.close()

    try:
        os.remove(MANIFEST)
    except OSError as e:
        print(f"Could not delete manifest: {e}")
        raise SystemExit(1)
    print("\nDone. Only demo rows were removed; user-created records remain.")


if __name__ == "__main__":
    main()
