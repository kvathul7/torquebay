# Backup and Restore

Your TorqueBay records live on one PC. There is no cloud copy. This document
explains exactly what is backed up, what is not, and how to get your business
back if the machine dies.

---

## 1. Where everything is

```
%APPDATA%\TorqueBay\
  data\
    db\        torquebay.mv.db        the database: every customer, job,
                                      invoice, payment, stock movement
    uploads\   <year>\<month>\        job photographs and documents
    pdf\                              generated invoices and reports
    backups\   torquebay-backup-*.zip
  logs\
    torquebay.log
```

On a typical PC that expands to:

```
C:\Users\<you>\AppData\Roaming\TorqueBay\
```

Open it from **File → Open the data folder** inside the application.

This folder is deliberately **outside** the installation directory, so
updating, repairing or uninstalling TorqueBay never touches it.

---

## 2. What a backup contains, and what it does not

| | In the ZIP |
|---|---|
| Customers, vehicles, job cards | yes |
| Quotations, invoices, payments | yes |
| Inventory and the full stock ledger | yes |
| Suppliers and purchases | yes |
| Employees, attendance, salary history | yes |
| Expenses, settings, users, audit log | yes |
| **Job photographs** | **no** |
| **Generated PDFs** | **no** |

> **This is the single most important thing in this document.**
> A backup ZIP holds the database only. Photographs can run to gigabytes, so
> copying them into every nightly backup would quickly fill the disk.
>
> **For a complete archive, copy the whole `%APPDATA%\TorqueBay` folder.**

A backup also carries a small manifest recording when it was taken, by whom,
the application version and the table count. Restore reads it to confirm the
file really is a TorqueBay backup before touching anything.

---

## 3. Automatic backups

On by default.

- Runs at **21:30** each day, after the workshop closes.
- If the PC was switched off at that hour, it catches up within six hours of
  the next start.
- Automatic backups older than the **retention period** (30 days by default)
  are deleted.
- **Manual backups are never deleted automatically.**

Change the schedule setting and retention in **Settings → Backups and theme**.

---

## 4. Taking a backup by hand

**Settings → Backup → Back up now.** Add a label — it goes in the file name,
so `before-price-change` is more useful than a bare timestamp.

Do this before anything you might regret: a big price change, deleting a
customer, importing data, or a Windows upgrade.

---

## 5. The off-site copy

Automatic backups sit on the same disk as the live database, so they protect
you from mistakes, not from the disk failing, the PC being stolen, or
ransomware.

**Weekly, do this:**

1. Plug in a pen drive or external disk.
2. Open **File → Open the data folder**.
3. Go up one level to the `TorqueBay` folder.
4. Copy the whole folder to the drive.
5. Keep it somewhere other than the workshop.

Or point OneDrive, Google Drive or Dropbox at that folder and let it sync.
That works, with one rule: **close TorqueBay before relying on a synced copy
of the database**, because a copy taken mid-write may not open.

The backups folder alone is safe to sync at any time — those ZIPs are complete
and consistent the moment they are written.

---

## 6. Restoring

> Restoring **replaces every current record** with the contents of the backup.
> It is not a merge. Anything entered since that backup was taken is gone.

1. **Settings → Backup.**
2. Find the backup and press the **restore** icon.
3. TorqueBay validates the file and shows when it was taken, which version
   wrote it and how many tables it holds. A file that is not a TorqueBay
   backup is refused here.
4. Read the warning, then type **RESTORE** to confirm.
5. TorqueBay takes a **safety snapshot of your current data first**, named
   `...-before-restore.zip`, so a mistaken restore can itself be undone.
6. Every record is replaced.
7. You are signed out, because the user accounts came from the backup too.
   Sign in with the password that was in use **at the time of that backup**.

### Photographs after a restore

The database now references photographs by file name. If you restored onto a
machine whose `uploads` folder is missing or different, those photographs will
not open. Copy the `uploads` folder from your archive back into place.

---

## 7. Moving to a new PC

1. On the old PC, open TorqueBay and take a **manual backup**.
2. Close TorqueBay.
3. Copy the whole `%APPDATA%\TorqueBay` folder to a drive.
4. On the new PC, install TorqueBay but **do not run it yet**.
5. Copy the folder into `%APPDATA%` on the new PC.
6. Start TorqueBay. Everything is there, including photographs — no restore
   step needed, because you moved the live data, not a backup of it.

If TorqueBay has already been run on the new PC and created an empty database,
close it, replace the `data` folder with the one you copied, and start again.

---

## 8. Disaster recovery

**The PC is dead but you have the folder:** follow section 7 from step 4.

**The PC is dead and you only have backup ZIPs:** install TorqueBay on the new
machine, run it, complete the setup wizard with any temporary administrator
(it is about to be replaced), copy your ZIP into the backups folder, then
restore it from Settings → Backup. Sign in with your real account afterwards.
Photographs are not recoverable from a ZIP; see section 2.

**The database will not open:** this usually means an unclean shutdown left a
lock file. Restart Windows first. If it persists, restore your most recent
backup.

---

## 9. A sensible routine

| When | What |
|---|---|
| Every evening | Automatic, nothing to do |
| Before anything risky | Manual backup with a label |
| Every week | Copy the whole `TorqueBay` folder to a pen drive |
| Every month | Take that drive off the premises, and **test a restore** |

The last one matters most. A backup nobody has ever restored is a guess, not a
plan. Test it on a spare machine once, so you know the procedure before the
day you need it.
