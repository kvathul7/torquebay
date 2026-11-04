package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceStatus;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.PaymentMode;
import com.torquebay.workshop.repo.InvoiceRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.PaymentRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

/**
 * Money in.
 *
 * A payment is either applied to an invoice, or is an advance held against a
 * job card / the customer until an invoice exists. Recording or removing one
 * always re-derives the invoice's amountPaid, balanceDue and status, so those
 * three can never disagree with the payment rows.
 */
@Service
@RequiredArgsConstructor
public class PaymentService {

    private final PaymentRepository repo;
    private final InvoiceRepository invoices;
    private final JobCardRepository jobCards;
    private final InvoiceService invoiceService;
    private final CustomerService customers;
    private final DocumentNumberService numbers;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record PaymentForm(
            Long invoiceId, Long customerId, Long jobCardId,
            BigDecimal amount, PaymentMode paymentMode, LocalDate paymentDate,
            String referenceNo, String notes
    ) {}

    public record PaymentReceipt(Payment payment, String customerName,
                                 String invoiceNumber, BigDecimal invoiceBalanceAfter) {}

    @Transactional(readOnly = true)
    public List<Payment> recent() {
        return repo.findTop50ByOrderByIdDesc();
    }

    @Transactional(readOnly = true)
    public List<Payment> forInvoice(Long invoiceId) {
        return repo.findByInvoiceIdOrderByIdAsc(invoiceId);
    }

    @Transactional(readOnly = true)
    public List<Payment> forCustomer(Long customerId) {
        return repo.findByCustomerIdOrderByIdDesc(customerId);
    }

    @Transactional(readOnly = true)
    public List<Payment> between(LocalDate from, LocalDate to) {
        return repo.findByPaymentDateBetweenOrderByPaymentDateAsc(from, to);
    }

    @Transactional(readOnly = true)
    public Payment byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Payment", id));
    }

    /** Records a receipt against an invoice. Refuses to take more than is owed. */
    @Transactional
    public PaymentReceipt record(PaymentForm form) {
        if (!Money.isPositive(form.amount())) {
            throw ApiException.badRequest("Please enter an amount greater than zero.");
        }
        if (form.paymentMode() == null) {
            throw ApiException.badRequest("Please choose how the payment was made.");
        }
        LocalDate date = form.paymentDate() == null ? LocalDate.now() : form.paymentDate();
        if (date.isAfter(LocalDate.now())) {
            throw ApiException.badRequest("A payment cannot be dated in the future.");
        }
        BigDecimal amount = Money.of(form.amount());

        Long customerId = form.customerId();
        Long jobCardId = form.jobCardId();
        Invoice invoice = null;

        if (form.invoiceId() != null) {
            invoice = invoices.findById(form.invoiceId())
                    .orElseThrow(() -> ApiException.notFound("Invoice", form.invoiceId()));
            if (invoice.getStatus() == InvoiceStatus.CANCELLED) {
                throw ApiException.conflict("Invoice " + invoice.getInvoiceNumber()
                        + " is cancelled and cannot take a payment.");
            }
            if (invoice.getStatus() == InvoiceStatus.PAID) {
                throw ApiException.conflict("Invoice " + invoice.getInvoiceNumber()
                        + " is already fully paid.");
            }
            BigDecimal balance = Money.of(invoice.getBalanceDue());
            if (amount.compareTo(balance) > 0) {
                throw ApiException.badRequest("That is more than the outstanding balance. "
                        + "Invoice " + invoice.getInvoiceNumber() + " has "
                        + Money.formatIndian(balance) + " left to pay.");
            }
            customerId = invoice.getCustomerId();
            if (jobCardId == null) {
                jobCardId = invoice.getJobCardId();
            }
        } else {
            // An advance. Derive the customer from the job card when only that was given.
            if (customerId == null && jobCardId != null) {
                final Long lookup = jobCardId;
                JobCard job = jobCards.findById(lookup)
                        .orElseThrow(() -> ApiException.notFound("Job card", lookup));
                customerId = job.getCustomerId();
            }
            if (customerId == null) {
                throw ApiException.badRequest(
                        "An advance payment needs either a customer or a job card.");
            }
        }
        customers.byId(customerId);

        Payment p = new Payment();
        p.setReceiptNumber(numbers.next(DocumentNumberService.RECEIPT));
        p.setInvoiceId(invoice == null ? null : invoice.getId());
        p.setCustomerId(customerId);
        p.setJobCardId(jobCardId);
        p.setAmount(amount);
        p.setPaymentMode(form.paymentMode());
        p.setPaymentDate(date);
        p.setReferenceNo(blankToNull(form.referenceNo()));
        p.setAdvance(invoice == null);
        p.setNotes(blankToNull(form.notes()));
        p.setCreatedBy(currentUser.username());
        p.setCreatedAt(LocalDateTime.now());
        Payment saved = repo.save(p);

        BigDecimal balanceAfter = BigDecimal.ZERO;
        String invoiceNumber = null;
        if (invoice != null) {
            Invoice updated = invoiceService.recalculate(invoice.getId());
            balanceAfter = updated.getBalanceDue();
            invoiceNumber = updated.getInvoiceNumber();
        }

        audit.record("PAYMENT_RECEIVED", "Payment", saved.getId(),
                saved.getReceiptNumber() + " " + Money.formatIndian(amount)
                        + " by " + form.paymentMode()
                        + (invoiceNumber == null ? " as an advance" : " against " + invoiceNumber));

        return new PaymentReceipt(saved, customers.byId(customerId).getName(),
                invoiceNumber, balanceAfter);
    }

    /**
     * Removes a payment. Restricted to ADMIN at the controller, because deleting
     * a receipt rewrites the financial record; the audit row survives.
     */
    @Transactional
    public void delete(Long id, String reason) {
        Payment p = byId(id);
        Long invoiceId = p.getInvoiceId();
        repo.delete(p);
        if (invoiceId != null) {
            invoiceService.recalculate(invoiceId);
        }
        audit.record("PAYMENT_DELETED", "Payment", id,
                p.getReceiptNumber() + " " + Money.formatIndian(p.getAmount())
                        + " removed" + (reason == null || reason.isBlank() ? "" : ": " + reason));
    }

    /** Unapplied advance money sitting on a customer's ledger. */
    @Transactional(readOnly = true)
    public BigDecimal unappliedAdvance(Long customerId) {
        return Money.of(repo.unappliedAdvanceForCustomer(customerId));
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
