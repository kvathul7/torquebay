# TorqueBay

**Workshop management for vehicle modification and service businesses.**
Run the whole workshop from one screen — bookings, job cards, quotations,
invoices, payments, stock, staff and reporting.

TorqueBay is a **standalone Windows desktop application**. It installs from a
single `.exe`, opens from a desktop icon, and runs entirely offline. The end
user never sees a browser, a terminal, or a Java prompt, and never installs
Java, Node.js, PostgreSQL or Docker.

---

## 1. What the end user experiences

```
Download TorqueBay-Setup-x64.exe
  → run it, normal Windows wizard
  → desktop icon + Start Menu entry appear
  → double-click the icon
  → splash screen while the service starts
  → first run: setup wizard creates the owner account
  → every run after that: sign in and work
```

No internet connection is required at any point, including installation.

---

## 2. Built for resale

This is a product, not a one-customer build. A fresh installation contains:

- **No business identity.** Workshop name, address, phone, email, tax number
  and logo are all blank until the buyer fills them in on first run.
- **No user accounts.** There is no default username or password to look up,
  and no shared credential across installations. The first administrator is
  created by the setup wizard on the buyer's own machine.
- **No sample customers or jobs.** Only a starter *service catalogue* (vinyl
  wrapping, LED work, detailing and so on) with placeholder prices, so the app
  is usable on day one. Every entry is editable or deletable.

Regional defaults are Indian — rupees, `DD-MM-YYYY`, financial year starting
April — because that is the primary market, but **all three are settings**, so
a workshop elsewhere changes them without touching code.

### Per-customer branding

Each buyer's own workshop name and address appear on their invoices,
quotations, receipts and job cards, pulled from their settings. They can also
upload their own logo. "TorqueBay" appears only as the application name in the
window title, the sidebar and the About box.

---

## 3. Architecture

| Layer | Technology |
|---|---|
| Desktop shell | Electron 33, electron-builder, NSIS installer |
| Interface | React 18, TypeScript, Vite 6, Material UI 6, Chart.js |
| Service | Java 21, Spring Boot 3.5, Spring Security, Spring Data JPA, Hibernate |
| Database | H2 2.3 embedded, file mode, Flyway migrations |
| Documents | OpenPDF |
| Java runtime | Trimmed with `jlink`, bundled in the installer |

### How the pieces fit

```
┌──────────────────────────── TorqueBay.exe (Electron) ───────────────────────┐
│                                                                             │
│  main process                                                               │
│    ├─ picks a free loopback port                                            │
│    ├─ spawns  runtime\bin\javaw.exe -jar torquebay-backend.jar              │
│    │          --server.port=<free>  --app.data-dir=%APPDATA%\TorqueBay\data │
│    ├─ polls  /api/health  until the service answers UP                      │
│    ├─ opens the window on  http://127.0.0.1:<free>/                         │
│    └─ on quit: graceful shutdown, then force-kill after 8 s                 │
│                                                                             │
│  renderer  →  the React build, served by Spring Boot itself                 │
└─────────────────────────────────────────────────────────────────────────────┘
```

**Why the UI is served by the backend rather than from `file://`:** it puts the
interface and the API on the same origin. The session cookie then simply works,
and there is no CORS surface at all. The React build is bundled inside the JAR.

The service binds to `127.0.0.1` only, so it is never reachable from the
network, and the port is chosen at launch so two copies — or another
application — cannot collide.

---

## 4. Where data lives

Everything the business cannot afford to lose sits **outside** the installation
folder, in the Windows roaming profile:

```
%APPDATA%\TorqueBay\
  data\
    db\        torquebay.mv.db        the H2 database
    uploads\   <year>\<month>\        job photographs and documents
    pdf\                              generated invoices, receipts, reports
    backups\   torquebay-backup-*.zip
  logs\
    torquebay.log
```

Consequences, by design:

- Updating or reinstalling TorqueBay **never touches business data**.
- Uninstalling **always keeps it**. The uninstaller removes only the program.
  Deleting a workshop's records requires deliberately deleting
  `%APPDATA%\TorqueBay` by hand.
- Moving the workshop to a new PC is a folder copy.

---

## 5. Modules

| Area | What it does |
|---|---|
| **Dashboard** | Today's bookings, active/delayed/completed jobs, revenue, collections, pending payments, expenses, estimated profit, low stock, recent activity, 14-day trend |
| **Bookings** | Enquiries, appointment slots with double-booking prevention, follow-up reminders, enquiry-source tracking, one-click conversion to a job card |
| **Customers** | Search, multiple vehicles each, full history, lifetime billed/paid/outstanding, follow-up notes |
| **Vehicles** | Registration (normalised, so `KL 14 AB 1234` = `KL14AB1234`), make/model/colour/year, past modifications with before-and-after photos |
| **Job cards** | Unique numbers, enforced status workflow, progress, assigned staff with commission, parts issued from stock, photographs, customer approval, printable card |
| **Services** | Configurable catalogue with default prices, grouped by category |
| **Quotations** | Priced proposals, approval workflow, PDF, WhatsApp message, one-click conversion to invoice |
| **Invoices** | Line items for parts and labour, discount before tax, advance and partial payments, running balance, PDF, cancellation that reverses stock |
| **Payments** | Receipts with sequential numbers, advances held against a job card and auto-applied when invoiced, PDF receipt, payment-mode breakdown |
| **Inventory** | SKU catalogue, cost and selling price, stock ledger with running balance, low-stock alerts, insufficient-stock refusal, valuation |
| **Suppliers** | Contacts, purchases that receive into stock and update cost price, outstanding payables |
| **Employees** | Records, attendance, leave approval, per-job commission, advances, incentives, pro-rated monthly salary run |
| **Expenses** | Nine categories, monthly reporting, CSV export |
| **Reports** | 13 reports, each exportable to CSV and PDF |
| **Marketing** | Instagram captions and WhatsApp messages from local templates, before/after gallery, content calendar |
| **Settings** | Business details, currency, dates, financial year, tax, document numbering, backups, theme |
| **Users** | Three roles, audit log, backup and restore |

---

## 6. Roles

| | ADMIN | MANAGER | STAFF |
|---|---|---|---|
| Dashboard, customer lookup | yes | yes | yes |
| Own assigned job cards, status updates | yes | yes | yes |
| Create/edit customers, vehicles, job cards | yes | yes | — |
| Quotations, invoices, payments, reports | yes | yes | — |
| Inventory, suppliers, purchases | yes | yes | — |
| Employees, expenses, salary run | yes | — | — |
| Users, settings, backups, audit log | yes | — | — |
| Delete a payment or cancel an invoice | yes | — | — |

STAFF see **only job cards assigned to them**, enforced server-side, not merely
hidden in the interface. Role rules live on the controllers as `@PreAuthorize`;
the UI permission flags are a convenience that mirrors them.

---

## 7. Money handling

Every rupee figure is a Java `BigDecimal`, two decimal places, `HALF_UP`.
There is no floating-point arithmetic anywhere in the financial path.

Order of operations on quotations and invoices:

```
subtotal = sum of line totals
taxable  = subtotal − discount
tax      = taxable × taxPercent ÷ 100
total    = taxable + tax
```

Discount is applied **before** tax, as Indian GST invoices are drawn up. All of
it lives in one class (`DocumentTotals`) used by both documents, so the two can
never disagree.

Invoice `amountPaid`, `balanceDue` and `status` are always re-derived from the
payment rows after any change, so the three cannot drift apart.

---

## 8. Building from source

### Prerequisites

| Tool | Version used |
|---|---|
| JDK | 21 (needs `jlink` and a `jmods` folder) |
| Maven | 3.9+ |
| Node.js | 20+ |
| Python | 3.11+ (asset generation only) |

### One command

```bash
export JAVA_HOME=/path/to/jdk-21
./build-tools/build-all.sh
```

That runs the React build, stages it inside the JAR, builds and tests the
backend, generates the trimmed Java runtime with `jlink`, and packages the NSIS
installer to `desktop/release/TorqueBay-Setup-x64.exe`.

Stop before packaging with `./build-tools/build-all.sh --no-installer`.

### Step by step

```bash
# 1. interface
cd frontend && npm ci && npm run build

# 2. put it inside the JAR
rm -rf ../backend/src/main/resources/static
cp -r dist/. ../backend/src/main/resources/static/

# 3. service (runs the test suite)
cd ../backend && mvn clean package

# 4. trimmed Java runtime
jlink --add-modules java.base,java.sql,java.naming,... --output ../desktop/runtime \
      --compress=zip-6 --no-header-files --no-man-pages --strip-debug

# 5. installer
cd ../desktop && npm ci && npm run dist
```

### Regenerating the artwork

```bash
python build-tools/gen_icon.py
```

Draws the icon (`.ico`, every Windows size), the splash image and the NSIS
sidebar and header bitmaps from one vector definition.

---

## 9. Development

```bash
# terminal 1 — service with hot classes
./build-tools/run-backend.sh 8713 ~/.torquebay-dev-data

# terminal 2 — Vite dev server, proxies /api to 8713
cd frontend && npm run dev

# or the whole desktop shell against the built JAR
cd desktop && npm start
```

Set `TB_DEVTOOLS=1` to open DevTools with the window.

---

## 10. Testing

| Suite | Count | Run with |
|---|---|---|
| JUnit 5 + Mockito unit and integration | 85 | `cd backend && mvn test` |
| End-to-end API workflow | 167 | `python build-tools/e2e_api_test.py http://127.0.0.1:8713` |

The end-to-end suite drives a running service through the complete business
workflow the way the application does, and asserts the failures too:
insufficient stock, overpayment, illegal status transitions, double booking,
duplicate registration, role restrictions and the backup/restore round trip.

See `docs/TEST-RESULTS.md` for the recorded run.

---

## 11. Backup and restore

- **Automatic** daily at 21:30, with catch-up if the PC was switched off, and
  configurable retention. Manual backups are never auto-deleted.
- **Manual** from Settings → Backup, with an optional label.
- A backup is a ZIP holding an H2 script dump plus a manifest.
- **Restore** validates the file, takes a safety snapshot of current data
  first, then replaces everything. It requires typing `RESTORE` to confirm.

**A backup holds the database only.** Photographs and generated PDFs sit beside
it. For a complete off-site archive, copy the whole `%APPDATA%\TorqueBay`
folder. The application says so, in those words, on the backup screen.

Full detail in `docs/BACKUP-AND-RESTORE.md`.

---

## 12. Security

- Passwords stored as BCrypt hashes only, cost 10.
- Minimum 8 characters with a letter and a digit; obvious choices rejected.
- No default account ships with the product.
- Session-based authentication, fresh session on each login (fixation guard).
- Service bound to loopback only.
- Role rules enforced on the server.
- Audit log records logins, failures, invoice cancellations, deleted payments,
  stock movements, password resets and restores. It is append-only.
- The last active administrator cannot demote, deactivate or delete themselves.
- Electron renderer runs with context isolation on and Node integration off;
  the preload exposes three functions and nothing else.

CSRF protection is deliberately disabled: the service listens on loopback only
and is reachable solely from the application's own window. This is recorded in
`SecurityConfig` with the reasoning, not left as an accident.

---

## 13. Known limitations

- **Windows x64 only.** No macOS or Linux build is produced.
- **Single machine.** One installation, one PC. There is no networked
  multi-terminal mode; two copies on one PC are prevented deliberately.
- **The rupee sign is not used in PDFs.** PDF base-14 fonts are Latin-1 only
  and have no `₹` glyph. Printed documents use a configurable text symbol
  (`Rs.` by default); the on-screen interface uses the real `₹`. Embedding a
  Unicode font would mean shipping a font with its own redistribution terms.
- **The installer is unsigned.** Windows SmartScreen will warn on first run
  until you buy a code-signing certificate and set `win.signtoolOptions`.
- **No licence enforcement.** Nothing in the build restricts who may install
  it. If you sell it, add activation separately.

---

## 14. Repository layout

```
TorqueBay/
  backend/       Spring Boot service, Flyway schema, JUnit tests
  frontend/      React + TypeScript interface
  desktop/       Electron shell, icons, NSIS config, installer output
  build-tools/   build script, asset generation, E2E suite, code generators
  docs/          user guide, backup guide, test results
```
