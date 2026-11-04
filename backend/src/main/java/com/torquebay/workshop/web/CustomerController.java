package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.service.CustomerService;
import com.torquebay.workshop.service.PaymentService;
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
@RequestMapping("/api/customers")
@RequiredArgsConstructor
public class CustomerController {

    private final CustomerService customers;
    private final PaymentService payments;

    /** STAFF may look customers up (they answer the phone) but not change them. */
    @GetMapping
    public List<Customer> list(@RequestParam(required = false) String q) {
        return customers.list(q);
    }

    @GetMapping("/{id}")
    public Customer one(@PathVariable Long id) {
        return customers.byId(id);
    }

    @GetMapping("/{id}/history")
    @PreAuthorize("hasRole('MANAGER')")
    public CustomerService.CustomerHistory history(@PathVariable Long id) {
        return customers.history(id);
    }

    @GetMapping("/{id}/credit")
    @PreAuthorize("hasRole('MANAGER')")
    public Map<String, Object> credit(@PathVariable Long id) {
        return Map.of("customerId", id, "unappliedAdvance", payments.unappliedAdvance(id));
    }

    @PostMapping
    @PreAuthorize("hasRole('MANAGER')")
    public Customer create(@RequestBody CustomerService.CustomerForm form) {
        return customers.create(form);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public Customer update(@PathVariable Long id, @RequestBody CustomerService.CustomerForm form) {
        return customers.update(id, form);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        customers.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/enquiry-sources")
    public List<String> enquirySources() {
        return customers.enquirySources();
    }
}
