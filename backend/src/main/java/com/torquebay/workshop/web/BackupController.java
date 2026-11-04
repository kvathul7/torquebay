package com.torquebay.workshop.web;

import com.torquebay.workshop.service.BackupService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/**
 * Backup and restore. ADMIN only: a restore replaces every business record.
 */
@RestController
@RequestMapping("/api/backup")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class BackupController {

    private final BackupService backups;

    public record CreateRequest(String label) {}

    public record RestoreRequest(String fileName, Boolean confirm) {}

    @GetMapping
    public List<BackupService.BackupFile> list() {
        return backups.list();
    }

    @PostMapping
    public BackupService.BackupResult create(@RequestBody(required = false) CreateRequest body) {
        return backups.createBackup(body == null ? null : body.label());
    }

    /** Validates a backup before the user is asked to confirm the restore. */
    @GetMapping("/{fileName}/inspect")
    public BackupService.RestorePreview inspect(@PathVariable String fileName) {
        return backups.inspect(fileName);
    }

    @PostMapping("/restore")
    public BackupService.BackupResult restore(@RequestBody RestoreRequest body) {
        return backups.restore(body.fileName(), Boolean.TRUE.equals(body.confirm()));
    }

    @GetMapping("/{fileName}/download")
    public ResponseEntity<Resource> download(@PathVariable String fileName) {
        var path = backups.fileFor(fileName);
        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.attachment()
                        .filename(fileName).build().toString())
                .body(new FileSystemResource(path));
    }

    @DeleteMapping("/{fileName}")
    public Map<String, Object> delete(@PathVariable String fileName) {
        backups.deleteBackup(fileName);
        return Map.of("deleted", true);
    }

    @PostMapping("/prune")
    public Map<String, Object> prune() {
        return Map.of("removed", backups.pruneOldAutomaticBackups());
    }
}
