package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Product;
import com.torquebay.workshop.domain.StockMovement;
import com.torquebay.workshop.domain.StockMovementType;
import com.torquebay.workshop.repo.ProductRepository;
import com.torquebay.workshop.repo.StockMovementRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

/**
 * Inventory and the stock ledger.
 *
 * Every change to {@code products.stock_quantity} goes through
 * {@link #move} and writes an immutable {@link StockMovement} row carrying the
 * resulting balance, so the ledger and the on-hand figure can always be
 * reconciled. Consumption refuses to take stock below zero.
 */
@Service
@RequiredArgsConstructor
public class InventoryService {

    private final ProductRepository products;
    private final StockMovementRepository movements;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record ProductForm(
            String sku, String name, String category, String unit,
            BigDecimal purchasePrice, BigDecimal sellingPrice, BigDecimal reorderLevel,
            Long supplierId, String hsnCode, Boolean active, BigDecimal openingStock
    ) {}

    public record StockAdjustmentForm(
            Long productId, StockMovementType movementType, BigDecimal quantity,
            BigDecimal unitCost, Long jobCardId, String notes
    ) {}

    public record ProductWithLedger(Product product, List<StockMovement> ledger) {}

    // ------------------------------------------------------------------- catalogue

    @Transactional(readOnly = true)
    public List<Product> list(String query) {
        return (query == null || query.isBlank())
                ? products.findAllByOrderByNameAsc()
                : products.search(query.trim());
    }

    @Transactional(readOnly = true)
    public Product byId(Long id) {
        return products.findById(id).orElseThrow(() -> ApiException.notFound("Product", id));
    }

    @Transactional(readOnly = true)
    public ProductWithLedger detail(Long id) {
        return new ProductWithLedger(byId(id), movements.findByProductIdOrderByIdDesc(id));
    }

    @Transactional(readOnly = true)
    public List<Product> lowStock() {
        return products.findLowStock();
    }

    @Transactional(readOnly = true)
    public List<StockMovement> recentMovements() {
        return movements.findTop100ByOrderByIdDesc();
    }

    @Transactional
    public Product create(ProductForm form) {
        validate(form, null);
        Product p = new Product();
        apply(p, form);
        p.setStockQuantity(BigDecimal.ZERO);
        p.setCreatedAt(LocalDateTime.now());
        Product saved = products.save(p);

        BigDecimal opening = Money.nz(form.openingStock());
        if (Money.isPositive(opening)) {
            move(saved.getId(), StockMovementType.OPENING, opening,
                    Money.nz(form.purchasePrice()), null, null, "Opening stock on creation");
        }
        audit.record("PRODUCT_CREATED", "Product", saved.getId(),
                saved.getSku() + " " + saved.getName());
        return byId(saved.getId());
    }

    @Transactional
    public Product update(Long id, ProductForm form) {
        validate(form, id);
        Product p = byId(id);
        apply(p, form);
        Product saved = products.save(p);
        audit.record("PRODUCT_UPDATED", "Product", id, saved.getSku() + " " + saved.getName());
        return saved;
    }

    /**
     * Products are deactivated, not deleted, once they have ledger history -
     * removing them would orphan stock movements and invoice lines.
     */
    @Transactional
    public void deactivate(Long id) {
        Product p = byId(id);
        p.setActive(false);
        products.save(p);
        audit.record("PRODUCT_DEACTIVATED", "Product", id, p.getSku());
    }

    @Transactional
    public void delete(Long id) {
        Product p = byId(id);
        if (!movements.findByProductIdOrderByIdDesc(id).isEmpty()) {
            throw ApiException.conflict(
                    "This item has stock history. Deactivate it instead of deleting it.");
        }
        products.delete(p);
        audit.record("PRODUCT_DELETED", "Product", id, p.getSku());
    }

    // ------------------------------------------------------------------- the ledger

    /**
     * The single entry point for changing stock. Positive movement types add,
     * CONSUMPTION and DAMAGE subtract, ADJUSTMENT sets the balance to an exact
     * figure. Runs inside the caller's transaction so an invoice that fails
     * also un-consumes its parts.
     */
    @Transactional(propagation = Propagation.REQUIRED)
    public StockMovement move(Long productId, StockMovementType type, BigDecimal quantity,
                              BigDecimal unitCost, Long jobCardId, Long purchaseId, String notes) {
        if (type == null) {
            throw ApiException.badRequest("Please choose the kind of stock movement.");
        }
        if (quantity == null) {
            throw ApiException.badRequest("Please enter the quantity.");
        }
        BigDecimal qty = Money.qty(quantity);
        if (type != StockMovementType.ADJUSTMENT && !Money.isPositive(qty)) {
            throw ApiException.badRequest("The quantity must be greater than zero.");
        }

        Product p = byId(productId);
        BigDecimal before = Money.qty(p.getStockQuantity());
        BigDecimal after = switch (type) {
            case OPENING, PURCHASE, RETURN -> before.add(qty);
            case CONSUMPTION, DAMAGE       -> before.subtract(qty);
            case ADJUSTMENT                -> qty;   // qty is the new absolute balance
        };

        if (after.compareTo(BigDecimal.ZERO) < 0) {
            throw new ApiException(org.springframework.http.HttpStatus.CONFLICT, "INSUFFICIENT_STOCK",
                    "Not enough stock for " + p.getName() + ". On hand "
                            + Money.qty(before).stripTrailingZeros().toPlainString() + " " + p.getUnit()
                            + ", requested " + qty.stripTrailingZeros().toPlainString() + " " + p.getUnit() + ".");
        }

        p.setStockQuantity(Money.qty(after));
        products.save(p);

        StockMovement m = new StockMovement();
        m.setProductId(productId);
        m.setMovementType(type);
        // For an adjustment, record the delta so the ledger still sums correctly.
        m.setQuantity(type == StockMovementType.ADJUSTMENT ? Money.qty(after.subtract(before)) : qty);
        m.setUnitCost(Money.of(unitCost == null ? p.getPurchasePrice() : unitCost));
        m.setBalanceAfter(Money.qty(after));
        m.setJobCardId(jobCardId);
        m.setPurchaseId(purchaseId);
        m.setNotes(notes);
        m.setCreatedBy(currentUser.username());
        m.setCreatedAt(LocalDateTime.now());
        StockMovement saved = movements.save(m);

        audit.record("STOCK_" + type.name(), "Product", productId,
                p.getSku() + " " + before.toPlainString() + " -> " + after.toPlainString()
                        + (jobCardId == null ? "" : " (job " + jobCardId + ")"));
        return saved;
    }

    /** Manual adjustment from the inventory screen. */
    @Transactional
    public StockMovement adjust(StockAdjustmentForm form) {
        return move(form.productId(), form.movementType(), form.quantity(),
                form.unitCost(), form.jobCardId(), null, form.notes());
    }

    /** Consume parts onto a job card. Used by job cards and by invoicing. */
    @Transactional
    public StockMovement consumeForJob(Long productId, BigDecimal quantity, Long jobCardId, String notes) {
        Product p = byId(productId);
        return move(productId, StockMovementType.CONSUMPTION, quantity,
                p.getPurchasePrice(), jobCardId, null,
                notes == null ? "Consumed on job card" : notes);
    }

    /** Reverses a consumption, e.g. when an invoice is cancelled. */
    @Transactional
    public StockMovement returnFromJob(Long productId, BigDecimal quantity, Long jobCardId, String notes) {
        Product p = byId(productId);
        return move(productId, StockMovementType.RETURN, quantity,
                p.getPurchasePrice(), jobCardId, null, notes);
    }

    @Transactional(readOnly = true)
    public BigDecimal valuationAtCost() {
        return Money.of(products.inventoryValuationAtCost());
    }

    @Transactional(readOnly = true)
    public BigDecimal valuationAtSelling() {
        return Money.of(products.inventoryValuationAtSelling());
    }

    @Transactional(readOnly = true)
    public List<String> units() {
        return List.of("PCS", "SET", "METRE", "SQ.FT", "ROLL", "LITRE", "KG", "BOX", "PAIR");
    }

    @Transactional(readOnly = true)
    public List<String> categories() {
        return List.of("Vinyl Film", "Sticker Material", "LED & Lighting", "Electrical",
                "Audio", "Accessories", "Body Kit", "Consumables", "Tools", "Other");
    }

    // ------------------------------------------------------------------ internals

    private void validate(ProductForm f, Long existingId) {
        if (f.name() == null || f.name().isBlank()) {
            throw ApiException.badRequest("Please enter the item name.");
        }
        String sku = f.sku() == null ? "" : f.sku().trim().toUpperCase();
        if (sku.isEmpty()) {
            throw ApiException.badRequest("Please enter an SKU or part code.");
        }
        products.findBySkuIgnoreCase(sku).ifPresent(other -> {
            if (existingId == null || !other.getId().equals(existingId)) {
                throw ApiException.conflict("SKU " + sku + " is already used by another item.");
            }
        });
        if (Money.isNegative(f.purchasePrice()) || Money.isNegative(f.sellingPrice())) {
            throw ApiException.badRequest("Prices cannot be negative.");
        }
        if (Money.isNegative(f.reorderLevel())) {
            throw ApiException.badRequest("The reorder level cannot be negative.");
        }
    }

    private void apply(Product p, ProductForm f) {
        p.setSku(f.sku().trim().toUpperCase());
        p.setName(f.name().trim());
        p.setCategory(f.category() == null || f.category().isBlank() ? "Other" : f.category().trim());
        p.setUnit(f.unit() == null || f.unit().isBlank() ? "PCS" : f.unit().trim().toUpperCase());
        p.setPurchasePrice(Money.of(f.purchasePrice()));
        p.setSellingPrice(Money.of(f.sellingPrice()));
        p.setReorderLevel(Money.qty(f.reorderLevel() == null ? BigDecimal.ZERO : f.reorderLevel()));
        p.setSupplierId(f.supplierId());
        p.setHsnCode(f.hsnCode() == null || f.hsnCode().isBlank() ? null : f.hsnCode().trim());
        p.setActive(f.active() == null || f.active());
    }
}
