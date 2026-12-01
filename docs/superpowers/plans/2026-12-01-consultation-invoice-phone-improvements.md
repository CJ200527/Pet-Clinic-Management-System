# Consultation / Invoice / Phone Improvements — Implementation Plan

> **For agentic workers:** execute task-by-task in order. Steps use checkbox tracking.

**Goal:** Fix the nine issues found while testing the live flow: required consultation fields, consultation + client popup modals, retire the prescriptions panel, allow re-billing after a cancelled invoice, pet height, species restriction (Cat/Dog/Hamster/Rabbit), full-field vet creation, and PH phone validation + uniqueness everywhere.

**Architecture:** All changes stay in the existing single-file Flask app (`app.py`), Jinja2 templates, and the idempotent `upgrades` schema list. No new libraries. Reuse the existing CPSC modal shell (`vet-overlay` / `openVetModal` / `closeVetModal`) for both new popups.

**Tech Stack:** Flask + PyMySQL + bcrypt + Jinja2 + Bootstrap 5 CDN + MySQL (XAMPP), port 5001.

**Spec:** this document (user request 2026-12-01, conversation).

## Global Constraints

- Parameterized SQL only; never format user input into SQL.
- Every POST form carries `<input type="hidden" name="_csrf" value="{{ csrf_token() }}">`.
- Money law: invoice amount always `services.fee` server-side.
- Modal law: `vet-overlay` shells, no X buttons, no native `confirm()`, Cancel + Save footer.
- Date display via `pretty_date` / `pretty_when`.
- Do NOT wipe or rewrite the user's live test records (client Cetrin Jr. Valdehueza, vet Dr. Hilarie Grace Abao, pet Doggy, consultation #1, cancelled invoice #1).
- Demo is imminent: no opportunistic refactors. Bump `?v=` on any static file touched.
- Keep the `prescriptions_treatments` and `inventory` tables in MySQL (retire UI only), same precedent as inventory.
- Update `CHANGELOG.md` and `SESSION.md` at the end. Never commit unless asked.

---

### Task 1: Consultation diagnosis + treatment + notes all required

**Files:**
- Modify: `app.py` (`admin_consultation_new`, ~1472-1479)
- Modify: `templates/admin/consultations.html` (log modal textareas)

- [ ] Server: change validation to
```python
if appt_id <= 0 or not diagnosis or not treatment or not notes:
    error = "Appointment, diagnosis, treatment and notes are required."
```
(local `treatment`/`notes` currently `or None` — keep the `or None` storage but validate the raw strings first, e.g. validate before assigning `or None`.)
- [ ] Template: add `required` to the treatment and notes textareas in the Log Consultation modal.
- [ ] Test: POST with blank treatment → flash error, nothing saved; fill all three → saves.

---

### Task 2: Consultation "see details" becomes a popup modal

**Files:**
- Modify: `app.py` (`admin_consultations` list SELECT + new `view` param)
- Modify: `templates/admin/consultations.html` (eye button → modal per row; auto-open on `?view=`)
- Modify: `app.py` (`admin_consultation_detail` → remove; redirect legacy URL)
- Delete: `templates/admin/consultation_detail.html`

- [ ] Extend the list SELECT (app.py:1417) to add `c.treatment, c.notes, c.appointment_id, s.fee AS service_fee, o.full_name AS owner_name` (join `clients o ON o.id=p.client_id` if not already reachable; pets → client_id exists).
- [ ] Replace the eye link in `consultations.html` with:
```html
<button type="button" class="icon-act icon-view" title="View record"
        onclick="openVetModal('viewConsult{{ c.id }}')">…</button>
```
- [ ] Add one `viewConsult<id>` modal per row: service + fee + vet header, Diagnosis / Treatment / Notes section cards, Cancel-only footer (read-only record). No X button.
- [ ] After successful save, redirect to `url_for('admin_consultations', view=consult_id)` and add JS that opens `viewConsult<id>` on load (mirror the existing `log_appt` auto-open pattern).
- [ ] Remove `admin_consultation_detail` and `consultation_detail.html`; add a redirect route for `/admin/consultations/<id>` → `admin_consultations?view=<id>` so old links don't 404.
- [ ] Test: save a consult → redirect opens the popup; list eye opens the popup; `/admin/consultations/1` redirects.

---

### Task 3: Retire the Prescriptions / Treatments feature

**Files:**
- Modify: `app.py` (`admin_consultations` rx filter + `withrx` KPI, ~1378-1449; reports `_report_consultations` ~2918-2962)
- Modify: `templates/admin/consultations.html` (funnel "Prescription" select + "With Prescription" KPI card)
- Modify: `templates/admin/report_consultations.html` (rx KPI, rx filter, rx column)

- [ ] Delete the `rx` query-param handling, the two `EXISTS prescriptions_treatments` where-clauses, and the `withrx` COUNT in `admin_consultations`; drop `withrx` from `ckpi` and the template KPI card + funnel select.
- [ ] In `_report_consultations`: drop `rx` filter, the `withrx` COUNT, and the `rx` subquery column; update `rkpi` and template accordingly.
- [ ] The detail-page prescription panel disappears with Task 2 (template deleted); no route remains that inserts into `prescriptions_treatments`.
- [ ] Keep the DB table (legacy rows resolve; precedent: inventory). Note in AGENTS.md.
- [ ] Test: consultations + reports pages render; grep shows no `prescriptions_treatments` in `app.py`/`templates/` outside setup_db.

---

### Task 4: Client "view record" becomes a popup modal

**Files:**
- Modify: `app.py` (`admin_clients` query + bulk visit/bill fetch; `admin_client_detail` GET → redirect)
- Modify: `templates/admin/clients.html` (eye → modal per row)
- Move content from: `templates/admin/client_detail.html` (then delete it)

- [ ] Extend the clients SELECT with `email, address`; after fetching the page rows, bulk-fetch:
```python
ids = [c["id"] for c in rows]
cur.execute(
    "SELECT a.client_id, a.id, a.appointment_date, a.reason,"
    " a.status, p.name AS pet_name, v.full_name AS vet_name"
    " FROM appointments a JOIN pets p ON p.id=a.pet_id"
    " LEFT JOIN vets v ON v.id=a.vet_id WHERE a.client_id IN %s"
    " ORDER BY a.appointment_date DESC", (ids,))
visits = group by client_id
cur.execute(
    "SELECT i.id, i.client_id, i.amount, i.status, i.issued_date"
    " FROM invoices i WHERE i.client_id IN %s"
    " ORDER BY i.issued_date DESC", (ids,))
bills = group by client_id
```
Handle empty `ids` (skip queries). Pass `visits_by` / `bills_by` dicts to the template.
- [ ] In `clients.html`, eye becomes `button` → `openVetModal('viewClient{{ c.id }}')`; per-row modal contains: profile card (name/phone/email/address + the Correct Record form posting to `admin_client_detail` with `_csrf`, `required` name, phone with new pattern), pets list (with existing pencil → `admin_pet_edit`), Visit History table and Bills table (same columns as today's `client_detail.html`).
- [ ] `admin_client_detail`: keep POST (validation + redirect back); GET → `redirect(url_for("admin_clients"))`. Delete `client_detail.html`.
- [ ] Test: eye opens popup with visits+bills; correct-record form saves and phone duplicate shows error; old `/admin/clients/<id>` redirects to the list.

---

### Task 5: Re-bill a visit after cancelling its invoice

**Idea (explain to user):** a cancelled bill stays as an audit trail, but it no longer blocks a replacement invoice. A visit counts as "billed" only if it has an invoice that is `unpaid` or `paid`.

**Files:**
- Modify: `app.py` — three spots:
  1. `admin_consultation_new` double-bill guard (app.py:1517-1521):
```python
cur.execute("SELECT id FROM invoices WHERE appointment_id=%s"
            " AND status <> 'cancelled' LIMIT 1", (appt_id,))
```
  2. `admin_invoices` POST pre-check: same `AND status <> 'cancelled'` on the existing-invoice lookup.
  3. `admin_invoices` unbilled dropdown query: `NOT EXISTS (SELECT 1 FROM invoices i WHERE i.appointment_id=a.id AND i.status <> 'cancelled')`.
- [ ] Template wording (issue modal hint, if any): "visits that have no bill yet" → "no active bill (cancelled bills can be replaced)".
- [ ] Test: cancel invoice #1 (user's data) → Issue Bill now lists appointment #1 → issue succeeds (new unpaid row); a second issue for the same visit is still refused; logging a consultation for a visit whose only bill is cancelled creates the new unpaid invoice.

---

### Task 6: Pet Height

**Files:**
- Modify: `database/setup_db.py` (pets CREATE + `upgrades` list)
- Modify: `app.py` (`admin_pets` SELECT; `admin_pet_edit` accept+validate)
- Modify: `templates/admin/pets.html` (edit modal field; table column)

- [ ] Schema: add `height DECIMAL(5,2) NULL` right after `weight` in the pets CREATE; upgrade entry:
```python
("pets", "height",
 "ALTER TABLE pets ADD COLUMN height DECIMAL(5,2) NULL AFTER weight"),
```
- [ ] `admin_pet_edit`: read `height`; validate numeric `0 < height < 300` (empty → NULL); include in UPDATE.
- [ ] Pets modal: `Height (cm)` number input next to Weight, `step="0.01" min="0"`; list table column "Height" showing `{{ p.height or '—' }}`.
- [ ] Test: edit Doggy with height 45 → saved and listed; blank clears; junk value rejected.

---

### Task 7: Species restricted to Cat, Dog, Hamster, Rabbit

**Files:**
- Modify: `app.py` (`SPECIES_CHOICES`, line ~635)
- Modify: `templates/admin/landing.html` (~218-224 species select)
- Modify: `templates/admin/pets.html` (edit modal species select)

- [ ] `SPECIES_CHOICES = ["Cat", "Dog", "Hamster", "Rabbit"]` — this automatically tightens validation in `book_guest`, `admin_appointments_new`, `admin_pets`, `admin_pet_edit`.
- [ ] Landing select: only the four options.
- [ ] Pets edit modal: loop `species_choices` but if the pet's current species is not in the list, prepend a selected `<option>` with the legacy value so old rows stay editable.
- [ ] Leave the DB ENUM as-is (prevents breaking any legacy row); UI + validation enforce the four. Document the decision in AGENTS.md.
- [ ] Test: landing shows 4; booking with `Bird` (tampered POST) rejected; existing Dog pet saves.

---

### Task 8: Create Vet collects every edit field

**Files:**
- Modify: `templates/admin/vets.html` (Add Vet modal)
- Modify: `app.py` (`admin_vets` — drop the POST add branch)
- Reuse: `admin_settings_vet_save` (already supports create with photo, all fields, `is_active`, `return_to=vets`)

- [ ] Replace the Vets-page Add modal form with the same fields as Settings → Add Vet: photo (multipart, 10 MB hint), full name, specialty, license, phone, email, background (textarea), active select — `method="POST" action="{{ url_for('admin_settings_vet_save') }}"`, `return_to=vets`, `_csrf`.
- [ ] Remove the now-dead POST branch in `admin_vets` (add logic); keep the GET listing + toggle routes.
- [ ] Test: Add Vet with photo → appears in directory with photo; edit pencil still works; vets page POST gone.

---

### Task 9: PH phone format + uniqueness everywhere

**Files:**
- Modify: `app.py` (central helper + 4 validation sites)
- Modify: `database/setup_db.py` (`upgrades` — UNIQUE on `vets.phone`)
- Modify templates: `landing.html:210`, `appointments.html:221`, `settings.html:188,261`, `vets.html:149,211`, clients modal (from Task 4)

- [ ] Helper next to `PH_MOBILE_HINT`:
```python
PH_PHONE_RE = re.compile(r"^09\d{9}$")

def valid_phone(value):
    return bool(PH_PHONE_RE.fullmatch((value or "").strip()))
```
- [ ] Replace the ad-hoc checks in `book_guest`, `admin_appointments_new`, `admin_client_detail`, and add one in `admin_settings_vet_save` (vet create+edit); remove the old `len(phone) < 7` check in `admin_vets` if the branch survives cleanup.
- [ ] Uniqueness: clients already UNIQUE in DB (keep friendly pre-check; also catch `pymysql.err.IntegrityError` 1062 → "This phone number is already registered."). Vets: upgrade entry
```python
("vets", "uq_vets_phone",
 "ALTER TABLE vets ADD UNIQUE KEY uq_vets_phone (phone)"),
```
plus pre-check `SELECT id FROM vets WHERE phone=%s AND id<>%s` (NULL/blank allowed, multiple NULLs OK). Upgrade runner must tolerate the "duplicate key name" error on re-run (or check `INFORMATION_SCHEMA.STATISTICS` first — extend the upgrade pattern for this one entry).
- [ ] Templates: every phone input gets `pattern="09[0-9]{9}" maxlength="11" inputmode="numeric"` and `title="11 digits, starts with 09"` (landing already has maxlength/placeholder — add pattern).
- [ ] Test: `0912345678` rejected; `09123456789` accepted; second client with same phone rejected; two vets with same phone rejected; blank vet phone allowed.

---

### Task 10: Docs + verification

**Files:** `AGENTS.md`, `GUIDE.md`, `templates/admin/guide.html`, `CHANGELOG.md`, `SESSION.md`

- [ ] AGENTS.md: project map (consultation detail is a modal; clients view is a modal; prescriptions/inventory tables retained DB-only; vets created via full-field modal; phone law; species four; pet height), new rule 18 "Phone law".
- [ ] GUIDE.md + `/admin/guide`: consultation fields required + popup; client view popup; no prescriptions step; re-bill after cancel; vet full create; phone format + uniqueness; height; four species.
- [ ] `py_compile app.py database/setup_db.py`; run `python database/setup_db.py` upgrades against live DB (adds height + vets unique; preserves rows).
- [ ] Temp Flask test-client scripts (`_tmp_*.py`, deleted after): required fields, modal HTML present, cancel→re-issue invoice, phone reject/accept/duplicate, pet height, species reject, vet create with photo.
- [ ] Live check without touching the running :5001 server: GET pages once to confirm 200s and modal markup, using a separate process/port only.
- [ ] CHANGELOG + SESSION entries; final click-by-click test steps for the demo.

---

## Verification checklist (demo morning)

1. Consultations → Log Consultation: blank treatment → blocked; all filled → popup opens with the record.
2. Consultations list → eye → popup (no separate page).
3. Consultations/reports: no Prescription filter/KPI.
4. Clients → eye → view-record popup with pets, visits, bills; Correct Record saves.
5. Cancel an unpaid invoice → Issue Bill lists the visit again → new unpaid bill issued; double-issue still blocked.
6. Pets → pencil → Height saved; species dropdown shows only Cat/Dog/Hamster/Rabbit.
7. Landing species dropdown shows only Cat/Dog/Hamster/Rabbit.
8. Vets → Add Vet with photo + license + email + bio → directory shows full profile.
9. Phones: `0912345678` rejected, `09XXXXXXXXX` accepted, duplicates rejected on client edit and vet create/edit.
