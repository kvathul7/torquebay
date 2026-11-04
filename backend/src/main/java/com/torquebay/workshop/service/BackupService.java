package com.torquebay.workshop.service;

import com.torquebay.workshop.config.StoragePaths;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.scheduling.annotation.Scheduled;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.Instant;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.ZoneId;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Comparator;
import java.util.List;
import java.util.zip.ZipEntry;
import java.util.zip.ZipFile;
import java.util.zip.ZipOutputStream;

/**
 * Backup and restore.
 *
 * A backup is a single ZIP in {@code <data-dir>/backups/} containing an H2
 * script dump of the whole database plus a manifest. Photos and PDFs are
 * referenced, not copied, because a few years of workshop photographs would
 * make every backup enormous - the documentation explains that the uploads
 * folder should be copied alongside for a full off-site archive.
 *
 * Restore is deliberately a two-step, explicitly confirmed operation, and it
 * always snapshots the current database first so a mistaken restore is itself
 * recoverable.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class BackupService {

    private static final DateTimeFormatter STAMP =
            DateTimeFormatter.ofPattern("yyyy-MM-dd_HHmmss");
    private static final String SCRIPT_ENTRY = "torquebay-database.sql";
    private static final String MANIFEST_ENTRY = "manifest.properties";

    private final JdbcTemplate jdbc;
    private final StoragePaths paths;
    private final SettingService settings;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record BackupFile(String fileName, long sizeBytes, LocalDateTime createdAt,
                             boolean automatic) {}

    public record BackupResult(String fileName, long sizeBytes, String path, String message) {}

    public record RestorePreview(String fileName, String createdAt, String applicationVersion,
                                 long tableCount, long sizeBytes, boolean valid, String problem) {}

    // -------------------------------------------------------------------- create

    @Transactional
    public BackupResult createBackup(String label) {
        String suffix = (label == null || label.isBlank()) ? "manual" : sanitise(label);
        String name = "torquebay-backup-" + LocalDateTime.now().format(STAMP) + "-" + suffix + ".zip";
        Path zipPath = paths.backups().resolve(name);
        Path scriptPath = paths.backups().resolve(name + ".sql.tmp");

        try {
            // H2's SCRIPT command writes a complete, self-contained DDL+data dump.
            jdbc.execute("SCRIPT DROP TO '" + scriptPath.toString().replace("\\", "/") + "'");

            long tables = countTables();
            try (ZipOutputStream zip = new ZipOutputStream(Files.newOutputStream(zipPath))) {
                zip.putNextEntry(new ZipEntry(SCRIPT_ENTRY));
                Files.copy(scriptPath, zip);
                zip.closeEntry();

                zip.putNextEntry(new ZipEntry(MANIFEST_ENTRY));
                String manifest = String.join("\n",
                        "application=TorqueBay",
                        "applicationVersion=1.0.0",
                        "schema=h2",
                        "createdAt=" + LocalDateTime.now(),
                        "createdBy=" + propertyValue(currentUser.username()),
                        "businessName=" + propertyValue(settings.businessName()),
                        "tableCount=" + tables,
                        "note=Restore this file from Settings > Backup inside the application.",
                        "uploadsIncluded=false",
                        "uploadsFolder=" + propertyValue(paths.uploads().toString())) + "\n";
                zip.write(manifest.getBytes(java.nio.charset.StandardCharsets.UTF_8));
                zip.closeEntry();
            }
            Files.deleteIfExists(scriptPath);

            long size = Files.size(zipPath);
            settings.put("backup.lastRunAt", LocalDateTime.now().toString());
            audit.record("BACKUP_CREATED", "Backup", name,
                    "Backup written, " + (size / 1024) + " KB, " + tables + " tables");

            return new BackupResult(name, size, zipPath.toString(),
                    "Backup saved. Copy the uploads folder too for a complete off-site archive.");

        } catch (IOException e) {
            quietDelete(scriptPath);
            quietDelete(zipPath);
            throw new UncheckedIOException("Backup failed: " + e.getMessage(), e);
        } catch (RuntimeException e) {
            quietDelete(scriptPath);
            quietDelete(zipPath);
            throw new ApiException(org.springframework.http.HttpStatus.INTERNAL_SERVER_ERROR,
                    "BACKUP_FAILED", "The backup could not be created: " + e.getMessage());
        }
    }

    // --------------------------------------------------------------------- list

    public List<BackupFile> list() {
        List<BackupFile> out = new ArrayList<>();
        try (var stream = Files.list(paths.backups())) {
            stream.filter(p -> p.getFileName().toString().endsWith(".zip"))
                  .forEach(p -> {
                      try {
                          String fileName = p.getFileName().toString();
                          out.add(new BackupFile(fileName, Files.size(p),
                                  LocalDateTime.ofInstant(
                                          Files.getLastModifiedTime(p).toInstant(),
                                          ZoneId.systemDefault()),
                                  fileName.contains("-auto")));
                      } catch (IOException ignored) {
                          // A file that vanished mid-listing simply does not appear.
                      }
                  });
        } catch (IOException e) {
            throw new UncheckedIOException("Could not read the backups folder", e);
        }
        out.sort(Comparator.comparing(BackupFile::createdAt).reversed());
        return out;
    }

    public Path fileFor(String fileName) {
        Path p = paths.backups().resolve(sanitiseFileName(fileName)).normalize();
        if (!p.startsWith(paths.backups()) || !Files.isReadable(p)) {
            throw ApiException.notFound("Backup", fileName);
        }
        return p;
    }

    // ------------------------------------------------------------------ validate

    /** Inspects a backup without touching the live database. */
    public RestorePreview inspect(String fileName) {
        Path p = fileFor(fileName);
        try (ZipFile zip = new ZipFile(p.toFile())) {
            ZipEntry script = zip.getEntry(SCRIPT_ENTRY);
            ZipEntry manifest = zip.getEntry(MANIFEST_ENTRY);
            if (script == null) {
                return new RestorePreview(fileName, "-", "-", 0, Files.size(p), false,
                        "This ZIP does not contain a TorqueBay database dump.");
            }
            String createdAt = "-";
            String version = "-";
            long tables = 0;
            if (manifest != null) {
                var props = new java.util.Properties();
                try (var in = zip.getInputStream(manifest)) {
                    props.load(in);
                } catch (IllegalArgumentException e) {
                    // An unreadable manifest is a reason to report the backup as
                    // suspect, not to blow up the request with a 500/400.
                    return new RestorePreview(fileName, "-", "-", 0, Files.size(p), false,
                            "The backup manifest is corrupt: " + e.getMessage());
                }
                createdAt = props.getProperty("createdAt", "-");
                version = props.getProperty("applicationVersion", "-");
                try {
                    tables = Long.parseLong(props.getProperty("tableCount", "0"));
                } catch (NumberFormatException ignored) {
                    tables = 0;
                }
                String app = props.getProperty("application", "");
                if (!app.contains("TorqueBay")) {
                    return new RestorePreview(fileName, createdAt, version, tables, Files.size(p),
                            false, "This backup was made by a different application.");
                }
            }
            return new RestorePreview(fileName, createdAt, version, tables, Files.size(p),
                    true, null);
        } catch (IOException e) {
            return new RestorePreview(fileName, "-", "-", 0, 0, false,
                    "The file is not a readable ZIP archive: " + e.getMessage());
        }
    }

    // ------------------------------------------------------------------- restore

    /**
     * Replaces the entire database with the contents of a backup.
     *
     * The caller must pass confirm=true, and a safety snapshot of the current
     * data is taken first. RUNSCRIPT is executed after dropping all objects, so
     * the result is exactly the backed-up state rather than a merge.
     */
    @Transactional
    public BackupResult restore(String fileName, boolean confirm) {
        if (!confirm) {
            throw ApiException.badRequest(
                    "Restoring replaces all current data. Confirm the operation to continue.");
        }
        RestorePreview preview = inspect(fileName);
        if (!preview.valid()) {
            throw ApiException.badRequest("This backup cannot be restored: " + preview.problem());
        }

        Path source = fileFor(fileName);
        BackupResult safety = createBackup("before-restore");
        Path extracted = paths.backups().resolve(fileName + ".restore.tmp.sql");

        try (ZipFile zip = new ZipFile(source.toFile())) {
            ZipEntry script = zip.getEntry(SCRIPT_ENTRY);
            try (var in = zip.getInputStream(script)) {
                Files.copy(in, extracted, StandardCopyOption.REPLACE_EXISTING);
            }

            // The dump was written with SCRIPT DROP, so it recreates everything.
            jdbc.execute("DROP ALL OBJECTS");
            jdbc.execute("RUNSCRIPT FROM '" + extracted.toString().replace("\\", "/") + "'");

            long tables = countTables();
            audit.recordAs(currentUser.username(), "DATABASE_RESTORED", "Backup", fileName,
                    "Restored from " + fileName + " (" + tables + " tables). "
                            + "Safety snapshot: " + safety.fileName());

            return new BackupResult(fileName, preview.sizeBytes(), source.toString(),
                    "Restored " + tables + " tables from " + fileName
                            + ". Your previous data was saved as " + safety.fileName()
                            + ". Please sign in again.");

        } catch (IOException e) {
            throw new UncheckedIOException("Restore failed: " + e.getMessage(), e);
        } catch (RuntimeException e) {
            throw new ApiException(org.springframework.http.HttpStatus.INTERNAL_SERVER_ERROR,
                    "RESTORE_FAILED",
                    "The restore failed and was rolled back: " + e.getMessage()
                            + " Your data before the attempt is in " + safety.fileName() + ".");
        } finally {
            quietDelete(extracted);
        }
    }

    @Transactional
    public void deleteBackup(String fileName) {
        Path p = fileFor(fileName);
        try {
            Files.delete(p);
        } catch (IOException e) {
            throw new UncheckedIOException("Could not delete " + fileName, e);
        }
        audit.record("BACKUP_DELETED", "Backup", fileName, "Removed backup " + fileName);
    }

    // ----------------------------------------------------------------- scheduled

    /**
     * Automatic daily backup at 21:30, after the workshop closes. Controlled by
     * {@code backup.autoEnabled}; old automatic backups are pruned using
     * {@code backup.retentionDays}. Manual backups are never pruned.
     */
    @Scheduled(cron = "0 30 21 * * *", zone = "Asia/Kolkata")
    public void scheduledBackup() {
        if (!settings.getBoolean("backup.autoEnabled", true)) {
            return;
        }
        try {
            BackupResult result = createBackup("auto");
            log.info("Automatic backup written: {} ({} KB)", result.fileName(),
                    result.sizeBytes() / 1024);
            pruneOldAutomaticBackups();
        } catch (RuntimeException e) {
            log.error("Automatic backup failed", e);
            audit.recordAs("system", "BACKUP_FAILED", "Backup", null, e.getMessage());
        }
    }

    /** Catches up if the machine was switched off at the scheduled hour. */
    @Scheduled(initialDelay = 120_000, fixedDelay = 6 * 60 * 60 * 1000)
    public void catchUpBackup() {
        if (!settings.getBoolean("backup.autoEnabled", true)) {
            return;
        }
        String last = settings.getRaw("backup.lastRunAt");
        if (last != null && !last.isBlank()) {
            try {
                if (!LocalDateTime.parse(last).toLocalDate().isBefore(LocalDate.now())) {
                    return;   // already backed up today
                }
            } catch (RuntimeException ignored) {
                // An unparseable stamp just means we take a backup now.
            }
        }
        log.info("No backup yet today - taking one now.");
        scheduledBackup();
    }

    /** Deletes automatic backups past the retention window. Manual ones are kept. */
    public int pruneOldAutomaticBackups() {
        int retentionDays = Math.max(1, settings.getInt("backup.retentionDays", 30));
        Instant cutoff = Instant.now().minusSeconds((long) retentionDays * 86_400);
        int removed = 0;
        for (BackupFile f : list()) {
            if (!f.automatic()) {
                continue;   // only automatic backups are pruned
            }
            Path p = paths.backups().resolve(f.fileName());
            try {
                if (Files.getLastModifiedTime(p).toInstant().isBefore(cutoff)) {
                    Files.delete(p);
                    removed++;
                }
            } catch (IOException e) {
                log.warn("Could not prune {}: {}", f.fileName(), e.getMessage());
            }
        }
        if (removed > 0) {
            log.info("Pruned {} automatic backup(s) older than {} days", removed, retentionDays);
        }
        return removed;
    }

    // ------------------------------------------------------------------ internals

    private long countTables() {
        Long count = jdbc.queryForObject(
                "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'PUBLIC'",
                Long.class);
        return count == null ? 0 : count;
    }

    private void quietDelete(Path p) {
        try {
            Files.deleteIfExists(p);
        } catch (IOException ignored) {
            // Nothing useful to do; a leftover temp file is harmless.
        }
    }

    private static String sanitise(String s) {
        return s.toLowerCase().replaceAll("[^a-z0-9-]", "-");
    }

    /**
     * Escapes a value for .properties format.
     *
     * Without this, a Windows path whose next folder begins with the letter u
     * (the uploads folder does) is read back as an invalid unicode escape, and
     * Properties.load rejects the whole manifest - which made every restore
     * fail. Note that the same hazard applies to Java comments, so the path is
     * described here rather than written out.
     */
    private static String propertyValue(String raw) {
        if (raw == null) {
            return "";
        }
        return raw.replace("\\", "\\\\")
                  .replace("\n", "\\n")
                  .replace("\r", "")
                  .replace(":", "\\:")
                  .replace("=", "\\=");
    }

    /** Rejects any path separator so a file name can never escape the folder. */
    private static String sanitiseFileName(String fileName) {
        if (fileName == null || fileName.isBlank()
                || fileName.contains("/") || fileName.contains("\\") || fileName.contains("..")) {
            throw ApiException.badRequest("That is not a valid backup file name.");
        }
        return fileName;
    }
}
