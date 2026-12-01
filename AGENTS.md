# AGENTS.md — AI Agent Rules (Pet Clinic, Flask)

Read `SESSION.md` at the start of every new session, then update it at the end.

## Stack (locked)
- Python **Flask** + **PyMySQL** + **bcrypt** + Jinja2 + Bootstrap 5 CDN + MySQL (XAMPP).
- Do NOT reintroduce PHP. Do NOT add Django/FastAPI/ORMs unless the user asks.

## Project Map
- `app.py` — all routes (single file — blueprint split proposed, pending):
  auth (`POST /login`; `GET /login` bounces to curtain; NO public register),
  public `/` landing + `POST /book-guest` (guest booking, auto client/pet),
  records (`/clients` (the per-row eye opens a view-record popup: correct
  name/phone/address + pets + visits + bills), `/clients/<id>` (POST-only
  contact+address save), `/pets`, `/pets/<id>/edit` (staff-editable from a
  per-row popup on the list; species fixed to Dog/Cat/Hamster/Rabbit; height) ),
  vets (`/vets` (read: admin+staff; add/toggle: admin; Add Vet and the profile
  pencil both use the full-field popup that posts to `/settings/vets`, no
  status field on edit)),
  admin (`/dashboard`, `/appointments`, `/consultations` (the per-row eye opens
  a read-only popup; no prescriptions), `/consultations/new`
  (appointment locks the service and assigned vet; bills the fixed fee;
  diagnosis, treatment and notes all required; redirects back to the popup),
  `/users` (admin-only), `/users/<id>/delete` (admin + own password),
  `/appointments/new` (Staff books walk-in/phone clients, auto client/pet,
  optional queue ticket), `/appointments/<id>/status` (approve: admin+staff,
  assigns the attending vet, no password; reject: admin + own password;
  approving a same-day booking auto-queues it once its time arrives),
  `/queue` (read: admin+staff; add: admin+staff; sweeps due approved bookings
  on every load; **Emergency tickets sort first**), `/queue/<id>/status`
  (admin+staff; **done redirects to the prefilled consultation modal**),
  `/queue/<id>/delete` (admin-only + own password; hard delete, disables
  auto-queue for that appointment),
  `/services` (read: admin+staff; fee/duration/inclusions/availability edit:
  admin + own password; services are fixed — no create/delete),
  `/invoices` (read: admin+staff; issue: admin — appointment and its recorded
  consultation required, the dropdown lists only the chosen client's consulted
  visits with no live invoice, the consultation number is read-only and
  automatic from the appointment, amount is `services.fee` server-side),
  `/invoices/<id>/status`
  (admin-only + own password),
  `/users/<id>/status` (admin-only + own password), `/vets/<id>/status`
  (admin-only + own password),
  `/settings` + `/settings/profile` (own account incl. the optional photo,
  admin+staff) +
  `/settings/vets` (vet profiles, admin-only), `/guide` (read-only
  plain-language English guide, Admin+Staff, no DB),
  `/reports` (read-only reports hub, Admin+Staff) + `/reports/<kind>`
  registers (appointments/queue/consultations/invoices/clients/pets/vets/
  revenue; KPI row → action bar with print → table → pager) +
  `/reports/lookup` (record lookup that redirects to the owning ledger)).
  Inventory is retired from the UI (routes/templates/nav/KPI removed); the
  `inventory` table stays in MySQL only so legacy prescription rows still
  resolve their medicine name.
  Roles: `admin` (full), `staff` (operate + view, no approve/delete/users).
  Logins live in `users`; `clients` + `vets` are record tables (no login surface).
  Uploaded photos live in `static/uploads/avatars/` and `static/uploads/vets/`
  and are served straight from Flask's static folder.
- `config.py` — `get_connection()` (DictCursor, autocommit). Same XAMPP creds
  (`localhost / petclinic / root / ""`).
- `database/setup_db.py` — source of truth for schema (11 tables, incl. the
  fixed `services` price list) + Admin/Staff/
  Duty-Vet seeds (bcrypt at runtime). Idempotent `upgrades` list adds later
  columns (`users.avatar`, vet photo/email/license/bio, prescription
  `medicine_name`, `consultations.service_id`, `pets.height`) and adds the
  `uq_vets_phone` unique index on existing databases.
  Guarded by `if __name__ == "__main__"`.
  `database/migrate_clients_vets.py` — one-shot live upgrade (owners→clients,
  vet FKs, role ENUM). Don't change schema without updating it + CHANGELOG.
  `script/reset_records.py` — wipes every clinic record (prescriptions →
  invoices → consultations → queue → appointments → pets → clients → vets →
  inventory) in FK-safe order and resets their AUTO_INCREMENT; keeps only
  `users` (logins) and `services` (fixed price list). Requires typing `DELETE`
  unless `--yes` is passed. Safety dumps go to the git-ignored `_backups/`
  folder.
- `templates/landing.html` + `static/css/landing.css` — EAVS Telly pattern, vet palette;
  login lives ONLY in the `#loginCurtain` card (no standalone login page).
  "What we offer" cards are `button.amenity` and open fee/duration/inclusion
  panels in `#svcDock` through `static/js/landing-services.js` (multi-open,
  minimize-to-header, × and Escape close); vet-directory cards stay `div.amenity`.
- `templates/` + `static/` — Jinja2 + Bootstrap 5 CDN (until CPSC admin port drops it).

## Coding Rules
1. Parameterized queries only (`%s` placeholders). Never format user input into SQL.
2. Passwords: `bcrypt.hashpw(pw, gensalt())` on register/seed,
   fail-closed `bcrypt.checkpw()` on login. New accounts need 8+ characters;
   seeded demo accounts stay `123` (demo-only). Never pass hashes through
   PowerShell double-quoted strings (`$` gets expanded — use parameterized
   Python instead).
3. Every dashboard/booking route needs `login_required` / `role_required`.
   Guards bounce to the landing curtain (`/?auth=open`), never a login page.
4. Re-validate ownership server-side (e.g. pet belongs to `session user_id`).
5. Flash messages for errors/success; login failures use the `?auth=failed` popup flow.
6. Standard port is **5001** (`$env:PORT=5001`); port 5000 belongs to the IM 103 project.
7. Header law: every page header is slim — label, live clock, bell, and the
   logged-in user block (surname-first name + role pill + avatar) at the far
   right. **No period filter or refresh in any header**, including the dashboard.
   List-page period/status filters live in the action-bar funnel panel
   (`period_cond()`); on the dashboard each analytics card owns its own funnel
   (`bk`/`qp`/`rev`/`svc`/`rec` query params) so cards filter independently.
   Implementation: shared `_page_header.html` include + `inject_bell` context
   processor. Never hand-roll a header. Person names render through the
   `person_name` Jinja filter ("Juan Dela Cruz" → "Dela Cruz, Juan"); usernames
   and role pills keep their raw casing.
8. Icons are SVG sprite symbols only (`_sprite.html`: `i-*` actions, `k-*` KPIs,
   CPSC path geometry) — never emoji in app UI.
9. Sidebar law: logo block, grouped buttons with trailing label lines, dividers
   below the logo and above Logout; USERS group renders for Admin only.
   Bump `?v=` on static links whenever CSS/JS changes (kills stale-cache ghosts).
10. List-page law (CPSC control pattern, dashboard excluded): header → KPI row
    (period-aware counts, cards link-filter the ledger) → action bar
    search + refresh + funnel grouped on the left, `.bar-spacer`, then the
    add-record button pinned right (only where records originate); funnel panel
    holds Period + page Status categories →
    roomy badge table (`.table-card-fill` min-height), **all cell text and
    action buttons left-aligned** (`th`, `td`, `.action-cell`), with sprite icon
    buttons (`icon-view/edit/approve/reject/del`; Admin-only actions hidden for
    Staff). Row mutations stay server-guarded regardless of hidden buttons.
11. Modal law (CPSC pattern): hand-rolled `vet-overlay` shells only (droplet
    entrance, `fx21` floating fields, section cards, Cancel + Save footer,
    locked backdrop, body-level overlay). Form-wrapped modals must keep the
    `.vet-modal-box > form` column-flex rule in `vet-modals.css` — without it
    the body never scrolls and `overflow:hidden` clips the footer. Never use
    native `confirm()` — route through the shared decision shell. Never add
    X buttons. Save buttons disable while submitting (`Saving…`) and re-enable
    on `pageshow`.
12. CSRF law: every `method="POST"` form starts with
    `<input type="hidden" name="_csrf" value="{{ csrf_token() }}">`. New POST
    routes are covered automatically by the `before_request` guard; never
    exempt one without a documented reason.
13. Config law: DB credentials, `SECRET_KEY`, cookie `Secure`, `PORT`, and
    debug come from environment variables (`PETCLINIC_*`, `PORT`,
    `FLASK_DEBUG`). Keep dev fallbacks in `config.py` only; never hardcode
    secrets in routes. Multi-write flows (booking, consultation, queue) must
    use the `tx()` helper.
14. Upload law: photos go through `_store_image()` only — real format from
    magic bytes (PNG/JPEG/WEBP), 10 MB cap, generated filename
    (`<prefix>_<hex>.<ext>`), basename-only deletes. Never trust the client
    filename or extension. Every upload form is `multipart/form-data` and
    still carries `_csrf`.
15. Date display law: never print raw DB dates. Use the `pretty_date`
    ("August 30, 2026") or `pretty_when` ("August 30, 2026 | 12:00") Jinja
    filters; for split columns call
    `a.appointment_date|pretty_when(a.appointment_time)`. Times are 24-hour
    `HH:MM`.
16. Password-gate law (CPSC pattern): every admin-only write that changes
    money, access, or another person's record must start with
    `if not verify_admin_password(): ...` and leave the record untouched on
    failure. Current gate: reject appointment, invoice paid/cancel,
    user approve/reject/delete, vet activate/deactivate, queue ticket delete,
    service fee/inclusion edit. Booking approval is deliberately
    password-free for Admin + Staff because it requires choosing the
    attending vet (same window); the vet is stored on the appointment.
    The decision modal asks for the password only when the form carries
    `data-confirm-password="required"`; routine staff actions (queue
    serve/done/skip, consultations, client/pet edits, own profile) must stay
    password-free. New gated routes need no extra CSRF work (covered by the
    `before_request` guard).
17. Money law: the `services` table is the single source of truth for fixed
    service prices and inclusions; services are seeded and fixed — never add
    a create/delete service form. A consultation's service is taken from the
    appointment (`appointments.reason` matched to `services.name`) and its
    assigned vet from `appointments.vet_id`; posted `service_id`/`vet_id` are
    ignored (vet is only read when the appointment has none). The invoice
    amount is always `services.fee` server-side; never accept a client-posted
    amount. Editing a fee applies to future consultations only (issued
    invoices keep their amount). Manual **Issue Bill** requires an appointment
    (approved or completed, service in the price list, fee above zero, a
    recorded consultation, no **live** invoice — `status <> 'cancelled'`) and
    derives the amount from that service too. The consultation number is never
    typed: it is read from the appointment's consultation (latest row) and the
    form's read-only field only displays it; a visit with no consultation
    cannot be billed. The modal's Appointment Number dropdown lists only the
    chosen client's consulted visits without a live bill, so a visit whose bill
    was cancelled can be billed again while cancelled rows stay as audit
    history.
    A consultation refuses to create a second live bill for the same
    appointment. Landing/booking/appointment dropdowns read
    the active service list, and marking a queue entry done must hand off to
    `/admin/consultations?log=<appointment_id>` with the consultation modal
    prefilled and locked.
18. Phone law: every phone input is a PH mobile number — `^09\d{9}$`
    (11 digits, starts with 09), validated server-side with `valid_phone()`
    and hinted with `PH_MOBILE_HINT`; never strip characters, reject instead.
    Enforced on guest booking, New Appointment, client edit and vet
    create/update. Phone numbers are unique: clients de-duplicate by phone and
    `vets.phone` carries the `uq_vets_phone` unique index (IntegrityError →
    friendly flash). Vet phone stays optional (NULL is fine); clients require
    it.
19. Species law: `SPECIES_CHOICES = ["Dog", "Cat", "Hamster", "Rabbit"]` is
    the only accepted list (landing, booking, appointment, pet list/edit);
    legacy rows render only as a marked option so staff can correct them.

## Session Protocol
1. Read `SESSION.md` (last-done / current-state / next-steps / blockers).
2. Do the work; run verification (`py_compile`, `pip install`, smoke test).
3. Append to `CHANGELOG.md` (Unreleased/vX.Y entry).
4. Update `SESSION.md` before finishing (no stale state).
5. Never commit/push unless explicitly asked.
