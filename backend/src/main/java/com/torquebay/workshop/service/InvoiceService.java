package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceItem;
import com.torquebay.workshop.domain.InvoiceStatus;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.LineItemType;
import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.Product;
import com.torquebay.workshop.domain.Quotation;
import com.torquebay.workshop.domain.QuotationItem;
import com.torquebay.workshop.domain.QuotationStatus;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.repo.InvoiceItemRepository;
import com.torquebay.workshop.repo.InvoiceRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.PaymentRepository;
import com.torquebay.workshop.repo.ProductRepository;
import com.torquebay.workshop.repo.QuotationItemRepository;
import com.torquebay.workshop.repo.StockMovementRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * Invoicing.
 *
 * Everything in here runs in one transaction per operation, so an invoice that
 * fails validation half way through never leaves stock deducted, a document
 * number burned, or a half-written set of line items behind.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class InvoiceService {

    private final InvoiceRepository repo;
    private final InvoiceItemRepository items;
    private final QuotationItemRepository quotationItems;
    private final PaymentRepository payments;
    private final StockMovementRepository stockMovements;
    private final ProductRepository products;
    private final JobCardRepository jobCards;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final QuotationService quotations;
    private final InventoryService inventory;
    private final SettingService settings;
    private final DocumentNumberService numbers;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record ItemForm(LineItemType itemType, Long productId, Long serviceId,
                           String description, BigDecimal quantity, BigDecimal unitPrice) {}

    public record InvoiceForm(
            Long customerId, Long vehicleId, Long jobCardId, Long quotationId,
            LocalDate invoiceDate, LocalDate dueDate,
            BigDecimal discountAmount, BigDecimal taxPercent,
            String notes, Boolean deductStock, List<ItemForm> items
    ) {}

    public record InvoiceDetail(
            Invoice invoice, Customer customer, Vehicle vehicle, JobCard jobCard,
            List<InvoiceItem> items, List<Payment> payments,
            BigDecimal partsTotal, BigDecimal labourTotal, BigDecimal estimatedProfit,
            boolean editable, boolean cancellable
    ) {}

    public record InvoiceSummary(Invoice invoice, String customerName, String registrationNo,
                                 String jobNumber, int itemCount) {}

    // ------------------------------------------------------------------- reading

    @Transactional(readOnly = true)
    public List<InvoiceSummary> list(String query, InvoiceStatus status) {
        List<Invoice> found;
        if (query != null && !query.isBlank()) {
            found = repo.search(query.trim());
        } else if (status != null) {
            found = repo.findByStatusInOrderByInvoiceDateAsc(List.of(status));
        } else {
            found = repo.findAllByOrderByIdDesc();
        }
        return found.stream().map(this::summarise).toList();
    }

    @Transactional(readOnly = true)
    public List<InvoiceSummary> outstanding() {
        return repo.findByStatusInOrderByInvoiceDateAsc(
                        List.of(InvoiceStatus.UNPAID, InvoiceStatus.PARTIALLY_PAID))
                .stream().map(this::summarise).toList();
    }

    @Transactional(readOnly = true)
    public Invoice byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Invoice", id));
    }

    @Transactional(readOnly = true)
    public InvoiceDetail detail(Long id) {
        Invoice inv = byId(id);
        List<InvoiceItem> lines = items.findByInvoiceIdOrderBySortOrderAscIdAsc(id);

        BigDecimal partsTotal = sumOfType(lines, LineItemType.PART);
        BigDecimal labourTotal = Money.add(sumOfType(lines, LineItemType.SERVICE),
                                           sumOfType(lines, LineItemType.LABOUR));

        // Profit after the cost of the parts sold. Labour has no bought-in cost here.
        BigDecimal profit = Money.subtract(
                Money.subtract(inv.getTotal(), inv.getTaxAmount()), inv.getCostOfParts());

        return new InvoiceDetail(
                inv,
                customers.byId(inv.getCustomerId()),
                inv.getVehicleId() == null ? null : vehicles.byId(inv.getVehicleId()),
                inv.getJobCardId() == null ? null : jobCards.findById(inv.getJobCardId()).orElse(null),
                lines,
                payments.findByInvoiceIdOrderByIdAsc(id),
                partsTotal, labourTotal, profit,
                isEditable(inv),
                inv.getStatus() != InvoiceStatus.CANCELLED);
    }

    // ------------------------------------------------------------------- writing

    @Transactional
    public Invoice create(InvoiceForm form) {
        if (form.customerId() == null) {
            throw ApiException.badRequest("Please choose a customer for this invoice.");
        }
        if (form.items() == null || form.items().isEmpty()) {
            throw ApiException.badRequest("An invoice needs at least one line item.");
        }
        Customer customer = customers.byId(form.customerId());

        if (form.vehicleId() != null) {
            Vehicle v = vehicles.byId(form.vehicleId());
            if (!v.getCustomerId().equals(customer.getId())) {
                throw ApiException.badRequest("That vehicle belongs to a different customer.");
            }
        }
        if (form.jobCardId() != null) {
            JobCard job = jobCards.findById(form.jobCardId())
                    .orElseThrow(() -> ApiException.notFound("Job card", form.jobCardId()));
            if (!job.getCustomerId().equals(customer.getId())) {
                throw ApiException.badRequest("That job card belongs to a different customer.");
            }
            if (!repo.findByJobCardId(job.getId()).isEmpty()) {
                throw ApiException.conflict("Job card " + job.getJobNumber()
                        + " has already been invoiced.");
            }
        }

        Invoice inv = new Invoice();
        inv.setInvoiceNumber(numbers.next(DocumentNumberService.INVOICE));
        inv.setCustomerId(customer.getId());
        inv.setVehicleId(form.vehicleId());
        inv.setJobCardId(form.jobCardId());
        inv.setQuotationId(form.quotationId());
        inv.setStatus(InvoiceStatus.UNPAID);
        inv.setInvoiceDate(form.invoiceDate() == null ? LocalDate.now() : form.invoiceDate());
        inv.setDueDate(form.dueDate());
        inv.setNotes(form.notes() == null || form.notes().isBlank()
                ? settings.get("invoice.terms", null) : form.notes());
        inv.setCreatedBy(currentUser.username());
        inv.setCreatedAt(LocalDateTime.now());
        inv.setAmountPaid(Money.of(BigDecimal.ZERO));
        Invoice saved = repo.save(inv);

        boolean deduct = shouldDeductStock(form);
        buildItems(saved, form, deduct);
        recalculate(saved.getId());

        // An advance already collected against this job card settles the invoice.
        applyExistingAdvances(saved.getId());

        if (form.quotationId() != null) {
            quotations.markConverted(form.quotationId());
        }

        Invoice result = byId(saved.getId());
        audit.record("INVOICE_CREATED", "Invoice", result.getId(),
                result.getInvoiceNumber() + " for " + customer.getName()
                        + " total " + Money.formatIndian(result.getTotal())
                        + (deduct ? " (stock deducted)" : ""));
        return result;
    }

    /** Turns an APPROVED quotation into an invoice, copying every line. */
    @Transactional
    public Invoice createFromQuotation(Long quotationId, Boolean deductStock, LocalDate invoiceDate) {
        Quotation q = quotations.byId(quotationId);
        if (q.getStatus() == QuotationStatus.CONVERTED) {
            throw ApiException.conflict("Quotation " + q.getQuotationNumber()
                    + " has already been converted to an invoice.");
        }
        if (q.getStatus() != QuotationStatus.APPROVED) {
            throw ApiException.conflict("Only an approved quotation can become an invoice. "
                    + q.getQuotationNumber() + " is currently "
                    + q.getStatus().name().toLowerCase() + ".");
        }

        List<ItemForm> lines = new ArrayList<>();
        for (QuotationItem qi : quotationItems.findByQuotationIdOrderBySortOrderAscIdAsc(quotationId)) {
            lines.add(new ItemForm(qi.getItemType(), qi.getProductId(), qi.getServiceId(),
                    qi.getDescription(), qi.getQuantity(), qi.getUnitPrice()));
        }
        if (lines.isEmpty()) {
            throw ApiException.badRequest("That quotation has no line items to invoice.");
        }

        InvoiceForm form = new InvoiceForm(
                q.getCustomerId(), q.getVehicleId(), q.getJobCardId(), quotationId,
                invoiceDate == null ? LocalDate.now() : invoiceDate, null,
                q.getDiscountAmount(), q.getTaxPercent(), q.getNotes(), deductStock, lines);
        return create(form);
    }

    @Transactional
    public Invoice update(Long id, InvoiceForm form) {
        Invoice inv = byId(id);
        if (!isEditable(inv)) {
            throw ApiException.conflict("Invoice " + inv.getInvoiceNumber()
                    + " already has payments against it, so its lines cannot be changed. "
                    + "Cancel it and raise a new one if it is wrong.");
        }
        if (form.items() == null || form.items().isEmpty()) {
            throw ApiException.badRequest("An invoice needs at least one line item.");
        }

        // Put back anything this invoice took out, then take out the new set.
        if (inv.isStockDeducted()) {
            returnInvoiceStock(inv, "Invoice " + inv.getInvoiceNumber() + " edited");
            inv.setStockDeducted(false);
        }
        if (form.invoiceDate() != null) inv.setInvoiceDate(form.invoiceDate());
        if (form.dueDate() != null)     inv.setDueDate(form.dueDate());
        if (form.notes() != null)       inv.setNotes(form.notes());
        inv.setUpdatedAt(LocalDateTime.now());
        repo.save(inv);

        boolean deduct = shouldDeductStock(form);
        buildItems(inv, form, deduct);
        recalculate(id);

        audit.record("INVOICE_UPDATED", "Invoice", id,
                inv.getInvoiceNumber() + " total " + Money.formatIndian(byId(id).getTotal()));
        return byId(id);
    }

    /**
     * Cancels an invoice. Stock it issued is credited back. Payments already
     * taken are deliberately NOT deleted - the money really was received, so
     * they stay on the customer ledger as unapplied advances.
     */
    @Transactional
    public Invoice cancel(Long id, String reason) {
        Invoice inv = byId(id);
        if (inv.getStatus() == InvoiceStatus.CANCELLED) {
            return inv;
        }
        if (inv.isStockDeducted()) {
            returnInvoiceStock(inv, "Invoice " + inv.getInvoiceNumber() + " cancelled");
            inv.setStockDeducted(false);
        }

        // Detach payments so they become unapplied customer credit.
        List<Payment> taken = payments.findByInvoiceIdOrderByIdAsc(id);
        for (Payment p : taken) {
            p.setInvoiceId(null);
            p.setAdvance(true);
            p.setNotes((p.getNotes() == null ? "" : p.getNotes() + " | ")
                    + "Released from cancelled invoice " + inv.getInvoiceNumber());
            payments.save(p);
        }

        inv.setStatus(InvoiceStatus.CANCELLED);
        // Money.of keeps these at scale 2 like every other rupee column.
        inv.setAmountPaid(Money.of(BigDecimal.ZERO));
        inv.setBalanceDue(Money.of(BigDecimal.ZERO));
        inv.setUpdatedAt(LocalDateTime.now());
        Invoice saved = repo.save(inv);

        audit.record("INVOICE_CANCELLED", "Invoice", id,
                inv.getInvoiceNumber() + " cancelled"
                        + (reason == null || reason.isBlank() ? "" : ": " + reason)
                        + (taken.isEmpty() ? "" : " - " + taken.size()
                                + " payment(s) released as customer credit"));
        return saved;
    }

    /**
     * Recomputes amountPaid, balanceDue and status from the payment rows.
     * Called after every payment change so the three can never drift apart.
     */
    @Transactional
    public Invoice recalculate(Long id) {
        Invoice inv = byId(id);
        List<InvoiceItem> lines = items.findByInvoiceIdOrderBySortOrderAscIdAsc(id);

        DocumentTotals totals = DocumentTotals.compute(
                lines.stream().map(InvoiceItem::getLineTotal).toList(),
                inv.getDiscountAmount(), inv.getTaxPercent());

        inv.setSubtotal(totals.subtotal());
        inv.setDiscountAmount(totals.discountAmount());
        inv.setTaxPercent(totals.taxPercent());
        inv.setTaxAmount(totals.taxAmount());
        inv.setTotal(totals.total());

        if (inv.getStatus() != InvoiceStatus.CANCELLED) {
            BigDecimal paid = Money.of(payments.totalForInvoice(id));
            inv.setAmountPaid(paid);
            inv.setBalanceDue(Money.max(BigDecimal.ZERO, Money.subtract(inv.getTotal(), paid)));
            inv.setStatus(deriveStatus(inv.getTotal(), paid));
        }
        inv.setUpdatedAt(LocalDateTime.now());
        return repo.save(inv);
    }

    static InvoiceStatus deriveStatus(BigDecimal total, BigDecimal paid) {
        if (Money.nz(paid).compareTo(Money.nz(total)) >= 0 && Money.isPositive(total)) {
            return InvoiceStatus.PAID;
        }
        if (Money.isPositive(paid)) {
            return InvoiceStatus.PARTIALLY_PAID;
        }
        return InvoiceStatus.UNPAID;
    }

    @Transactional
    public void delete(Long id) {
        Invoice inv = byId(id);
        if (!payments.findByInvoiceIdOrderByIdAsc(id).isEmpty()) {
            throw ApiException.conflict(
                    "This invoice has payments against it. Cancel it instead of deleting it.");
        }
        if (inv.isStockDeducted()) {
            returnInvoiceStock(inv, "Invoice " + inv.getInvoiceNumber() + " deleted");
        }
        items.deleteByInvoiceId(id);
        repo.delete(inv);
        audit.record("INVOICE_DELETED", "Invoice", id,
                inv.getInvoiceNumber() + " (" + Money.formatIndian(inv.getTotal()) + ")");
    }

    // ------------------------------------------------------------------ internals

    /**
     * Default: deduct stock, because most invoices are the moment parts leave
     * the shelf. Exception: an invoice raised against a job card that already
     * had parts issued on the floor, which would otherwise double-count.
     */
    private boolean shouldDeductStock(InvoiceForm form) {
        if (form.deductStock() != null) {
            return form.deductStock();
        }
        if (form.jobCardId() == null) {
            return true;
        }
        boolean alreadyIssued = !stockMovements
                .findByJobCardIdOrderByIdAsc(form.jobCardId()).isEmpty();
        return !alreadyIssued;
    }

    private void buildItems(Invoice inv, InvoiceForm form, boolean deductStock) {
        items.deleteByInvoiceId(inv.getId());

        BigDecimal costOfParts = BigDecimal.ZERO;
        int sort = 0;
        for (ItemForm f : form.items()) {
            var resolved = resolve(f);

            InvoiceItem item = new InvoiceItem();
            item.setInvoiceId(inv.getId());
            item.setItemType(resolved.type());
            item.setProductId(f.productId());
            item.setServiceId(f.serviceId());
            item.setDescription(resolved.description());
            item.setQuantity(Money.qtyOrOne(f.quantity()));
            item.setUnitPrice(Money.of(resolved.unitPrice()));
            item.setLineTotal(Money.lineTotal(f.quantity(), resolved.unitPrice()));
            item.setSortOrder(sort++);
            items.save(item);

            // Parts: take them out of stock and remember what they cost us.
            if (f.productId() != null) {
                Product p = products.findById(f.productId())
                        .orElseThrow(() -> ApiException.notFound("Product", f.productId()));
                BigDecimal qty = Money.qtyOrOne(f.quantity());
                costOfParts = Money.add(costOfParts, Money.lineTotal(qty, p.getPurchasePrice()));
                if (deductStock) {
                    inventory.move(p.getId(),
                            com.torquebay.workshop.domain.StockMovementType.CONSUMPTION,
                            qty, p.getPurchasePrice(), inv.getJobCardId(), null,
                            "Sold on invoice " + inv.getInvoiceNumber());
                }
            }
        }

        inv.setCostOfParts(Money.of(costOfParts));
        inv.setStockDeducted(deductStock && costOfParts.signum() != 0);
        inv.setDiscountAmount(Money.of(form.discountAmount()));
        inv.setTaxPercent(form.taxPercent() == null
                ? settings.defaultTaxPercent() : Money.nz(form.taxPercent()));
        repo.save(inv);
    }

    /** Credits back exactly the PART quantities this invoice issued. */
    private void returnInvoiceStock(Invoice inv, String reason) {
        for (InvoiceItem item : items.findByInvoiceIdOrderBySortOrderAscIdAsc(inv.getId())) {
            if (item.getProductId() == null) {
                continue;
            }
            Product p = products.findById(item.getProductId()).orElse(null);
            if (p == null) {
                log.warn("Cannot return stock for deleted product {} on invoice {}",
                        item.getProductId(), inv.getInvoiceNumber());
                continue;
            }
            inventory.move(p.getId(), com.torquebay.workshop.domain.StockMovementType.RETURN,
                    Money.qtyOrOne(item.getQuantity()), p.getPurchasePrice(),
                    inv.getJobCardId(), null, reason);
        }
    }

    /** Money already taken as an advance on this job card is applied to the new invoice. */
    private void applyExistingAdvances(Long invoiceId) {
        Invoice inv = byId(invoiceId);
        if (inv.getJobCardId() == null) {
            return;
        }
        List<Payment> advances = payments.findByJobCardIdOrderByIdAsc(inv.getJobCardId()).stream()
                .filter(p -> p.getInvoiceId() == null)
                .toList();
        if (advances.isEmpty()) {
            return;
        }
        for (Payment p : advances) {
            p.setInvoiceId(invoiceId);
            payments.save(p);
        }
        recalculate(invoiceId);
        audit.record("ADVANCE_APPLIED", "Invoice", invoiceId,
                advances.size() + " advance payment(s) applied to " + inv.getInvoiceNumber());
    }

    record Resolved(LineItemType type, String description, BigDecimal unitPrice) {}

    private Resolved resolve(ItemForm f) {
        LineItemType type = f.itemType();
        String description = f.description();
        BigDecimal unitPrice = f.unitPrice();

        if (f.productId() != null) {
            Product p = products.findById(f.productId())
                    .orElseThrow(() -> ApiException.notFound("Product", f.productId()));
            if (type == null) type = LineItemType.PART;
            if (description == null || description.isBlank()) description = p.getName();
            if (unitPrice == null) unitPrice = p.getSellingPrice();
        }
        if (type == null) {
            type = f.serviceId() != null ? LineItemType.SERVICE : LineItemType.OTHER;
        }
        if (description == null || description.isBlank()) {
            throw ApiException.badRequest("Every invoice line needs a description.");
        }
        if (Money.isNegative(unitPrice)) {
            throw ApiException.badRequest("A unit price cannot be negative.");
        }
        if (f.quantity() != null && Money.isNegative(f.quantity())) {
            throw ApiException.badRequest("A quantity cannot be negative.");
        }
        return new Resolved(type, description.trim(), Money.of(unitPrice));
    }

    /** Lines may only be changed while nothing has been paid and it is not cancelled. */
    private boolean isEditable(Invoice inv) {
        return inv.getStatus() != InvoiceStatus.CANCELLED && !Money.isPositive(inv.getAmountPaid());
    }

    private static BigDecimal sumOfType(List<InvoiceItem> lines, LineItemType type) {
        return Money.of(lines.stream()
                .filter(i -> i.getItemType() == type)
                .map(InvoiceItem::getLineTotal)
                .reduce(BigDecimal.ZERO, BigDecimal::add));
    }

    private InvoiceSummary summarise(Invoice inv) {
        return new InvoiceSummary(inv,
                customers.byId(inv.getCustomerId()).getName(),
                inv.getVehicleId() == null ? "" : vehicles.byId(inv.getVehicleId()).getRegistrationNo(),
                inv.getJobCardId() == null ? ""
                        : jobCards.findById(inv.getJobCardId()).map(JobCard::getJobNumber).orElse(""),
                items.findByInvoiceIdOrderBySortOrderAscIdAsc(inv.getId()).size());
    }
}
