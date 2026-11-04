package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Quotation;
import com.torquebay.workshop.domain.QuotationStatus;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.QuotationService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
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
import org.springframework.http.ResponseEntity;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/quotations")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class QuotationController {

    private final QuotationService quotations;
    private final PdfService pdf;

    public record StatusChange(QuotationStatus status, String note) {}

    @GetMapping
    public List<QuotationService.QuotationSummary> list(
            @RequestParam(required = false) QuotationStatus status) {
        return quotations.list(status);
    }

    @GetMapping("/{id}")
    public QuotationService.QuotationDetail detail(@PathVariable Long id) {
        return quotations.detail(id);
    }

    /** Pre-fills a quotation from the services already on a job card. */
    @GetMapping("/draft-from-job/{jobCardId}")
    public QuotationService.QuotationForm draftFromJob(@PathVariable Long jobCardId,
                                                       @RequestParam Long customerId,
                                                       @RequestParam(required = false) Long vehicleId) {
        return quotations.draftFromJobCard(jobCardId, customerId, vehicleId);
    }

    @PostMapping
    public Quotation create(@RequestBody QuotationService.QuotationForm form) {
        return quotations.create(form);
    }

    @PutMapping("/{id}")
    public Quotation update(@PathVariable Long id,
                            @RequestBody QuotationService.QuotationForm form) {
        return quotations.update(id, form);
    }

    @PostMapping("/{id}/status")
    public Quotation changeStatus(@PathVariable Long id, @RequestBody StatusChange body) {
        return quotations.changeStatus(id, body.status(), body.note());
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        quotations.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/{id}/pdf")
    public ResponseEntity<Resource> quotationPdf(@PathVariable Long id) {
        QuotationService.QuotationDetail d = quotations.detail(id);
        byte[] bytes = pdf.quotation(new PdfService.QuotationDocument(
                d.quotation(), d.customer(), d.vehicle(), d.items()));
        return JobCardController.download(bytes,
                d.quotation().getQuotationNumber() + "-quotation.pdf");
    }

    @PostMapping("/expire-stale")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> expireStale() {
        return Map.of("expired", quotations.expireStale());
    }
}
