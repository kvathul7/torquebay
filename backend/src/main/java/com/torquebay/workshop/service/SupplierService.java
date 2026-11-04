package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.PaymentMode;
import com.torquebay.workshop.domain.Product;
import com.torquebay.workshop.domain.Purchase;
import com.torquebay.workshop.domain.PurchaseItem;
import com.torquebay.workshop.domain.StockMovementType;
import com.torquebay.workshop.domain.Supplier;
import com.torquebay.workshop.domain.SupplierPayment;
import com.torquebay.workshop.repo.ProductRepository;
import com.torquebay.workshop.repo.PurchaseItemRepository;
import com.torquebay.workshop.repo.PurchaseRepository;
import com.torquebay.workshop.repo.SupplierPaymentRepository;
import com.torquebay.workshop.repo.SupplierRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

/**
 * Suppliers, purchases and money out.
 *
 * Receiving a purchase is the only way stock enters the shop other than an
 * opening balance, and it happens in the same transaction that writes the
 * purchase, so a failed purchase never leaves phantom stock behind.
 */
@Service
@RequiredArgsConstructor
public class SupplierService {

    private final SupplierRepository repo;
    private final PurchaseRepository purchases;
    private final PurchaseItemRepository purchaseItems;
    private final SupplierPaymentRepository supplierPayments;
    private final ProductRepository products;
    private final InventoryService inventory;
    private final DocumentNumberService numbers;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record SupplierForm(String name, String contactPerson, String phone, String email,
                               String address, String gstNo, String notes, Boolean active) {}

    public record PurchaseItemForm(Long productId, String description,
                                   BigDecimal quantity, BigDecimal unitPrice) {}

    public record PurchaseForm(Long supplierId, LocalDate purchaseDate, String supplierBillNo,
                               BigDecimal taxAmount, BigDecimal amountPaid, String notes,
                               Boolean receiveIntoStock, List<PurchaseItemForm> items) {}

    public record SupplierPaymentForm(Long supplierId, Long purchaseId, BigDecimal amount,
                                      PaymentMode paymentMode, LocalDate paymentDate,
                                      String referenceNo, String notes) {}

    public record SupplierDetail(Supplier supplier, List<Purchase> purchases,
                                 List<SupplierPayment> payments, List<Product> suppliedProducts,
                                 BigDecimal outstanding) {}

    public record PurchaseDetail(Purchase purchase, String supplierName,
                                 List<PurchaseItem> items, List<SupplierPayment> payments) {}

    // ------------------------------------------------------------------ suppliers

    @Transactional(readOnly = true)
    public List<Supplier> list(boolean activeOnly) {
        return activeOnly ? repo.findByActiveTrueOrderByNameAsc() : repo.findAllByOrderByNameAsc();
    }

    @Transactional(readOnly = true)
    public Supplier byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Supplier", id));
    }

    @Transactional(readOnly = true)
    public SupplierDetail detail(Long id) {
        Supplier s = byId(id);
        return new SupplierDetail(s,
                purchases.findBySupplierIdOrderByIdDesc(id),
                supplierPayments.findBySupplierIdOrderByIdDesc(id),
                products.findBySupplierId(id),
                Money.of(purchases.outstandingForSupplier(id)));
    }

    @Transactional
    public Supplier create(SupplierForm form) {
        if (form.name() == null || form.name().isBlank()) {
            throw ApiException.badRequest("Please enter the supplier name.");
        }
        Supplier s = new Supplier();
        apply(s, form);
        s.setCreatedAt(LocalDateTime.now());
        Supplier saved = repo.save(s);
        audit.record("SUPPLIER_CREATED", "Supplier", saved.getId(), saved.getName());
        return saved;
    }

    @Transactional
    public Supplier update(Long id, SupplierForm form) {
        if (form.name() == null || form.name().isBlank()) {
            throw ApiException.badRequest("Please enter the supplier name.");
        }
        Supplier s = byId(id);
        apply(s, form);
        Supplier saved = repo.save(s);
        audit.record("SUPPLIER_UPDATED", "Supplier", id, saved.getName());
        return saved;
    }

    @Transactional
    public void delete(Long id) {
        Supplier s = byId(id);
        if (!purchases.findBySupplierIdOrderByIdDesc(id).isEmpty()) {
            s.setActive(false);
            repo.save(s);
            audit.record("SUPPLIER_DEACTIVATED", "Supplier", id,
                    s.getName() + " has purchase history, so it was deactivated");
            return;
        }
        repo.delete(s);
        audit.record("SUPPLIER_DELETED", "Supplier", id, s.getName());
    }

    // ------------------------------------------------------------------ purchases

    @Transactional(readOnly = true)
    public List<Purchase> listPurchases() {
        return purchases.findAllByOrderByIdDesc();
    }

    @Transactional(readOnly = true)
    public PurchaseDetail purchaseDetail(Long id) {
        Purchase p = purchases.findById(id).orElseThrow(() -> ApiException.notFound("Purchase", id));
        return new PurchaseDetail(p, byId(p.getSupplierId()).getName(),
                purchaseItems.findByPurchaseIdOrderByIdAsc(id),
                supplierPayments.findByPurchaseIdOrderByIdAsc(id));
    }

    @Transactional
    public Purchase recordPurchase(PurchaseForm form) {
        Supplier supplier = byId(requireSupplier(form.supplierId()));
        if (form.items() == null || form.items().isEmpty()) {
            throw ApiException.badRequest("A purchase needs at least one line item.");
        }
        LocalDate date = form.purchaseDate() == null ? LocalDate.now() : form.purchaseDate();
        if (date.isAfter(LocalDate.now())) {
            throw ApiException.badRequest("A purchase cannot be dated in the future.");
        }

        Purchase p = new Purchase();
        p.setPurchaseNumber(numbers.next(DocumentNumberService.PURCHASE));
        p.setSupplierId(supplier.getId());
        p.setPurchaseDate(date);
        p.setSupplierBillNo(blankToNull(form.supplierBillNo()));
        p.setNotes(blankToNull(form.notes()));
        p.setCreatedBy(currentUser.username());
        p.setCreatedAt(LocalDateTime.now());
        Purchase saved = purchases.save(p);

        boolean receive = form.receiveIntoStock() == null || form.receiveIntoStock();
        BigDecimal subtotal = BigDecimal.ZERO;

        for (PurchaseItemForm f : form.items()) {
            if (Money.isNegative(f.unitPrice())) {
                throw ApiException.badRequest("A purchase price cannot be negative.");
            }
            BigDecimal qty = Money.qtyOrOne(f.quantity());
            String description = f.description();
            Product product = null;
            if (f.productId() != null) {
                product = products.findById(f.productId())
                        .orElseThrow(() -> ApiException.notFound("Product", f.productId()));
                if (description == null || description.isBlank()) {
                    description = product.getName();
                }
            }
            if (description == null || description.isBlank()) {
                throw ApiException.badRequest("Every purchase line needs a description.");
            }

            PurchaseItem item = new PurchaseItem();
            item.setPurchaseId(saved.getId());
            item.setProductId(f.productId());
            item.setDescription(description.trim());
            item.setQuantity(qty);
            item.setUnitPrice(Money.of(f.unitPrice()));
            item.setLineTotal(Money.lineTotal(qty, f.unitPrice()));
            purchaseItems.save(item);
            subtotal = Money.add(subtotal, item.getLineTotal());

            if (product != null && receive) {
                inventory.move(product.getId(), StockMovementType.PURCHASE, qty,
                        Money.of(f.unitPrice()), null, saved.getId(),
                        "Received on purchase " + saved.getPurchaseNumber());
                // The latest buying price becomes the item's cost basis.
                product.setPurchasePrice(Money.of(f.unitPrice()));
                if (product.getSupplierId() == null) {
                    product.setSupplierId(supplier.getId());
                }
                products.save(product);
            }
        }

        BigDecimal tax = Money.of(form.taxAmount());
        BigDecimal total = Money.add(subtotal, tax);
        BigDecimal paid = Money.of(form.amountPaid());
        if (paid.compareTo(total) > 0) {
            throw ApiException.badRequest("The amount paid (" + Money.formatIndian(paid)
                    + ") is more than the purchase total (" + Money.formatIndian(total) + ").");
        }

        saved.setSubtotal(subtotal);
        saved.setTaxAmount(tax);
        saved.setTotal(total);
        saved.setAmountPaid(paid);
        saved.setBalanceDue(Money.subtract(total, paid));
        Purchase result = purchases.save(saved);

        if (Money.isPositive(paid)) {
            SupplierPayment sp = new SupplierPayment();
            sp.setSupplierId(supplier.getId());
            sp.setPurchaseId(result.getId());
            sp.setAmount(paid);
            sp.setPaymentMode(PaymentMode.CASH);
            sp.setPaymentDate(date);
            sp.setNotes("Paid at the time of purchase " + result.getPurchaseNumber());
            sp.setCreatedAt(LocalDateTime.now());
            supplierPayments.save(sp);
        }

        audit.record("PURCHASE_RECORDED", "Purchase", result.getId(),
                result.getPurchaseNumber() + " from " + supplier.getName()
                        + " total " + Money.formatIndian(total)
                        + (receive ? " (received into stock)" : " (not received)"));
        return result;
    }

    @Transactional
    public SupplierPayment paySupplier(SupplierPaymentForm form) {
        Supplier supplier = byId(requireSupplier(form.supplierId()));
        if (!Money.isPositive(form.amount())) {
            throw ApiException.badRequest("Please enter an amount greater than zero.");
        }
        if (form.paymentMode() == null) {
            throw ApiException.badRequest("Please choose how the payment was made.");
        }
        BigDecimal amount = Money.of(form.amount());

        Purchase purchase = null;
        if (form.purchaseId() != null) {
            purchase = purchases.findById(form.purchaseId())
                    .orElseThrow(() -> ApiException.notFound("Purchase", form.purchaseId()));
            if (amount.compareTo(Money.of(purchase.getBalanceDue())) > 0) {
                throw ApiException.badRequest("That is more than the "
                        + Money.formatIndian(purchase.getBalanceDue())
                        + " still owed on " + purchase.getPurchaseNumber() + ".");
            }
        }

        SupplierPayment sp = new SupplierPayment();
        sp.setSupplierId(supplier.getId());
        sp.setPurchaseId(form.purchaseId());
        sp.setAmount(amount);
        sp.setPaymentMode(form.paymentMode());
        sp.setPaymentDate(form.paymentDate() == null ? LocalDate.now() : form.paymentDate());
        sp.setReferenceNo(blankToNull(form.referenceNo()));
        sp.setNotes(blankToNull(form.notes()));
        sp.setCreatedAt(LocalDateTime.now());
        SupplierPayment saved = supplierPayments.save(sp);

        if (purchase != null) {
            purchase.setAmountPaid(Money.add(purchase.getAmountPaid(), amount));
            purchase.setBalanceDue(Money.subtract(purchase.getTotal(), purchase.getAmountPaid()));
            purchases.save(purchase);
        }

        audit.record("SUPPLIER_PAID", "Supplier", supplier.getId(),
                Money.formatIndian(amount) + " to " + supplier.getName()
                        + (purchase == null ? "" : " against " + purchase.getPurchaseNumber()));
        return saved;
    }

    @Transactional(readOnly = true)
    public List<Purchase> purchasesBetween(LocalDate from, LocalDate to) {
        return purchases.findByPurchaseDateBetweenOrderByPurchaseDateAsc(from, to);
    }

    @Transactional(readOnly = true)
    public BigDecimal totalOutstanding() {
        return Money.of(purchases.totalSupplierOutstanding());
    }

    /** Suppliers we still owe money to, for the dashboard and reports. */
    @Transactional(readOnly = true)
    public List<SupplierDetail> withOutstanding() {
        List<SupplierDetail> out = new ArrayList<>();
        for (Supplier s : repo.findAllByOrderByNameAsc()) {
            BigDecimal owed = Money.of(purchases.outstandingForSupplier(s.getId()));
            if (Money.isPositive(owed)) {
                out.add(new SupplierDetail(s, List.of(), List.of(), List.of(), owed));
            }
        }
        return out;
    }

    private Long requireSupplier(Long id) {
        if (id == null) {
            throw ApiException.badRequest("Please choose a supplier.");
        }
        return id;
    }

    private void apply(Supplier s, SupplierForm f) {
        s.setName(f.name().trim());
        s.setContactPerson(blankToNull(f.contactPerson()));
        s.setPhone(blankToNull(f.phone()));
        s.setEmail(blankToNull(f.email()));
        s.setAddress(blankToNull(f.address()));
        s.setGstNo(blankToNull(f.gstNo()));
        s.setNotes(blankToNull(f.notes()));
        s.setActive(f.active() == null || f.active());
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
