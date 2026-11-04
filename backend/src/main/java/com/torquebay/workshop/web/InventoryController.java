package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Product;
import com.torquebay.workshop.domain.StockMovement;
import com.torquebay.workshop.service.InventoryService;
import lombok.RequiredArgsConstructor;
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

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/inventory")
@RequiredArgsConstructor
public class InventoryController {

    private final InventoryService inventory;

    @GetMapping("/products")
    public List<Product> list(@RequestParam(required = false) String q) {
        return inventory.list(q);
    }

    @GetMapping("/products/{id}")
    public InventoryService.ProductWithLedger detail(@PathVariable Long id) {
        return inventory.detail(id);
    }

    @PostMapping("/products")
    @PreAuthorize("hasRole('MANAGER')")
    public Product create(@RequestBody InventoryService.ProductForm form) {
        return inventory.create(form);
    }

    @PutMapping("/products/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public Product update(@PathVariable Long id,
                          @RequestBody InventoryService.ProductForm form) {
        return inventory.update(id, form);
    }

    @PostMapping("/products/{id}/deactivate")
    @PreAuthorize("hasRole('MANAGER')")
    public Map<String, Object> deactivate(@PathVariable Long id) {
        inventory.deactivate(id);
        return Map.of("deactivated", true);
    }

    @DeleteMapping("/products/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        inventory.delete(id);
        return Map.of("deleted", true);
    }

    /** Manual stock movement: opening balance, damage, return or a correction. */
    @PostMapping("/movements")
    @PreAuthorize("hasRole('MANAGER')")
    public StockMovement adjust(@RequestBody InventoryService.StockAdjustmentForm form) {
        return inventory.adjust(form);
    }

    @GetMapping("/movements")
    public List<StockMovement> movements() {
        return inventory.recentMovements();
    }

    @GetMapping("/low-stock")
    public List<Product> lowStock() {
        return inventory.lowStock();
    }

    @GetMapping("/valuation")
    @PreAuthorize("hasRole('MANAGER')")
    public Map<String, Object> valuation() {
        return Map.of("atCost", inventory.valuationAtCost(),
                      "atSellingPrice", inventory.valuationAtSelling());
    }

    @GetMapping("/units")
    public List<String> units() {
        return inventory.units();
    }

    @GetMapping("/categories")
    public List<String> categories() {
        return inventory.categories();
    }
}
