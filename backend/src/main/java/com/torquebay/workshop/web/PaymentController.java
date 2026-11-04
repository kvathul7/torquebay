package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.PaymentMode;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.CustomerService;
import com.torquebay.workshop.service.InvoiceService;
import com.torquebay.workshop.service.PaymentService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/payments")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class PaymentController {

    private final PaymentService payments;
    private final InvoiceService invoices;
    private final CustomerService customers;
    private final PdfService pdf;

    public record DeleteRequest(String reason) {}

    @GetMapping
    public List<Payment> list(
            @RequestParam(required = false) Long invoiceId,
            @RequestParam(required = false) Long customerId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        if (invoiceId != null)  return payments.forInvoice(invoiceId);
        if (customerId != null) return payments.forCustomer(customerId);
        if (from != null && to != null) return payments.between(from, to);
        return payments.recent();
    }

    @GetMapping("/{id}")
    public Payment one(@PathVariable Long id) {
        return payments.byId(id);
    }

    /**
     * Records money received. Omit invoiceId to take an advance against a job
     * card or the customer; it is applied automatically when the invoice is raised.
     */
    @PostMapping
    public PaymentService.PaymentReceipt record(@RequestBody PaymentService.PaymentForm form) {
        return payments.record(form);
    }

    /** Only ADMIN may remove a receipt; the audit entry remains either way. */
    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id,
                                      @RequestBody(required = false) DeleteRequest body) {
        payments.delete(id, body == null ? null : body.reason());
        return Map.of("deleted", true);
    }

    @GetMapping("/{id}/receipt")
    public ResponseEntity<Resource> receipt(@PathVariable Long id) {
        Payment payment = payments.byId(id);
        String invoiceNumber = null;
        java.math.BigDecimal balance = null;
        if (payment.getInvoiceId() != null) {
            var inv = invoices.byId(payment.getInvoiceId());
            invoiceNumber = inv.getInvoiceNumber();
            balance = inv.getBalanceDue();
        }
        byte[] bytes = pdf.receipt(payment, customers.byId(payment.getCustomerId()),
                invoiceNumber, balance);
        return JobCardController.download(bytes, payment.getReceiptNumber() + "-receipt.pdf");
    }

    @GetMapping("/modes")
    public List<Map<String, String>> modes() {
        return java.util.Arrays.stream(PaymentMode.values())
                .map(m -> Map.of("value", m.name(), "label", PdfService.pretty(m.name())))
                .toList();
    }
}
