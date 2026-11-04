# TorqueBay — User Guide

Workshop management for vehicle modification and service businesses.

---

## 1. Installing

1. Double-click **TorqueBay-Setup-x64.exe**.
2. Windows may warn that the publisher is unknown. Choose **More info →
   Run anyway**. (The installer is not code-signed; see your supplier.)
3. That is all. There are no further questions — a progress bar runs for
   about twenty seconds and TorqueBay opens by itself.

You get a **TorqueBay** icon on the desktop and in the Start Menu for every
launch after that.

You do **not** need Java, Node.js, a database, Docker, or an internet
connection. Everything the application needs is inside the installer.

**Requirements:** Windows 10 or 11, 64-bit. About 400 MB of disk space, plus
room for your photographs.

---

## 2. First run

Double-click the desktop icon. A splash screen appears for a few seconds while
the application starts its own service, then the **setup wizard** opens.

### Step 1 — Your workshop

Enter your business name, address, phone and email. These print on every
invoice, quotation and receipt you issue. You can change them later in
Settings.

### Step 2 — Administrator account

Create the owner account: your name, a username and a password.

> **Write the password down and keep it somewhere safe.** TorqueBay stores no
> copy of it and there is no "forgot password" link — your records are on your
> own PC, not on anyone's server.

Passwords must be at least 8 characters with a letter and a number.

### Step 3 — Billing

- **Invoice prefix** — invoices will be numbered `INV0001`, `INV0002` and so
  on. Change the prefix to anything you like.
- **GST** — off by default. Switch it on and set your rate if you bill with
  tax.

Press **Finish and sign in**. You are taken straight into the application.

---

## 3. Everyday use

### The dashboard

Opens on every launch and refreshes itself. It shows today's bookings, work in
the bay, anything overdue, money billed and collected, pending payments,
estimated profit and low stock.

Click any tile to jump to that section.

### Keyboard shortcuts

| Keys | Action |
|---|---|
| `Ctrl` + `K` | Search customers, registrations and job cards |
| `Ctrl` + `/` | Show all shortcuts |
| `Ctrl` + `1` | Dashboard |
| `Ctrl` + `2` | Job cards |
| `Ctrl` + `3` | Bookings |
| `Ctrl` + `4` | Customers |
| `Ctrl` + `5` | Quotations |
| `Ctrl` + `6` | Invoices |
| `Ctrl` + `7` | Inventory |
| `Ctrl` + `8` | Reports |
| `Ctrl` + `9` | Settings |

### The bell icon

Shows what needs attention right now: overdue jobs, cars ready for collection,
jobs waiting on parts, follow-up calls due and unpaid invoices.

---

## 4. A job, start to finish

### 4.1 Someone calls

**Bookings → Record enquiry.** Name and phone are enough. Add what they want,
a preferred date and slot, and where they heard about you.

The slot grid shows what is free. TorqueBay refuses a third booking in a slot
that already holds two vehicles.

If they are not ready to book, set a **follow-up date**. It appears under
follow-ups due, and in the bell, on that day.

### 4.2 The car arrives

Open the enquiry and press **Convert to job card** (the arrow icon). Enter the
registration number and vehicle details.

This creates the customer and the vehicle if they are not already on file,
then opens a job card. Nothing is typed twice.

For a walk-in with no prior enquiry, go to **Job cards → New job card**.

### 4.3 Building the job card

Pick services from your catalogue — description and price fill in
automatically. Add custom lines for anything not in the catalogue. The
estimate adds up as you go, or type a round figure to override it.

Assign the technicians doing the work and, if you pay commission, the amount
for the job. It splits equally between those assigned.

Press **Print** for a copy the customer can sign.

### 4.4 Working through it

Open the job card and move it along:

```
Booked → Vehicle received → In progress → Quality check
       → Ready for delivery → Delivered
```

With side-steps to **Waiting for parts**, back to **In progress** if quality
check fails, and **Cancelled** at any point before delivery.

TorqueBay refuses jumps that do not make sense — a job cannot go from Booked
straight to Delivered.

**Record approval** before a job can be marked ready for delivery. Note how
they approved it: signed the card, confirmed on WhatsApp, agreed on the phone.

**Issue parts** takes materials out of stock and onto the job. If there is not
enough, it refuses and tells you exactly how much is on hand.

**Attach photographs** as Before, After, Progress or Document. Before-and-after
pairs feed the marketing gallery.

### 4.5 Quoting first (optional)

For bigger jobs, **Quotations → New quotation**. Build it from the catalogue
and the parts list, set a discount, print it or generate a WhatsApp message
with every line and the total already filled in.

When the customer agrees, mark it **Approved**, then **Convert to invoice** —
every line copies across and the quotation locks.

### 4.6 Taking money

**Before the invoice:** record an advance against the job card. Leave the
invoice field blank on the payment form. When you raise the invoice,
TorqueBay applies the advance automatically.

**Raising the invoice:** from the job card press **Raise invoice**, or go to
Invoices → New invoice. Linking the job card keeps profit reporting accurate.

> **"Take the parts out of stock now"** — leave this on for a counter sale.
> Turn it **off** if the parts were already issued to the job card on the
> floor, otherwise the stock comes off twice. TorqueBay detects this and turns
> it off for you when it can.

**Payments:** record cash, UPI, card, bank transfer or cheque. TorqueBay
refuses more than the outstanding balance and tells you what is left. The
status moves Unpaid → Partly paid → Paid on its own. Print a receipt for any
payment.

**Cancelling an invoice** returns the stock it issued and releases payments
already taken as credit on the customer's ledger. The money was really
received, so it is never silently deleted.

---

## 5. Stock

**Inventory → New item.** Give it an SKU, unit, what you pay, what you charge,
a reorder level and your opening stock.

Everything that changes stock is recorded in the **stock ledger** with the
resulting balance: purchases, issues to jobs, returns, damage and corrections.

- **Low stock** — anything at or below its reorder level, on the dashboard and
  in the bell.
- **Correction** — after a physical count, choose the Correction movement type
  and enter what is actually on the shelf.
- **Purchases** — recording a purchase receives the stock and updates that
  item's cost price to what you just paid. Anything unpaid becomes a supplier
  balance.

---

## 6. Staff

**Team** holds your people, their salary and commission rate.

- **Attendance** — a daily register. "Mark all present" then correct the
  exceptions is usually fastest.
- **Leave** — requests are recorded and an administrator approves them.
  Approving fills in the attendance register automatically.
- **Advances** deduct from the next salary run until settled.
- **Incentives** add to that month's pay.
- **Salary run** — pro-rates pay from attendance, adds commission from jobs
  delivered that month plus incentives, deducts unsettled advances.

> If you mark no attendance at all for a month, TorqueBay pays the full salary
> rather than zero. An empty register means you are not using attendance, not
> that nobody turned up.

---

## 7. Reports

Thirteen reports, each shown on screen and exportable to **CSV** (opens in
Excel) or **PDF** (ready to print or send):

Daily sales · Monthly sales · Annual sales · Outstanding balances ·
Completed jobs · Most popular services · Employee performance ·
Inventory valuation · Low stock · Job profitability · Expenses ·
Supplier dues · Collections by payment mode

Reports marked "date range" use the dates at the top of the screen.

---

## 8. Marketing

Everything here runs on your own PC from editable templates. **No AI service
is used and no internet connection is needed.**

- **Instagram captions** — pick a finished job; the brand, model, colour,
  services and turnaround fill in, with hashtags.
- **WhatsApp messages** — quotations with every line and total, job-ready
  notices, review requests and follow-ups.
- **Gallery** — before-and-after pairs from your photographed jobs.
- **Content calendar** — plan posts ahead and tick them off.
- **Templates** — edit the wording once and every message follows it.

Press **Copy** and paste into Instagram or WhatsApp.

---

## 9. Users and roles

**Administrator** — everything, including money, staff, settings and backups.
**Manager** — customers, vehicles, jobs, quotations, invoices, inventory and
reports, but not staff records, expenses, users or backups.
**Staff** — only the job cards assigned to them, plus customer lookup.

These are enforced by the application, not merely hidden. A staff member
cannot reach invoices by typing the address.

When you create a user they are asked to set their own password at first
sign-in. Use **Reset password** if someone forgets theirs.

The **audit log** records sign-ins, failed attempts, cancelled invoices,
deleted payments, stock movements, password resets and restores. It cannot be
edited from inside the application.

---

## 10. Settings

- **Business** — your details as they print, plus currency symbol, date format
  and financial year start.
- **Billing and tax** — whether to charge tax, what to call it, the rate, your
  invoice prefix and default terms.
- **Numbering** — set the next invoice, job card, quotation or receipt number
  to match your old paper books.
- **Backups and theme** — automatic backup schedule and retention.
- **About** — your version and exactly where your data is stored.

---

## 11. Looking after your data

Your records are on **this PC only**. Nothing is uploaded anywhere.

```
%APPDATA%\TorqueBay\data\
```

Open it from **File → Open the data folder**, or from Settings → About.

Read `BACKUP-AND-RESTORE.md`. The short version:

- TorqueBay backs up automatically every evening at 9:30 PM.
- A backup holds the **database only**, not photographs or PDFs.
- **Copy the whole data folder to a pen drive or cloud storage regularly.**
  That is the only complete copy of your business.

---

## 12. If something goes wrong

**"The TorqueBay service is not responding"**
The background service stopped. Close TorqueBay completely and open it again.
Your data is untouched. If it keeps happening, restart Windows, then send your
supplier the log from **File → Open the log file**.

**TorqueBay will not start after a crash or power cut**
The database may have been left locked. Restart Windows; that clears it. If it
persists, restore your most recent backup.

**I forgot the administrator password**
There is no recovery. Another administrator can reset it from Users. If the
owner account is the only one, the data cannot be unlocked — which is also why
nobody else can read your records. Create a second administrator now, before
you need one.

**The window is blank or odd**
Press `Ctrl` + `R`, or use View → Reload.

**Nothing happens when I double-click the icon**
It may already be running — TorqueBay allows only one copy at a time; check
the taskbar. Otherwise it is still starting; the service can take up to 30
seconds on an older PC.

---

## 13. Uninstalling

Settings → Apps → TorqueBay → Uninstall. Confirm, and it removes the program,
the desktop icon and the Start Menu entry.

**Your business data is always kept.** The uninstaller never deletes your
customers, invoices, photographs or backups. Reinstalling TorqueBay later —
even months later — brings all of it back exactly as it was.

If you genuinely want everything gone, delete this folder by hand after
uninstalling:

```
%APPDATA%\TorqueBay
```

Paste that into the address bar of File Explorer. **There is no way to undo
that deletion**, so take a backup first if there is any doubt.
