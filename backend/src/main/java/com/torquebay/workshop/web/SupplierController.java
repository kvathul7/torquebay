package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Purchase;
import com.torquebay.workshop.domain.Supplier;
import com.torquebay.workshop.domain.SupplierPayment;
import com.torquebay.workshop.service.SupplierService;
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

import java.math.BigDecimal;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class SupplierController {

    private final SupplierService suppliers;

    @GetMapping("/suppliers")
    public List<Supplier> list(@RequestParam(defaultValue = "true") boolean activeOnly) {
        return suppliers.list(activeOnly);
    }

    @GetMapping("/suppliers/{id}")
    public SupplierService.SupplierDetail detail(@PathVariable Long id) {
        return suppliers.detail(id);
    }

    @PostMapping("/suppliers")
    public Supplier create(@RequestBody SupplierService.SupplierForm form) {
        return suppliers.create(form);
    }

    @PutMapping("/suppliers/{id}")
    public Supplier update(@PathVariable Long id,
                           @RequestBody SupplierService.SupplierForm form) {
        return suppliers.update(id, form);
    }

    @DeleteMapping("/suppliers/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        suppliers.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/suppliers/outstanding")
    public List<SupplierService.SupplierDetail> outstanding() {
        return suppliers.withOutstanding();
    }

    // ---------------------------------------------------------------- purchases

    @GetMapping("/purchases")
    public List<Purchase> purchases() {
        return suppliers.listPurchases();
    }

    @GetMapping("/purchases/{id}")
    public SupplierService.PurchaseDetail purchase(@PathVariable Long id) {
        return suppliers.purchaseDetail(id);
    }

    /** Records a purchase and, unless told otherwise, receives it into stock. */
    @PostMapping("/purchases")
    public Purchase recordPurchase(@RequestBody SupplierService.PurchaseForm form) {
        return suppliers.recordPurchase(form);
    }

    @PostMapping("/supplier-payments")
    public SupplierPayment pay(@RequestBody SupplierService.SupplierPaymentForm form) {
        return suppliers.paySupplier(form);
    }

    @GetMapping("/supplier-payments/total-outstanding")
    public Map<String, BigDecimal> totalOutstanding() {
        return Map.of("totalOutstanding", suppliers.totalOutstanding());
    }
}
