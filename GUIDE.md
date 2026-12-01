# User Guide — Pet Clinic Management System

**For Cetrin Valduhueza (and anyone doing the demo).**
Read it from top to bottom — no coding knowledge needed.
The same guide is inside the app: sidebar → **Help → Guide** (`/admin/guide`).

---

## 1. What is this?

The **Paws & Care Pet Clinic Management System** runs the clinic's day online:

| Role | What they can do | Login? |
|---|---|---|
| **Client** (pet owner) | Just books on the landing page | ❌ no login |
| **Staff** | Runs the day: queue, consultations, edit records; can view everything | ✅ |
| **Admin** | Everything, including approve / add / delete / users | ✅ |
| **Vet** | A directory record only (not an account) | ❌ |

**Demo accounts** (username is case-sensitive, password `123`): `Admin`, `Staff`.

---

## 2. Starting the app

1. Open **XAMPP** → **Start MySQL** (Apache is not needed).
2. In the terminal, inside the project folder:
   ```powershell
   $env:PORT=5001
   python app.py
   ```
3. Open the browser at `http://127.0.0.1:5001/`
4. Press **Login** on the landing page → the **curtain** rolls down →
   type the username + password → **Sign in**.

> Port **5001** is the standard. Port 5000 belongs to another project (IM 103).
> If the demo data gets messy: `python database/demo_seed.py` (≈2 min,
> the Admin/Staff accounts are untouched).
>
> Every time `python app.py` is started, anyone who was logged in is signed out
> on purpose. The landing page is always the first screen.

---

## 3. The life of one patient

```
[Client books on /]  →  [Staff/Admin approves + assigns vet]  →  [Queue number]  →  [Consult + bill]  →  [Pay + receipt]
```

1. **Book** — the guest fills in the booking bar on the landing page (name, phone,
   pet, date, time, service). A new client + pet is created automatically.
   The booking arrives as **pending**.
2. **Approve** — Appointments page → **✔** opens the booking with a vet picker;
   choose the **attending vet** and press **Approve & Assign** (Admin or Staff,
   no password). **✕ reject** stays Admin-only and asks for the password.
   A booking can never be approved without a vet.
3. **Queue** — the patient gets a turn number for the day.
4. **Consult** — the vet fills in diagnosis, treatment and notes (all
   required). The service's fixed fee becomes the bill; the record opens in a
   popup after saving.
5. **Pay** — the fixed fee creates an **unpaid invoice** automatically.
   Mark it **paid** → a receipt with a **PAID** stamp appears → print it.

---

## 4. The modules

### Dashboard (`/admin/dashboard`)
- The **Period** filter (Today / This Week / This Month / All Time) changes every
  number on the page.
- **Refresh** reloads the data; the **bell** counts pending bookings
  and unpaid bills.
- 4 KPI cards (click one to open its list) + 4 charts
  (Revenue, Top Services, Bookings trend, Species).

### Appointments (`/admin/appointments`)
- Every booking is listed here (guest bookings and walk-in rows).
- **New Appointment** (Staff or Admin) books a walk-in or phone client.
  Pick an existing client or type a new owner + phone, then pick or create the
  pet. It saves as **approved** and can be queued in the same step.
- **✔ approve** opens a details window with a required **attending vet** picker
  (Admin + Staff; no password). **✕ reject** is Admin-only and asks for the
  admin password.
- Search + funnel (Period / Status) sit in the action bar.

### Queue (`/admin/queue`)
- **Add to Queue** (Staff or Admin) gives a number; numbering is per day.
- **Now-Serving** strip + the next two patients. **Emergency** tickets sort
  first (and carry a red priority tag) even when they arrived later.
- The serve / complete icon (Admin + Staff). **Complete (check)** jumps straight
  to the consultation form with the appointment, vet and service locked.
- Auto-refresh every 30 seconds (with a pause toggle).

### Consultations (`/admin/consultations`)
- **Log Consultation** → appointment + pet. The **service** is fixed by the
  appointment (name, fee and inclusions shown, not editable) and the
  **attending vet** is locked to the vet assigned at approval. If a booking has
  no vet yet, choose one here.
- The server also derives the service and vet from the appointment, so a
  tampered form cannot change the service or the price.
- Diagnosis, treatment and notes are **all required** — the record cannot be
  saved with any of them empty.
- Saving completes the appointment and creates an **unpaid invoice** for the
  fixed service fee (zero fee = no invoice), then reopens the saved record in a
  popup.
- The **eye** icon on a row opens that consultation in a popup (visit details,
  diagnosis, treatment, notes). Prescriptions are retired — everything lives in
  the one record.

### Services (`/admin/services`)
- Six fixed services, each with a **fixed fee**, duration and **inclusions**.
- Admin edits fee / duration / inclusions / bookability via the pencil; it
  asks for the admin password. Changes apply to future consultations only.
- Services cannot be added or deleted; uncheck **Bookable** to hide one.
- Staff can view the price list but not edit it.

### Clients (`/admin/clients`)
- Search by name or phone; **view** opens the record in a popup: correct the
  name / phone / address, then see the pets, visit history and bills.
- Guest booking de-duplicates by phone: same phone = same client.

### Pets (`/admin/pets`)
- Search / filter by species (Dog, Cat, Hamster, Rabbit only).
- **Pencil** opens an edit popup on the page: name, species, gender, breed,
  age, weight, **height (cm)** → **Save**. Every pet is linked to its owner.

### Vets (`/admin/vets`)
- **Add Vet** (Admin) opens the same full popup as the editor: photo, name,
  specialty, license, phone, email, background and status.
- **Pencil** (Admin) opens that same popup to edit. Status stays on the
  activate / deactivate buttons below.
- Phone is optional, but when filled it must be `09XXXXXXXXX` (11 digits) and
  not already registered to another vet.
- **Deactivate** → the vet cannot be picked in the assignable list
  (history stays).
- **Activate** → the vet is selectable again.
- The same profile editor is available under **Settings → Vet Profiles**.

### Settings (`/admin/settings`)
- **My Profile**: change your name, email or password (username is fixed).
- **Photo**: pick a PNG / JPG / WEBP image (up to 10 MB) → **Save profile**
  (the photo saves together with your name and email). Tick **Remove current
  photo** to clear it.
  It shows on the header bar and next to your name.
- **Vet Profiles** (Admin): pencil icon → photo, specialty, license, email,
  background, active toggle. **Add Vet** creates a new profile.

### Invoices (`/admin/invoices`)
- **Issue Bill** (Admin) or automatically from a consultation.
- Pick the **client** first: the **Appointment Number** dropdown lists only
  that client's visits without a **live** bill (unpaid or paid). A visit whose
  bill was **cancelled** shows up again and can be billed once more — cancelled
  bills stay on record as history, but a visit can never hold two live bills.
- The **amount** is filled from the appointment's fixed service fee and is
  read-only; the server re-derives it, so a tampered form cannot change it.
- **Mark paid** → **receipt** with a PAID stamp → **print** icon.

### Users (`/admin/users`, Admin only)
- **Create User**: username, full name, role (`admin` / `staff`), password (8+).
- A new user is **pending** → approve before they can log in.
- Reject / delete; you cannot delete yourself or the last admin.

---

## 5. Who can do what

| Action | Admin | Staff |
|---|:--:|:--:|
| View every list | ✔ | ✔ |
| Approve a booking (assign the vet) | ✔ | ✔ |
| Reject a booking | ✔ | — |
| Add to queue, serve, complete | ✔ | ✔ |
| Log consultation (diagnosis, treatment, notes) | ✔ | ✔ |
| Edit client / pet records | ✔ | ✔ |
| Book a walk-in (New Appointment) | ✔ | ✔ |
| Edit my own profile + photo | ✔ | ✔ |
| Edit vet profiles + photos | ✔ | — |
| Issue an invoice / mark it paid | ✔ | — |
| Add a vet / activate / deactivate | ✔ | — |
| Manage login accounts | ✔ | — |

> Even when a button is hidden from Staff, the server blocks the forbidden
> action itself (double protection).

---

## 6. Words you will see

| Word | Meaning |
|---|---|
| **Pending** | Still waiting for approval. |
| **Approved** | Accepted, ready for the queue. |
| **Completed** | The service is finished. |
| **Cancelled / Rejected** | Dropped or not pushed through. |
| **Queue number** | The patient's turn number for today. |
| **Consult** | The check-up record (diagnosis, treatment, notes). |
| **Cancelled** (bill) | Kept on record, no longer owed; the visit can be billed again. |
| **Invoice** | A bill that still has to be paid. |
| **Receipt** | Proof of payment (PAID). |
| **Period** | The date range the numbers cover. |
| **KPI** | The big numbers at the top of a page. |

---

## 7. 5-minute demo script (checking day)

1. Landing page → **Book** "Bantay" with a new phone number → confirmation
   reference. *(show the phone format: `09XXXXXXXXX`, 11 digits)*
2. **Login `Admin` / `123`** → Dashboard: period filter + bell + KPIs.
   *(After a reset there are no vets: add one first via **Vets → Add Vet** —
   approval always assigns a vet.)*
3. **Appointments** → ✔ approve the new booking: the window opens, choose the
   attending vet, press **Approve & Assign** (no password).
4. **Queue** → the approved booking joins by itself (or **Add to Queue**) → serve.
5. **Consultations** → **done** opens the log with the service and vet locked;
   fill diagnosis, treatment and notes → Save *(all required; the fixed-fee
   unpaid invoice appears and the saved record opens in a popup)*.
6. Close the popup, then press the **eye** icon on the row to reopen it — the
   read-only popup. (No prescription step any more.)
7. **Invoices** → mark paid → **receipt** (PAID stamp) → print. *(Cancel a
   bill, then Issue Bill again: the visit is offered once more.)*
8. **Vets** → Add Vet modal (full profile, same fields as edit) + pencil edit
   popup (photo, license, contact) + deactivate toggle. **Pets** → pencil edit
   popup (includes height). **Clients** → eye opens the record popup.
9. **Logout** → **Login `Staff` / `123`** → same pages, can approve (assign vet)
   and work the queue/consult, but no reject/add/delete (Admin-only actions).

Between demos, `python script/reset_records.py` clears every client, pet, vet,
visit, ticket, bill and inventory row (types `DELETE` to confirm) and restarts
their numbering at 1. Only the logins and the fixed services stay.

---

## 8. Common mistakes to avoid

- **Phone number:** every phone box wants `09XXXXXXXXX` (11 digits, starts with
  09). Anything else is rejected, and a client or vet phone cannot be
  registered twice.
- **Species:** only Dog, Cat, Hamster and Rabbit are accepted.
- **Password:** a new account needs 8+ characters. `123` is demo-only.
- **No `vet` login:** a vet is a directory row. Do not create a `vet` user.
- **Period filter** affects every list page — if rows seem missing, they may be
  in another period.
- **Do not edit** the `database/setup_db.py` schema without a migration.
- On an error: read the terminal where `python app.py` is running.
- If the page does not load: **is MySQL running?** and **is the port 5001?**

---

## 9. Where the code lives (for anyone curious)

| File | What |
|---|---|
| `app.py` | All routes (Flask) — booking, admin, records |
| `config.py` | DB connection + SECRET_KEY (env-driven) |
| `database/setup_db.py` | Schema (11 tables) + seed accounts |
| `database/demo_seed.py` | Demo data for the checking |
| `script/reset_records.py` | Wipes every record except users + fixed services |
| `templates/` | HTML (Jinja2): `landing.html`, `admin/*` |
| `static/css/`, `static/js/` | Design + interactions (hand-rolled, offline) |
| `templates/admin/guide.html` | This guide, inside the app (`/admin/guide`) |

---

*Last updated: 2026-11-18 — matches `/admin/guide`.*
