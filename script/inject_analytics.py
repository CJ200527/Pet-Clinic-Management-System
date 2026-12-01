"""Add demo records so the dashboard and reports look alive during a demo.

Adds clients, pets, vets, appointments (past and upcoming), queue tickets,
consultations and invoices across the last ~10 months. It only INSERTs
rows - your own records are never edited or deleted.

Every inserted id is written to script/_analytics_manifest.json so that
script/remove_analytics.py can delete exactly these rows and reset each
table's AUTO_INCREMENT back to your last real record.

Usage (from the project root):
    python script/inject_analytics.py          # shows the plan, asks for INJECT
    python script/inject_analytics.py --yes    # no prompt (scripted demos)
"""
import json
import os
import random
import sys
from datetime import date, datetime, time, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pymysql  # noqa: E402

from config import DB_HOST, DB_NAME, DB_PASS, DB_USER  # noqa: E402

MANIFEST = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                        "_analytics_manifest.json")
RNG = random.Random(20261202)

CLIENTS = [
    ("Maria Santos", "Purok 1, Tupsan, Mambajao, Camiguin"),
    ("Jose Dela Cruz", "Purok 2, Tupsan, Mambajao, Camiguin"),
    ("Ana Reyes", "Poblacion, Mambajao, Camiguin"),
    ("Mark Villanueva", "Purok 3, Sagay, Camiguin"),
    ("Liza Mendoza", "Purok 4, Tupsan, Mambajao, Camiguin"),
    ("Paolo Garcia", "Balbagon, Mambajao, Camiguin"),
    ("Grace Lim", "Poblacion, Catarman, Camiguin"),
    ("Ramon Torres", "Purok 5, Mahinog, Camiguin"),
    ("Carla Bautista", "Purok 1, Guinsiliban, Camiguin"),
    ("Miguel Navarro", "Poblacion, Sagay, Camiguin"),
    ("Jasmine Aquino", "Purok 6, Tupsan, Mambajao, Camiguin"),
    ("Benjie Ramos", "Poblacion, Mahinog, Camiguin"),
]

PETS = [
    ("Bantay", "Dog", "Aspin", 4, "Male", 12.4, 52.0),
    ("Muning", "Cat", "Puspin", 3, "Female", 4.1, 26.0),
    ("Brownie", "Dog", "Shih Tzu", 2, "Male", 6.8, 30.0),
    ("Shadow", "Cat", "Persian", 5, "Male", 5.2, 28.0),
    ("Coco", "Dog", "Labrador", 6, "Female", 26.5, 58.0),
    ("Luna", "Cat", "Puspin", 1, "Female", 3.2, 22.0),
    ("Max", "Dog", "Aspin", 3, "Male", 14.0, 55.0),
    ("Bella", "Cat", "Persian", 4, "Female", 4.8, 27.0),
    ("Choco", "Hamster", "Syrian", 1, "Male", 0.14, 8.0),
    ("Peanut", "Hamster", "Syrian", 1, "Female", 0.12, 7.5),
    ("Snow", "Rabbit", "Lionhead", 2, "Female", 1.8, 25.0),
    ("Tiger", "Cat", "Puspin", 7, "Male", 5.6, 29.0),
    ("Oreo", "Dog", "Shih Tzu", 2, "Female", 6.2, 29.0),
    ("Mochi", "Rabbit", "Lionhead", 1, "Male", 1.5, 23.0),
    ("Biscuit", "Dog", "Aspin", 8, "Female", 15.3, 54.0),
    ("Nala", "Cat", "Persian", 3, "Female", 4.5, 26.0),
]

VETS = [
    ("Ana Villareal", "General Practice", "License-VET-10421",
     "Ten years of general practice with a soft spot for senior dogs."),
    ("Rico Salazar", "Surgery", "License-VET-11873",
     "Small-animal surgery and post-operative care."),
    ("Bea Fontanilla", "Dermatology", "License-VET-12560",
     "Skin, coat and allergy cases for dogs and cats."),
    ("Noel Cadiz", "Dentistry", "License-VET-13044",
     "Dental cleaning, extractions and home-care coaching."),
]

DIAGNOSES = [
    "Mild dehydration and low appetite",
    "Seasonal skin allergy with itching",
    "Ear infection, left ear",
    "Routine wellness check, healthy",
    "Dental tartar buildup",
    "Gastroenteritis from table scraps",
    "Minor wound on the hind leg",
    "Fever with lethargy",
    "Suspected urinary tract infection",
    "Vaccination due, no symptoms",
]

TREATMENTS = [
    "Fluids and appetite stimulant",
    "Antihistamine and medicated shampoo",
    "Ear cleaning drops, twice daily",
    "Continued home care, no medication",
    "Dental scaling under light sedation",
    "Bland diet for five days",
    "Wound cleaned and bandaged",
    "Antipyretic and rest",
    "Antibiotic course for seven days",
    "Core vaccine administered",
]

NOTES = [
    "Owner advised to return if symptoms persist after three days.",
    "Weight tracked against last visit; stable.",
    "No food or water restrictions needed.",
    "Next visit scheduled in six months.",
    "Owner reminded about monthly preventives.",
]

TIMES = [time(8, 30), time(9, 15), time(10, 0), time(10, 45),
         time(13, 30), time(14, 15), time(15, 0), time(15, 45)]


def insert(cur, table, data):
    """Insert one row and return its new id. Table/columns are fixed here."""
    cols = ", ".join(f"`{name}`" for name in data)
    marks = ", ".join(["%s"] * len(data))
    cur.execute(f"INSERT INTO `{table}` ({cols}) VALUES ({marks})",
                list(data.values()))
    return cur.lastrowid


def free_phone(cur, table, base):
    """Return a PH mobile number that is not used in this table yet."""
    candidate = base
    while True:
        cur.execute(f"SELECT 1 FROM `{table}` WHERE phone=%s LIMIT 1",
                    (candidate,))
        if not cur.fetchone():
            return candidate
        candidate = f"09{int(candidate[2:]) + 1:09d}"


def main():
    assume_yes = "--yes" in sys.argv[1:]
    if os.path.exists(MANIFEST):
        print("A previous analytics run is still recorded in")
        print(f"  {MANIFEST}")
        print("Run script/remove_analytics.py first so numbering stays clean.")
        raise SystemExit(1)
    try:
        conn = pymysql.connect(host=DB_HOST, user=DB_USER, password=DB_PASS,
                               database=DB_NAME, charset="utf8mb4",
                               cursorclass=pymysql.cursors.DictCursor,
                               autocommit=False)
    except pymysql.MySQLError as e:
        print(f"Could not connect to `{DB_NAME}`: {e}\nIs XAMPP MySQL running?")
        raise SystemExit(1)

    today = date.today()
    ids = {table: [] for table in
           ("clients", "pets", "vets", "appointments", "clinic_queue",
            "consultations", "invoices")}
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT id, name, fee FROM services"
                        " WHERE is_active=1 ORDER BY sort_order, name")
            services = cur.fetchall()
            if not services:
                print("No active services found - run database/setup_db.py first.")
                raise SystemExit(1)

            print(f"Database: {DB_NAME}")
            print("Will add demo records:")
            print(f"  clients        {len(CLIENTS)}")
            print(f"  pets           {len(PETS)}")
            print(f"  vets           {len(VETS)}")
            print("  appointments   ~85 (last 10 months, today, next month)")
            print("  queue tickets  for every completed visit and today's queue")
            print("  consultations  one per completed visit")
            print("  invoices       paid / unpaid / cancelled mix")
            if not assume_yes:
                answer = input("\nType INJECT to add these demo records: ").strip()
                if answer != "INJECT":
                    print("Cancelled - nothing was added.")
                    return

            # --- Vets -------------------------------------------------------
            for i, (name, specialty, license_no, bio) in enumerate(VETS):
                phone = free_phone(cur, "vets", f"09{555200001 + i:09d}")
                ids["vets"].append(insert(cur, "vets", {
                    "full_name": name,
                    "specialty": specialty,
                    "phone": phone,
                    "email": name.lower().replace(" ", ".") + "@clinic.local",
                    "license_no": license_no,
                    "bio": bio,
                    "is_active": 1,
                    "created_at": datetime.combine(
                        today - timedelta(days=330 - i * 20),
                        time(9, 0)),
                }))

            # --- Clients ----------------------------------------------------
            for i, (name, address) in enumerate(CLIENTS):
                phone = free_phone(cur, "clients", f"09{555100001 + i:09d}")
                ids["clients"].append(insert(cur, "clients", {
                    "full_name": name,
                    "phone": phone,
                    "address": address,
                    "created_at": datetime.combine(
                        today - timedelta(days=320 - i * 21),
                        time(10, 0)),
                }))

            # --- Pets -------------------------------------------------------
            for i, (name, species, breed, age, gender, weight, height) in \
                    enumerate(PETS):
                ids["pets"].append(insert(cur, "pets", {
                    "client_id": ids["clients"][i % len(ids["clients"])],
                    "name": name,
                    "species": species,
                    "breed": breed,
                    "age": age,
                    "gender": gender,
                    "weight": weight,
                    "height": height,
                    "created_at": datetime.combine(
                        today - timedelta(days=315 - i * 18),
                        time(10, 30)),
                }))

            queue_next = {}

            def next_queue_number(day):
                if day not in queue_next:
                    cur.execute("SELECT COALESCE(MAX(queue_number), 0) AS m"
                                " FROM clinic_queue WHERE queue_date=%s", (day,))
                    queue_next[day] = cur.fetchone()["m"]
                queue_next[day] += 1
                return queue_next[day]

            def book_visit(when, status, slot, q_status=None):
                idx = len(ids["appointments"])
                pet_idx = idx % len(ids["pets"])
                pet_id = ids["pets"][pet_idx]
                client_id = ids["clients"][pet_idx % len(ids["clients"])]
                vet_id = (ids["vets"][idx % len(ids["vets"])]
                          if status != "pending" else None)
                service = services[idx % len(services)]
                appt_id = insert(cur, "appointments", {
                    "pet_id": pet_id,
                    "client_id": client_id,
                    "vet_id": vet_id,
                    "appointment_date": when,
                    "appointment_time": slot,
                    "reason": service["name"],
                    "source": "guest",
                    "status": status,
                    "auto_queue": 1,
                    "created_at": datetime.combine(
                        when - timedelta(days=2), time(9, 30)),
                })
                ids["appointments"].append(appt_id)
                if status == "completed" or (status == "approved"
                                             and when == today):
                    ids["clinic_queue"].append(insert(cur, "clinic_queue", {
                        "appointment_id": appt_id,
                        "pet_id": pet_id,
                        "client_id": client_id,
                        "vet_id": vet_id,
                        "queue_number": next_queue_number(when),
                        "queue_date": when,
                        "status": q_status or ("done" if status == "completed"
                                               else "waiting"),
                        "created_at": datetime.combine(when, time(7, 45)),
                    }))
                if status == "completed":
                    consult_at = datetime.combine(when, slot)
                    diagnosis = (DIAGNOSES[len(ids["consultations"]) %
                                           len(DIAGNOSES)])
                    treatment = (TREATMENTS[len(ids["consultations"]) %
                                           len(TREATMENTS)])
                    notes = NOTES[len(ids["consultations"]) % len(NOTES)]
                    consult_id = insert(cur, "consultations", {
                        "appointment_id": appt_id,
                        "pet_id": pet_id,
                        "vet_id": vet_id,
                        "service_id": service["id"],
                        "diagnosis": diagnosis,
                        "treatment": treatment,
                        "notes": notes,
                        "consultation_date": consult_at,
                    })
                    ids["consultations"].append(consult_id)
                    roll = RNG.random()
                    inv_status = ("paid" if roll < 0.85 else
                                  "cancelled" if roll > 0.95 else "unpaid")
                    ids["invoices"].append(insert(cur, "invoices", {
                        "client_id": client_id,
                        "appointment_id": appt_id,
                        "consultation_id": consult_id,
                        "amount": service["fee"],
                        "status": inv_status,
                        "issued_date": consult_at + timedelta(hours=1),
                    }))
                return appt_id

            # --- Past visits: ~10 months of history -------------------------
            day = today - timedelta(days=300)
            while day < today:
                status = "completed" if RNG.random() < 0.82 else "cancelled"
                book_visit(day, status, RNG.choice(TIMES))
                day += timedelta(days=RNG.randint(2, 6))

            # --- Today: live queue plus one finished visit ------------------
            book_visit(today, "approved", time(8, 30), q_status="serving")
            book_visit(today, "approved", time(9, 15))
            book_visit(today, "approved", time(10, 0))
            book_visit(today, "completed", time(10, 45))

            # --- Upcoming visits -------------------------------------------
            for offset, status, slot in (
                    (3, "approved", time(9, 0)),
                    (5, "pending", time(10, 30)),
                    (8, "approved", time(13, 30)),
                    (12, "pending", time(14, 15)),
                    (18, "approved", time(15, 0)),
                    (26, "pending", time(9, 45))):
                book_visit(today + timedelta(days=offset), status, slot)

            conn.commit()
    except SystemExit:
        conn.rollback()
        raise
    except (pymysql.MySQLError, KeyError) as e:
        conn.rollback()
        print(f"Analytics inject failed - nothing was saved: {e}")
        raise SystemExit(1)
    finally:
        conn.close()

    with open(MANIFEST, "w", encoding="utf-8") as fh:
        json.dump({"created_at": datetime.now().isoformat(timespec="seconds"),
                   "ids": ids}, fh, indent=2)

    print("\nDone. Added:")
    for table, table_ids in ids.items():
        print(f"  {table:<16} {len(table_ids):>4} row(s)")
    print(f"\nManifest: {MANIFEST}")
    print("Run script/remove_analytics.py to delete exactly these rows and")
    print("reset AUTO_INCREMENT to the last record you created yourself.")


if __name__ == "__main__":
    main()
