# TorqueBay — Test Results

Recorded run, TorqueBay 1.0.0.

| | |
|---|---|
| Date | 2026-11-04 |
| Machine | Windows 11 Home Single Language, 10.0.26300, x64 |
| Build JDK | OpenJDK 21.0.11 (JetBrains Runtime), `jlink` from the same JDK |
| Maven | 3.9.16 |
| Node | 24.15.0, npm 11.12.1 |
| Electron | 33.4.11 · electron-builder 25.1.8 |

**Totals: 254 automated checks, 0 failures.**

| Suite | Checks | Result |
|---|---|---|
| JUnit 5 / Mockito (unit + integration) | 85 | pass |
| End-to-end API workflow | 169 | pass |

The end-to-end suite was run **against the installed application** — the one
produced by `TorqueBay-Setup-x64.exe`, launched from its desktop shortcut,
running on its own bundled Java runtime — not against a development server.

---

## 1. JUnit suite

`cd backend && mvn test`

| Test class | Tests | Result |
|---|---|---|
| Application startup and seeded data | 6 | pass |
| Money arithmetic | 15 | pass |
| Quotation and invoice totals | 7 | pass |
| Invoice settlement status | 5 | pass |
| Invoicing, payments and stock (integration) | 8 | pass |
| Endpoint authorisation | 8 | pass |
| User accounts and password policy | 18 | pass |
| Phone and registration normalisation | 11 | pass |
| Marketing template filling | 7 | pass |
| **Total** | **85** | **0 failures, 0 errors** |

Notable coverage:

- `BigDecimal` rounding, Indian digit grouping, and the rule that a missing
  quantity is zero for a stock movement but one for a document line.
- Discount applied **before** tax, with the exact paise asserted.
- A zero-value invoice with no payment resolves to UNPAID, not PAID.
- Insufficient stock rolls the whole invoice back: no number burned, no
  partial lines, stock untouched.
- Cancelling an invoice returns its stock and converts payments to credit.
- Parts already issued on the floor are not deducted a second time at
  invoicing.
- The job-card status machine rejects illegal jumps and gates
  "ready for delivery" on recorded customer approval.
- The last active administrator cannot demote, deactivate or delete itself.
- A packaged build contains **no user accounts and no business identity**.

---

## 2. End-to-end suite

`python build-tools/e2e_api_test.py http://127.0.0.1:<port>`

| Section | Checks |
|---|---|
| 1. Health and first-run setup | 9 |
| 2. Authentication, session, roles | 5 |
| 3. Customers and vehicles | 7 |
| 4. Inventory and purchases | 12 |
| 5. Employees and attendance | 6 |
| 6. Bookings and conversion | 5 |
| 7. Job card lifecycle | 19 |
| 8. Quotations and invoices | 13 |
| 9. Advances, partial payments, balances | 15 |
| 10. PDF documents | 4 |
| 11. Reports and exports | 17 |
| 12. Expenses and dashboard | 7 |
| 13. Marketing assistant | 7 |
| 14. Role based access control | 20 |
| 15. Audit trail | 7 |
| 16. Settings | 5 |
| 17. Backup and restore | 11 |
| **Total** | **169** |

It asserts the refusals as hard as the successes:

- Short and guessable passwords rejected; setup refuses a second run.
- Duplicate vehicle registration rejected (`KL 14 AB 1234` and `KL-14-AB-1234`
  are recognised as the same vehicle).
- A third booking in a two-car slot refused.
- `BOOKED → DELIVERED` refused; "ready for delivery" refused before approval.
- Issuing 9999 units of a part with 39 on hand refused, with the shortfall
  named in the message.
- Paying more than the outstanding balance refused, quoting what is left.
- A fully paid invoice takes no further money.
- One job card cannot be invoiced twice; a converted quotation cannot be
  re-invoiced.
- Future-dated attendance and expenses refused.
- Restore refused without explicit confirmation.

---

## 3. The twenty scenarios from the specification

| # | Scenario | Result | Evidence |
|---|---|---|---|
| 1 | First-time installation | pass | One-click installer, run by double-click with no arguments: completed in 21 s with no prompts, installed to `%LOCALAPPDATA%\Programs\TorqueBay`, created desktop shortcut, Start Menu entry, uninstaller and registry entry, and launched the app itself |
| 2 | First-time administrator setup | pass | Wizard opened with **blank** business name and address; admin created; second attempt refused with HTTP 409 |
| 3 | Login and logout | pass | Correct sign-in returns the session; wrong password returns 401 with a non-specific message; logout clears it |
| 4 | Application restart | pass | Closed and relaunched from the desktop shortcut; account and all records intact |
| 5 | Customer creation | pass | Created, searched, phone normalised `98 470 11223` → `9847011223` |
| 6 | Vehicle registration | pass | Created, registration normalised, duplicate rejected |
| 7 | Job card creation | pass | `JC0001` created from a booking, `JC0002` created directly; estimate summed from service lines |
| 8 | Job status updates | pass | Full lifecycle walked; illegal transitions refused |
| 9 | Quotation generation | pass | Totals `41500 − 500 discount → 18% tax 7380 → 48380` verified to the paise |
| 10 | Invoice generation | pass | Converted from the approved quotation; every line copied; quotation locked |
| 11 | Advance and partial payments | pass | Advance taken pre-invoice and auto-applied on invoicing; partial then final payment |
| 12 | Outstanding balance calculations | pass | Balance and status re-derived from payment rows at every step |
| 13 | Inventory deductions | pass | 45 on hand → 6 issued → 39, with the ledger balance recorded |
| 14 | Insufficient stock handling | pass | Refused with HTTP 409 `INSUFFICIENT_STOCK` and the shortfall named |
| 15 | Employee permissions | pass | 20 checks across ADMIN / MANAGER / STAFF, enforced server-side |
| 16 | PDF generation | pass | Invoice, receipt, quotation and job card all returned valid `%PDF` documents |
| 17 | Database backup | pass | ZIP written, manifest validated, table count recorded |
| 18 | Database restore | pass | Safety snapshot taken; data created after the backup gone; data in the backup intact; the paid invoice still PAID |
| 19 | Update without data loss | pass | Ran the one-click installer again over a live installation holding real records. Afterwards: signed in with the pre-update password, customer "Pre-Update Customer", vehicle KL99UP1234, business name "Update Test Motors", invoice prefix UTM and the pre-update backup were all still present |
| 20 | Clean uninstall and reinstall | pass | Uninstaller removed the program files (0 items left), desktop shortcut, Start Menu entry and registry entry, and **kept** all business data including backups |

---

## 4. Installer verification

Performed on this Windows 11 machine, not inferred.

| Check | Result |
|---|---|
| Installer type | NSIS one-click (`oneClick: true`), PE32 GUI, 170 MB |
| Double-click install, no arguments | succeeds in 21 s, zero prompts |
| Auto-launch after install | yes |
| Install location | `%LOCALAPPDATA%\Programs\TorqueBay` (per-user, no elevation, not user-selectable) |
| Bundled Java runtime present | `resources\runtime\bin\javaw.exe` |
| Bundled service present | `resources\backend\torquebay-backend.jar`, 64.5 MB |
| Desktop shortcut | `TorqueBay.lnk` → installed exe, with the app icon |
| Start Menu | `Programs\TorqueBay\TorqueBay.lnk` |
| Add/Remove Programs | "TorqueBay 1.0.0", publisher "TorqueBay" |
| Uninstaller | present and functional |
| Data folder on first run | `%APPDATA%\TorqueBay\data` with `db`, `uploads`, `pdf`, `backups`, `logs` |

### Runs with no system Java

The packaged JAR was executed with `JAVA_HOME` and `JDK_HOME` unset, using
only `desktop\runtime\bin\java.exe`. It started, migrated the schema, served
the interface and answered the health probe. The end user never installs Java.

### Startup behaviour

| | |
|---|---|
| Electron picks a free loopback port | observed: 51103, 54029, 54472, 58479 across runs |
| Splash shown until the service answers | yes |
| Backend ready | 12–27 s cold, ~12 s warm |
| Window opens on `http://127.0.0.1:<port>/` | yes |
| Console window shown | none |
| Second launch | focuses the existing window instead of starting a second copy |
| Quit | graceful shutdown, database closed cleanly |

---

## 4a. Uninstall behaviour under the one-click installer

Switching to `oneClick: true` changed one behaviour, recorded here because the
documentation had to change with it.

electron-builder's one-click uninstaller shows its own confirmation
("Are you sure you want to uninstall TorqueBay?") and then runs the rest
non-interactively. `${Silent}` is therefore true inside `customUnInstall`, so
the custom "Keep your business data?" prompt is **skipped**.

| | Assisted build (`oneClick: false`) | One-click build (shipped) |
|---|---|---|
| Uninstall prompts to delete data | yes, defaulting to keep | no prompt |
| Business data after uninstall | kept unless the user opts out twice | **always kept** |
| Data during a silent update | kept | kept |

Verified by inspecting the uninstaller's dialogs through the Win32 API and
confirming the outcome on disk: program files, shortcut, Start Menu entry and
registry entry all removed; `db`, `uploads`, `pdf` and `backups` all intact.

This is the safer outcome for a workshop, so it was kept rather than worked
around. A buyer who genuinely wants their records gone deletes
`%APPDATA%\TorqueBay` by hand, which the user guide explains.

---

## 5. Interface verification

The built interface was driven in a real browser against the running service.

| Screen | Result |
|---|---|
| First-run wizard | Renders with every business field blank; Continue disabled until a name is typed |
| Login | Renders; wrong password shows a clear message |
| Dashboard | All tiles, the 14-day line chart, the status doughnut and the month bar chart render with live data |
| Job cards | List and board views; status chips, progress bars and overdue flags |
| Job card detail | Status panel, approval warning, services, parts ledger, photos, assignees, advances |
| Console errors | **0** |
| Short display (1280×620) | Auth screens stay centred and scrollable |

`npm run build` completes with no TypeScript errors; `tsc -b` is clean.

---

## 6. Known gaps

These are limitations of the build, stated rather than hidden.

1. **The installer is not code-signed.** Windows SmartScreen will warn on
   first run until a code-signing certificate is purchased and configured.
2. **Windows x64 only.** No macOS or Linux target is produced, and none was
   tested.
3. **Tested on one Windows build** (11 Home Single Language 10.0.26300).
   Windows 10 is supported by the Electron and Java versions used but was not
   exercised here.
4. **No load or concurrency testing.** The product is a single-user desktop
   application; the document-numbering lock is unit-tested for correctness but
   not stress-tested.
5. **PDF rupee glyph.** Printed documents use a configurable text symbol
   (`Rs.`), because PDF base-14 fonts have no `₹`. The screen uses the real
   symbol. This is a deliberate trade-off, not a defect.
6. **Restore depends on `uploads` being present.** A restore from a ZIP alone
   brings back records but not photographs; the backup screen and the backup
   guide both say so.
