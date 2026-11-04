package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.repo.CustomerRepository;
import com.torquebay.workshop.repo.InvoiceRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.PaymentRepository;
import com.torquebay.workshop.repo.VehicleRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;

@Service
@RequiredArgsConstructor
public class CustomerService {

    private final CustomerRepository repo;
    private final VehicleRepository vehicles;
    private final JobCardRepository jobCards;
    private final InvoiceRepository invoices;
    private final PaymentRepository payments;
    private final AuditService audit;

    /** Everything the customer detail screen shows, in one round trip. */
    public record CustomerHistory(
            Customer customer,
            List<Vehicle> vehicles,
            List<JobCard> jobCards,
            List<Invoice> invoices,
            List<Payment> payments,
            BigDecimal lifetimeBilled,
            BigDecimal lifetimePaid,
            BigDecimal outstanding
    ) {}

    public record CustomerForm(
            String name, String phone, String altPhone, String email,
            String address, String city, String enquirySource, String notes
    ) {}

    @Transactional(readOnly = true)
    public List<Customer> list(String query) {
        if (query == null || query.isBlank()) {
            return repo.findAllByOrderByNameAsc();
        }
        return repo.search(query.trim());
    }

    @Transactional(readOnly = true)
    public Customer byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Customer", id));
    }

    @Transactional(readOnly = true)
    public CustomerHistory history(Long id) {
        Customer c = byId(id);
        List<Invoice> inv = invoices.findByCustomerIdOrderByIdDesc(id);

        BigDecimal billed = inv.stream()
                .filter(i -> i.getStatus() != com.torquebay.workshop.domain.InvoiceStatus.CANCELLED)
                .map(Invoice::getTotal)
                .reduce(BigDecimal.ZERO, BigDecimal::add);
        BigDecimal paid = inv.stream()
                .filter(i -> i.getStatus() != com.torquebay.workshop.domain.InvoiceStatus.CANCELLED)
                .map(Invoice::getAmountPaid)
                .reduce(BigDecimal.ZERO, BigDecimal::add);

        return new CustomerHistory(
                c,
                vehicles.findByCustomerIdOrderByIdDesc(id),
                jobCards.findByCustomerIdOrderByIdDesc(id),
                inv,
                payments.findByCustomerIdOrderByIdDesc(id),
                Money.of(billed),
                Money.of(paid),
                Money.subtract(billed, paid)
        );
    }

    @Transactional
    public Customer create(CustomerForm form) {
        validate(form);
        Customer c = new Customer();
        apply(c, form);
        c.setCreatedAt(LocalDateTime.now());
        Customer saved = repo.save(c);
        audit.record("CUSTOMER_CREATED", "Customer", saved.getId(), saved.getName() + " / " + saved.getPhone());
        return saved;
    }

    @Transactional
    public Customer update(Long id, CustomerForm form) {
        validate(form);
        Customer c = byId(id);
        apply(c, form);
        c.setUpdatedAt(LocalDateTime.now());
        Customer saved = repo.save(c);
        audit.record("CUSTOMER_UPDATED", "Customer", id, saved.getName());
        return saved;
    }

    /**
     * Customers are only removable while they have no history. Anything with a
     * job card, invoice or payment behind it stays, because deleting it would
     * punch holes in the financial record.
     */
    @Transactional
    public void delete(Long id) {
        Customer c = byId(id);
        if (!jobCards.findByCustomerIdOrderByIdDesc(id).isEmpty()) {
            throw ApiException.conflict(
                    "This customer has job cards and cannot be deleted. Keep the record for your history.");
        }
        if (!invoices.findByCustomerIdOrderByIdDesc(id).isEmpty()) {
            throw ApiException.conflict("This customer has invoices and cannot be deleted.");
        }
        if (!payments.findByCustomerIdOrderByIdDesc(id).isEmpty()) {
            throw ApiException.conflict("This customer has payments recorded and cannot be deleted.");
        }
        vehicles.deleteAll(vehicles.findByCustomerIdOrderByIdDesc(id));
        repo.delete(c);
        audit.record("CUSTOMER_DELETED", "Customer", id, c.getName());
    }

    /** Used by the booking-to-job-card conversion so walk-ins are not duplicated. */
    @Transactional
    public Customer findOrCreateByPhone(String name, String phone, String enquirySource) {
        String cleaned = normalisePhone(phone);
        return repo.findFirstByPhone(cleaned).orElseGet(() -> {
            Customer c = new Customer();
            c.setName(name == null || name.isBlank() ? "Walk-in customer" : name.trim());
            c.setPhone(cleaned);
            c.setEnquirySource(enquirySource);
            c.setCreatedAt(LocalDateTime.now());
            Customer saved = repo.save(c);
            audit.record("CUSTOMER_CREATED", "Customer", saved.getId(),
                    "Auto-created from a booking: " + saved.getName());
            return saved;
        });
    }

    @Transactional(readOnly = true)
    public List<String> enquirySources() {
        return List.of("Walk-in", "Instagram", "Facebook", "WhatsApp", "Google Search",
                "Referral", "Repeat Customer", "Phone Enquiry", "Other");
    }

    // ------------------------------------------------------------------ internals

    private void validate(CustomerForm f) {
        if (f.name() == null || f.name().isBlank()) {
            throw ApiException.badRequest("Please enter the customer's name.");
        }
        String phone = normalisePhone(f.phone());
        if (phone.length() < 7) {
            throw ApiException.badRequest("Please enter a valid phone number.");
        }
        if (f.email() != null && !f.email().isBlank() && !f.email().contains("@")) {
            throw ApiException.badRequest("That does not look like a valid email address.");
        }
    }

    private void apply(Customer c, CustomerForm f) {
        c.setName(f.name().trim());
        c.setPhone(normalisePhone(f.phone()));
        c.setAltPhone(blankToNull(f.altPhone()));
        c.setEmail(blankToNull(f.email()));
        c.setAddress(blankToNull(f.address()));
        c.setCity(blankToNull(f.city()));
        c.setEnquirySource(blankToNull(f.enquirySource()));
        c.setNotes(blankToNull(f.notes()));
    }

    /** Keeps digits and a leading +, so 94 000 00000 and +919400000000 compare sensibly. */
    static String normalisePhone(String phone) {
        if (phone == null) return "";
        String trimmed = phone.trim();
        boolean plus = trimmed.startsWith("+");
        String digits = trimmed.replaceAll("[^0-9]", "");
        return plus ? "+" + digits : digits;
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
