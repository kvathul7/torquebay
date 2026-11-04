package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.domain.JobCardServiceLine;
import com.torquebay.workshop.domain.LineItemType;
import com.torquebay.workshop.domain.Quotation;
import com.torquebay.workshop.domain.QuotationItem;
import com.torquebay.workshop.domain.QuotationStatus;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.repo.JobCardServiceLineRepository;
import com.torquebay.workshop.repo.ProductRepository;
import com.torquebay.workshop.repo.QuotationItemRepository;
import com.torquebay.workshop.repo.QuotationRepository;
import com.torquebay.workshop.repo.ServiceCatalogItemRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Service
@RequiredArgsConstructor
public class QuotationService {

    private final QuotationRepository repo;
    private final QuotationItemRepository items;
    private final JobCardServiceLineRepository jobLines;
    private final ServiceCatalogItemRepository catalogue;
    private final ProductRepository products;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final SettingService settings;
    private final DocumentNumberService numbers;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record ItemForm(LineItemType itemType, Long productId, Long serviceId,
                           String description, BigDecimal quantity, BigDecimal unitPrice) {}

    public record QuotationForm(
            Long customerId, Long vehicleId, Long jobCardId,
            LocalDate quoteDate, LocalDate validUntil,
            BigDecimal discountAmount, BigDecimal taxPercent,
            String notes, String terms, List<ItemForm> items
    ) {}

    public record QuotationDetail(
            Quotation quotation, Customer customer, Vehicle vehicle,
            List<QuotationItem> items, boolean editable, boolean convertible
    ) {}

    public record QuotationSummary(Quotation quotation, String customerName,
                                   String registrationNo, int itemCount) {}

    // ------------------------------------------------------------------- reading

    @Transactional(readOnly = true)
    public List<QuotationSummary> list(QuotationStatus status) {
        List<Quotation> found = status == null
                ? repo.findAllByOrderByIdDesc()
                : repo.findByStatusOrderByIdDesc(status);
        return found.stream().map(this::summarise).toList();
    }

    @Transactional(readOnly = true)
    public Quotation byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Quotation", id));
    }

    @Transactional(readOnly = true)
    public QuotationDetail detail(Long id) {
        Quotation q = byId(id);
        return new QuotationDetail(
                q,
                customers.byId(q.getCustomerId()),
                q.getVehicleId() == null ? null : vehicles.byId(q.getVehicleId()),
                items.findByQuotationIdOrderBySortOrderAscIdAsc(id),
                isEditable(q),
                q.getStatus() == QuotationStatus.APPROVED);
    }

    /** Pre-fills a quotation from a job card's requested services. */
    @Transactional(readOnly = true)
    public QuotationForm draftFromJobCard(Long jobCardId, Long customerId, Long vehicleId) {
        List<ItemForm> lines = new ArrayList<>();
        for (JobCardServiceLine l : jobLines.findByJobCardIdOrderByIdAsc(jobCardId)) {
            lines.add(new ItemForm(LineItemType.SERVICE, null, l.getServiceId(),
                    l.getDescription(), l.getQuantity(), l.getUnitPrice()));
        }
        int validDays = settings.getInt("quotation.validDays", 15);
        return new QuotationForm(customerId, vehicleId, jobCardId,
                LocalDate.now(), LocalDate.now().plusDays(validDays),
                BigDecimal.ZERO, settings.defaultTaxPercent(),
                null, settings.get("quotation.terms", ""), lines);
    }

    // ------------------------------------------------------------------- writing

    @Transactional
    public Quotation create(QuotationForm form) {
        Customer customer = customers.byId(requireCustomer(form.customerId()));
        if (form.items() == null || form.items().isEmpty()) {
            throw ApiException.badRequest("A quotation needs at least one line item.");
        }
        if (form.vehicleId() != null) {
            Vehicle v = vehicles.byId(form.vehicleId());
            if (!v.getCustomerId().equals(customer.getId())) {
                throw ApiException.badRequest("That vehicle belongs to a different customer.");
            }
        }

        Quotation q = new Quotation();
        q.setQuotationNumber(numbers.next(DocumentNumberService.QUOTATION));
        q.setCustomerId(customer.getId());
        q.setVehicleId(form.vehicleId());
        q.setJobCardId(form.jobCardId());
        q.setStatus(QuotationStatus.DRAFT);
        q.setQuoteDate(form.quoteDate() == null ? LocalDate.now() : form.quoteDate());
        q.setValidUntil(form.validUntil() == null
                ? q.getQuoteDate().plusDays(settings.getInt("quotation.validDays", 15))
                : form.validUntil());
        q.setNotes(form.notes());
        q.setTerms(form.terms() == null || form.terms().isBlank()
                ? settings.get("quotation.terms", "") : form.terms());
        q.setCreatedBy(currentUser.username());
        q.setCreatedAt(LocalDateTime.now());
        Quotation saved = repo.save(q);

        rebuildItemsAndTotals(saved, form);
        audit.record("QUOTATION_CREATED", "Quotation", saved.getId(),
                saved.getQuotationNumber() + " for " + customer.getName()
                        + " total " + Money.formatIndian(saved.getTotal()));
        return byId(saved.getId());
    }

    @Transactional
    public Quotation update(Long id, QuotationForm form) {
        Quotation q = byId(id);
        if (!isEditable(q)) {
            throw ApiException.conflict("Quotation " + q.getQuotationNumber() + " is "
                    + q.getStatus().name().toLowerCase() + " and can no longer be edited.");
        }
        if (form.items() == null || form.items().isEmpty()) {
            throw ApiException.badRequest("A quotation needs at least one line item.");
        }
        if (form.quoteDate() != null)  q.setQuoteDate(form.quoteDate());
        if (form.validUntil() != null) q.setValidUntil(form.validUntil());
        if (form.notes() != null)      q.setNotes(form.notes());
        if (form.terms() != null)      q.setTerms(form.terms());
        if (form.vehicleId() != null)  q.setVehicleId(form.vehicleId());
        q.setUpdatedAt(LocalDateTime.now());

        rebuildItemsAndTotals(q, form);
        audit.record("QUOTATION_UPDATED", "Quotation", id,
                q.getQuotationNumber() + " total " + Money.formatIndian(q.getTotal()));
        return byId(id);
    }

    @Transactional
    public Quotation changeStatus(Long id, QuotationStatus target, String note) {
        Quotation q = byId(id);
        if (q.getStatus() == QuotationStatus.CONVERTED) {
            throw ApiException.conflict("Quotation " + q.getQuotationNumber()
                    + " has already been converted to an invoice.");
        }
        if (target == QuotationStatus.CONVERTED) {
            throw ApiException.badRequest(
                    "Use 'Convert to invoice' - a quotation cannot be marked converted by hand.");
        }
        q.setStatus(target);
        q.setUpdatedAt(LocalDateTime.now());
        Quotation saved = repo.save(q);
        audit.record("QUOTATION_" + target.name(), "Quotation", id,
                q.getQuotationNumber() + (note == null || note.isBlank() ? "" : ": " + note));
        return saved;
    }

    /** Called by InvoiceService once the invoice row exists. */
    @Transactional
    public void markConverted(Long id) {
        Quotation q = byId(id);
        q.setStatus(QuotationStatus.CONVERTED);
        q.setUpdatedAt(LocalDateTime.now());
        repo.save(q);
    }

    @Transactional
    public void delete(Long id) {
        Quotation q = byId(id);
        if (q.getStatus() == QuotationStatus.CONVERTED) {
            throw ApiException.conflict(
                    "This quotation became an invoice and must be kept for your records.");
        }
        items.deleteByQuotationId(id);
        repo.delete(q);
        audit.record("QUOTATION_DELETED", "Quotation", id, q.getQuotationNumber());
    }

    /** Nightly sweep: anything past its validity that nobody acted on becomes EXPIRED. */
    @Transactional
    public int expireStale() {
        List<Quotation> stale = new ArrayList<>();
        stale.addAll(repo.findByStatusAndValidUntilLessThan(QuotationStatus.DRAFT, LocalDate.now()));
        stale.addAll(repo.findByStatusAndValidUntilLessThan(QuotationStatus.SENT, LocalDate.now()));
        for (Quotation q : stale) {
            q.setStatus(QuotationStatus.EXPIRED);
            repo.save(q);
        }
        return stale.size();
    }

    // ------------------------------------------------------------------ internals

    private boolean isEditable(Quotation q) {
        return q.getStatus() == QuotationStatus.DRAFT || q.getStatus() == QuotationStatus.SENT;
    }

    private void rebuildItemsAndTotals(Quotation q, QuotationForm form) {
        items.deleteByQuotationId(q.getId());

        List<BigDecimal> lineTotals = new ArrayList<>();
        int sort = 0;
        for (ItemForm f : form.items()) {
            ResolvedLine line = resolveLine(f);
            QuotationItem item = new QuotationItem();
            item.setQuotationId(q.getId());
            item.setItemType(line.type());
            item.setProductId(f.productId());
            item.setServiceId(f.serviceId());
            item.setDescription(line.description());
            item.setQuantity(Money.qtyOrOne(f.quantity()));
            item.setUnitPrice(Money.of(line.unitPrice()));
            item.setLineTotal(Money.lineTotal(f.quantity(), line.unitPrice()));
            item.setSortOrder(sort++);
            items.save(item);
            lineTotals.add(item.getLineTotal());
        }

        DocumentTotals totals = DocumentTotals.compute(
                lineTotals, form.discountAmount(),
                form.taxPercent() == null ? settings.defaultTaxPercent() : form.taxPercent());

        q.setSubtotal(totals.subtotal());
        q.setDiscountAmount(totals.discountAmount());
        q.setTaxPercent(totals.taxPercent());
        q.setTaxAmount(totals.taxAmount());
        q.setTotal(totals.total());
        repo.save(q);
    }

    record ResolvedLine(LineItemType type, String description, BigDecimal unitPrice) {}

    /**
     * Fills in a line's description and price from the service or product
     * catalogue when the UI only sent an id.
     */
    ResolvedLine resolveLine(ItemForm f) {
        LineItemType type = f.itemType();
        String description = f.description();
        BigDecimal unitPrice = f.unitPrice();

        if (f.serviceId() != null) {
            var cat = catalogue.findById(f.serviceId())
                    .orElseThrow(() -> ApiException.notFound("Service", f.serviceId()));
            if (type == null) type = LineItemType.SERVICE;
            if (description == null || description.isBlank()) description = cat.getName();
            if (unitPrice == null) unitPrice = cat.getDefaultPrice();
        } else if (f.productId() != null) {
            var product = products.findById(f.productId())
                    .orElseThrow(() -> ApiException.notFound("Product", f.productId()));
            if (type == null) type = LineItemType.PART;
            if (description == null || description.isBlank()) description = product.getName();
            if (unitPrice == null) unitPrice = product.getSellingPrice();
        }

        if (type == null) {
            type = LineItemType.OTHER;
        }
        if (description == null || description.isBlank()) {
            throw ApiException.badRequest("Every line needs a description.");
        }
        if (Money.isNegative(unitPrice)) {
            throw ApiException.badRequest("A unit price cannot be negative.");
        }
        if (f.quantity() != null && Money.isNegative(f.quantity())) {
            throw ApiException.badRequest("A quantity cannot be negative.");
        }
        return new ResolvedLine(type, description.trim(), Money.of(unitPrice));
    }

    private Long requireCustomer(Long id) {
        if (id == null) {
            throw ApiException.badRequest("Please choose a customer for this quotation.");
        }
        return id;
    }

    private QuotationSummary summarise(Quotation q) {
        return new QuotationSummary(q,
                customers.byId(q.getCustomerId()).getName(),
                q.getVehicleId() == null ? "" : vehicles.byId(q.getVehicleId()).getRegistrationNo(),
                items.findByQuotationIdOrderBySortOrderAscIdAsc(q.getId()).size());
    }
}
