package com.torquebay.workshop.config;

import jakarta.annotation.PostConstruct;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Component;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

/**
 * Resolves and creates the persistent folder layout. Everything the business
 * cannot afford to lose lives under {@code app.data-dir}:
 *
 * <pre>
 * &lt;data-dir&gt;/
 *   db/        garage.mv.db          H2 database files
 *   uploads/   &lt;yyyy&gt;/&lt;MM&gt;/*.jpg    job photos and documents
 *   pdf/       invoices, receipts, quotations, reports
 *   backups/   torquebay-backup-*.zip
 *   logs/
 * </pre>
 */
@Slf4j
@Component
public class StoragePaths {

    private final Path root;

    public StoragePaths(AppProperties props) {
        String configured = props.getDataDir();
        if (configured == null || configured.isBlank()) {
            configured = System.getProperty("user.home") + "/.torquebay-torquebay";
        }
        this.root = Paths.get(configured).toAbsolutePath().normalize();
    }

    @PostConstruct
    void prepare() {
        for (Path p : new Path[]{root, db(), uploads(), pdf(), backups(), logs()}) {
            mkdirs(p);
        }
        log.info("Business data directory: {}", root);
    }

    public Path root()    { return root; }
    public Path db()      { return root.resolve("db"); }
    public Path uploads() { return root.resolve("uploads"); }
    public Path pdf()     { return root.resolve("pdf"); }
    public Path backups() { return root.resolve("backups"); }
    public Path logs()    { return root.resolve("logs"); }

    /** Upload target bucketed by year/month so a single folder never grows unbounded. */
    public Path uploadBucket(int year, int month) {
        Path p = uploads().resolve(String.valueOf(year)).resolve(String.format("%02d", month));
        mkdirs(p);
        return p;
    }

    /**
     * Resolves a stored relative upload path, refusing anything that escapes the
     * uploads folder (path traversal guard for the photo download endpoint).
     */
    public Path resolveUpload(String relative) {
        Path resolved = uploads().resolve(relative).normalize();
        if (!resolved.startsWith(uploads())) {
            throw new IllegalArgumentException("Illegal upload path: " + relative);
        }
        return resolved;
    }

    private void mkdirs(Path p) {
        try {
            Files.createDirectories(p);
        } catch (IOException e) {
            throw new UncheckedIOException("Cannot create data directory " + p, e);
        }
    }
}
