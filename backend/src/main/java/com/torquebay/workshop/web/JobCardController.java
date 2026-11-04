package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobPhoto;
import com.torquebay.workshop.domain.JobStatus;
import com.torquebay.workshop.domain.PhotoType;
import com.torquebay.workshop.domain.StockMovement;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.CustomerService;
import com.torquebay.workshop.service.JobCardService;
import com.torquebay.workshop.service.JobPhotoService;
import com.torquebay.workshop.service.VehicleService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.ByteArrayResource;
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
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/job-cards")
@RequiredArgsConstructor
public class JobCardController {

    private final JobCardService jobCards;
    private final JobPhotoService photos;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final PdfService pdf;

    public record StatusChange(JobStatus status, String note) {}

    public record ApprovalRequest(Boolean approved, String note) {}

    public record ProgressRequest(Integer progressPercent) {}

    /** STAFF see only jobs assigned to them; the service applies that filter. */
    @GetMapping
    public List<JobCardService.JobCardSummary> list(@RequestParam(required = false) String q,
                                                    @RequestParam(required = false) JobStatus status) {
        return jobCards.list(q, status);
    }

    /** Active jobs for the workshop board. */
    @GetMapping("/board")
    public List<JobCardService.JobCardSummary> board() {
        return jobCards.board();
    }

    @GetMapping("/delayed")
    public List<JobCardService.JobCardSummary> delayed() {
        return jobCards.delayed();
    }

    @GetMapping("/{id}")
    public JobCardService.JobCardDetail detail(@PathVariable Long id) {
        return jobCards.detail(id);
    }

    @PostMapping
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard create(@RequestBody JobCardService.JobCardForm form) {
        return jobCards.create(form);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard update(@PathVariable Long id, @RequestBody JobCardService.JobCardForm form) {
        return jobCards.update(id, form);
    }

    /** Status moves are open to STAFF: updating their own work is the point. */
    @PostMapping("/{id}/status")
    public JobCard changeStatus(@PathVariable Long id, @RequestBody StatusChange body) {
        return jobCards.changeStatus(id, body.status(), body.note());
    }

    @PostMapping("/{id}/progress")
    public JobCard progress(@PathVariable Long id, @RequestBody ProgressRequest body) {
        return jobCards.setProgress(id, body.progressPercent() == null ? 0 : body.progressPercent());
    }

    @PostMapping("/{id}/approval")
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard approval(@PathVariable Long id, @RequestBody ApprovalRequest body) {
        return jobCards.recordApproval(id, Boolean.TRUE.equals(body.approved()), body.note());
    }

    @PostMapping("/{id}/consume-part")
    public StockMovement consumePart(@PathVariable Long id,
                                     @RequestBody JobCardService.PartConsumptionForm form) {
        return jobCards.consumePart(id, form);
    }

    @PostMapping("/{id}/return-part")
    @PreAuthorize("hasRole('MANAGER')")
    public StockMovement returnPart(@PathVariable Long id,
                                    @RequestBody JobCardService.PartConsumptionForm form) {
        return jobCards.returnPart(id, form);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        jobCards.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/statuses")
    public List<Map<String, String>> statuses() {
        return java.util.Arrays.stream(JobStatus.values())
                .map(s -> Map.of("value", s.name(), "label", PdfService.pretty(s.name())))
                .toList();
    }

    // ------------------------------------------------------------------- photos

    @GetMapping("/{id}/photos")
    public List<JobPhoto> listPhotos(@PathVariable Long id) {
        return photos.forJob(id);
    }

    @PostMapping("/{id}/photos")
    public JobPhoto upload(@PathVariable Long id,
                           @RequestParam PhotoType type,
                           @RequestParam("file") MultipartFile file,
                           @RequestParam(required = false) String caption) {
        return photos.upload(id, type, file, caption);
    }

    @GetMapping("/photos/{photoId}/file")
    public ResponseEntity<Resource> photoFile(@PathVariable Long photoId) {
        JobPhoto photo = photos.byId(photoId);
        FileSystemResource resource = new FileSystemResource(photos.fileFor(photoId));
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType(
                        photo.getContentType() == null ? "application/octet-stream"
                                                       : photo.getContentType()))
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.inline()
                        .filename(photo.getOriginalName() == null ? "photo" : photo.getOriginalName())
                        .build().toString())
                .body(resource);
    }

    @DeleteMapping("/photos/{photoId}")
    @PreAuthorize("hasRole('MANAGER')")
    public Map<String, Object> deletePhoto(@PathVariable Long photoId) {
        photos.delete(photoId);
        return Map.of("deleted", true);
    }

    // ---------------------------------------------------------------------- pdf

    /** Printable job card for the customer to sign. */
    @GetMapping("/{id}/pdf")
    public ResponseEntity<Resource> jobCardPdf(@PathVariable Long id) {
        JobCardService.JobCardDetail detail = jobCards.detail(id);
        byte[] bytes = pdf.jobCard(new PdfService.JobCardDocument(
                detail.jobCard(),
                detail.customer(),
                detail.vehicle(),
                detail.services(),
                detail.assignedEmployees().stream()
                        .map(JobCardService.AssignedEmployee::employeeName).toList()));
        return download(bytes, detail.jobCard().getJobNumber() + "-job-card.pdf");
    }

    static ResponseEntity<Resource> download(byte[] bytes, String filename) {
        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_PDF)
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.inline()
                        .filename(filename).build().toString())
                .contentLength(bytes.length)
                .body(new ByteArrayResource(bytes));
    }
}
