"""Generates the catalogue / inventory / supplier / expense controllers."""
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "backend/src/main/java/com/torquebay/workshop/web"

FILES = {}

FILES["VehicleController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.service.VehicleService;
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
@RequestMapping("/api/vehicles")
@RequiredArgsConstructor
public class VehicleController {

    private final VehicleService vehicles;

    @GetMapping
    public List<Vehicle> list(@RequestParam(required = false) String q,
                              @RequestParam(required = false) Long customerId) {
        return customerId != null ? vehicles.forCustomer(customerId) : vehicles.list(q);
    }

    @GetMapping("/{id}")
    public Vehicle one(@PathVariable Long id) {
        return vehicles.byId(id);
    }

    /** Vehicle record plus every past modification and its before/after photos. */
    @GetMapping("/{id}/detail")
    public VehicleService.VehicleDetail detail(@PathVariable Long id) {
        return vehicles.detail(id);
    }

    @PostMapping
    @PreAuthorize("hasRole('MANAGER')")
    public Vehicle create(@RequestBody VehicleService.VehicleForm form) {
        return vehicles.create(form);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public Vehicle update(@PathVariable Long id, @RequestBody VehicleService.VehicleForm form) {
        return vehicles.update(id, form);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        vehicles.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/brands")
    public List<String> brands() {
        return vehicles.commonBrands();
    }
}
'''

FILES["ServiceCatalogController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.ServiceCatalogItem;
import com.torquebay.workshop.service.ServiceCatalogService;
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
@RequestMapping("/api/services")
@RequiredArgsConstructor
public class ServiceCatalogController {

    private final ServiceCatalogService catalogue;

    @GetMapping
    public List<ServiceCatalogItem> list(@RequestParam(defaultValue = "true") boolean activeOnly) {
        return catalogue.list(activeOnly);
    }

    /** Grouped by category - the shape the job card service picker wants. */
    @GetMapping("/grouped")
    public Map<String, List<ServiceCatalogItem>> grouped() {
        return catalogue.grouped();
    }

    @GetMapping("/{id}")
    public ServiceCatalogItem one(@PathVariable Long id) {
        return catalogue.byId(id);
    }

    @PostMapping
    @PreAuthorize("hasRole('ADMIN')")
    public ServiceCatalogItem create(@RequestBody ServiceCatalogService.ServiceForm form) {
        return catalogue.create(form);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public ServiceCatalogItem update(@PathVariable Long id,
                                     @RequestBody ServiceCatalogService.ServiceForm form) {
        return catalogue.update(id, form);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        catalogue.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/categories")
    public List<String> categories() {
        return catalogue.categories();
    }
}
'''

FILES["InventoryController.java"] = '''package com.torquebay.workshop.web;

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
'''

FILES["SupplierController.java"] = '''package com.torquebay.workshop.web;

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
'''

FILES["ExpenseController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Expense;
import com.torquebay.workshop.service.ExpenseService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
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
@RequestMapping("/api/expenses")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class ExpenseController {

    private final ExpenseService expenses;

    @GetMapping
    public List<Expense> list(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return (from != null && to != null) ? expenses.between(from, to) : expenses.list();
    }

    @GetMapping("/{id}")
    public Expense one(@PathVariable Long id) {
        return expenses.byId(id);
    }

    @PostMapping
    public Expense create(@RequestBody ExpenseService.ExpenseForm form) {
        return expenses.create(form);
    }

    @PutMapping("/{id}")
    public Expense update(@PathVariable Long id, @RequestBody ExpenseService.ExpenseForm form) {
        return expenses.update(id, form);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable Long id) {
        expenses.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/monthly")
    public ExpenseService.MonthlyExpenseReport monthly(@RequestParam int year,
                                                       @RequestParam int month) {
        return expenses.monthlyReport(year, month);
    }

    @GetMapping("/categories")
    public List<ExpenseService.CategoryTotal> categories() {
        return expenses.categories();
    }
}
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in FILES.items():
        (OUT / name).write_text(body, encoding="utf-8")
    print("wrote %d controllers" % len(FILES))


if __name__ == "__main__":
    main()
