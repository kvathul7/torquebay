package com.torquebay.workshop.service;

import com.torquebay.workshop.config.StoragePaths;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobPhoto;
import com.torquebay.workshop.domain.PhotoType;
import com.torquebay.workshop.repo.JobPhotoRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;
import org.springframework.web.multipart.MultipartFile;

import java.io.IOException;
import java.io.UncheckedIOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Locale;
import java.util.Set;
import java.util.UUID;

/**
 * Stores before/after photographs and customer documents.
 *
 * Bytes live under {@code <data-dir>/uploads/<year>/<month>/} - outside the
 * installation folder, so an application update or uninstall never touches
 * them. Only the relative path is kept in the database.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class JobPhotoService {

    private static final Set<String> ALLOWED_EXTENSIONS =
            Set.of("jpg", "jpeg", "png", "webp", "gif", "bmp", "pdf");
    private static final Set<String> ALLOWED_CONTENT_TYPES =
            Set.of("image/jpeg", "image/png", "image/webp", "image/gif", "image/bmp",
                   "application/pdf");

    private final JobPhotoRepository repo;
    private final StoragePaths paths;
    private final JobCardService jobCards;
    private final AuditService audit;

    public record StoredFile(JobPhoto photo, String url) {}

    @Transactional
    public JobPhoto upload(Long jobCardId, PhotoType type, MultipartFile file, String caption) {
        JobCard job = jobCards.byId(jobCardId);   // also enforces STAFF assignment rules

        if (file == null || file.isEmpty()) {
            throw ApiException.badRequest("Please choose a file to upload.");
        }
        String original = file.getOriginalFilename() == null ? "upload" : file.getOriginalFilename();
        String extension = extensionOf(original);
        if (!ALLOWED_EXTENSIONS.contains(extension)) {
            throw ApiException.badRequest(
                    "Only images (JPG, PNG, WEBP, GIF, BMP) and PDF documents can be attached.");
        }
        String contentType = file.getContentType() == null ? "application/octet-stream"
                                                           : file.getContentType().toLowerCase(Locale.ROOT);
        if (!ALLOWED_CONTENT_TYPES.contains(contentType) && !contentType.startsWith("image/")) {
            throw ApiException.badRequest("That file type cannot be attached.");
        }

        LocalDateTime now = LocalDateTime.now();
        Path bucket = paths.uploadBucket(now.getYear(), now.getMonthValue());
        String stored = job.getJobNumber() + "-" + type.name().toLowerCase(Locale.ROOT)
                + "-" + UUID.randomUUID().toString().substring(0, 8) + "." + extension;
        Path target = bucket.resolve(stored);

        try {
            Files.copy(file.getInputStream(), target, StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException e) {
            throw new UncheckedIOException("Could not save " + original, e);
        }

        // Relative to the uploads root so the data folder stays movable.
        String relative = paths.uploads().relativize(target).toString().replace('\\', '/');

        JobPhoto photo = new JobPhoto();
        photo.setJobCardId(jobCardId);
        photo.setPhotoType(type);
        photo.setFileName(relative);
        photo.setOriginalName(original);
        photo.setContentType(contentType);
        photo.setSizeBytes(file.getSize());
        photo.setCaption(caption == null || caption.isBlank() ? null : caption.trim());
        photo.setCreatedAt(now);
        JobPhoto saved = repo.save(photo);

        audit.record("PHOTO_UPLOADED", "JobCard", jobCardId,
                type + " photo " + original + " (" + file.getSize() / 1024 + " KB)");
        return saved;
    }

    @Transactional(readOnly = true)
    public List<JobPhoto> forJob(Long jobCardId) {
        jobCards.byId(jobCardId);
        return repo.findByJobCardIdOrderByIdAsc(jobCardId);
    }

    @Transactional(readOnly = true)
    public JobPhoto byId(Long id) {
        JobPhoto p = repo.findById(id).orElseThrow(() -> ApiException.notFound("Photo", id));
        jobCards.byId(p.getJobCardId());
        return p;
    }

    @Transactional(readOnly = true)
    public Path fileFor(Long id) {
        JobPhoto p = byId(id);
        Path file = paths.resolveUpload(p.getFileName());
        if (!Files.isReadable(file)) {
            throw ApiException.notFound("Photo file", p.getFileName());
        }
        return file;
    }

    /** The gallery feed used by the marketing module. */
    @Transactional(readOnly = true)
    public List<JobPhoto> gallery(PhotoType type) {
        return repo.findTop60ByPhotoTypeOrderByIdDesc(type == null ? PhotoType.AFTER : type);
    }

    @Transactional
    public void delete(Long id) {
        JobPhoto p = byId(id);
        repo.delete(p);
        try {
            Files.deleteIfExists(paths.resolveUpload(p.getFileName()));
        } catch (IOException | IllegalArgumentException e) {
            // The database row is the record of truth; a stray file is harmless.
            log.warn("Removed photo row {} but could not delete {}: {}", id, p.getFileName(), e.getMessage());
        }
        audit.record("PHOTO_DELETED", "JobCard", p.getJobCardId(), p.getOriginalName());
    }

    private static String extensionOf(String filename) {
        int dot = filename.lastIndexOf('.');
        return dot < 0 ? "" : filename.substring(dot + 1).toLowerCase(Locale.ROOT);
    }
}
