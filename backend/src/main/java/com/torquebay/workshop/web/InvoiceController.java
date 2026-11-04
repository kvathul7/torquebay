package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceStatus;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.InvoiceService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.format.annotation.DateTimeFormat;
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

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/invoices")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class InvoiceController {

    private final InvoiceService invoices;
    private final PdfService pdf;

    public record ConvertRequest(Boolean deductStock,
                                 @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate invoiceDate) {}

    public record CancelRequest(String reason) {}

    @GetMapping
    public List<InvoiceService.InvoiceSummary> list(@RequestParam(required = false) String q,
                                                    @RequestParam(required = false) InvoiceStatus status) {
        return invoices.list(q, status);
    }

    @GetMapping("/outstanding")
    public List<InvoiceService.InvoiceSummary> outstanding() {
        return invoices.outstanding();
    }

    @GetMapping("/{id}")
    public InvoiceService.InvoiceDetail detail(@PathVariable Long id) {
        return invoices.detail(id);
    }

    @PostMapping
    public Invoice create(@RequestBody InvoiceService.InvoiceForm form) {
        return invoices.create(form);
    }

    /** Turns an approved quotation into an invoice, copying every line. */
    @PostMapping("/from-quotation/{quotationId}")
    public Invoice fromQuotation(@PathVariable Long quotationId,
                                 @RequestBody(required = false) ConvertRequest body) {
        return invoices.createFromQuotation(quotationId,
                body == null ? null : body.deductStock(),
                body == null ? null : body.invoiceDate());
    }

    @PutMapping("/{id}")
    public Invoice update(@PathVariable Long id, @RequestBody InvoiceService.InvoiceForm form) {
        return invoices.update(id, form);
    }

    /** Cancelling returns any stock this invoice issued and releases its payments. */
    @PostMapping("/{id}/cancel")
    public Invoice cancel(@PathVariable Long id, @RequestBody(required = false) CancelRequest body) {
        return invoices.cancel(id, body == null ? null : body.reason());
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        invoices.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/{id}/pdf")
    public ResponseEntity<Resource> invoicePdf(@PathVariable Long id) {
        InvoiceService.InvoiceDetail d = invoices.detail(id);
        byte[] bytes = pdf.invoice(new PdfService.InvoiceDocument(
                d.invoice(), d.customer(), d.vehicle(), d.jobCard(), d.items(), d.payments()));
        return JobCardController.download(bytes, d.invoice().getInvoiceNumber() + "-invoice.pdf");
    }
}
