package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.ServiceCatalogItem;
import com.torquebay.workshop.repo.JobCardServiceLineRepository;
import com.torquebay.workshop.repo.ServiceCatalogItemRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/** The configurable catalogue of services and labour prices. */
@Service
@RequiredArgsConstructor
public class ServiceCatalogService {

    private final ServiceCatalogItemRepository repo;
    private final JobCardServiceLineRepository jobLines;
    private final AuditService audit;

    public record ServiceForm(String name, String category, String description,
                              BigDecimal defaultPrice, String unit, Boolean active) {}

    @Transactional(readOnly = true)
    public List<ServiceCatalogItem> list(boolean activeOnly) {
        return activeOnly ? repo.findByActiveTrueOrderByCategoryAscNameAsc()
                          : repo.findAllByOrderByCategoryAscNameAsc();
    }

    /** Grouped by category, which is how the job card picker shows them. */
    @Transactional(readOnly = true)
    public Map<String, List<ServiceCatalogItem>> grouped() {
        Map<String, List<ServiceCatalogItem>> out = new LinkedHashMap<>();
        for (ServiceCatalogItem s : repo.findByActiveTrueOrderByCategoryAscNameAsc()) {
            out.computeIfAbsent(s.getCategory() == null ? "Other" : s.getCategory(),
                    k -> new java.util.ArrayList<>()).add(s);
        }
        return out;
    }

    @Transactional(readOnly = true)
    public ServiceCatalogItem byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Service", id));
    }

    @Transactional
    public ServiceCatalogItem create(ServiceForm form) {
        validate(form, null);
        ServiceCatalogItem s = new ServiceCatalogItem();
        apply(s, form);
        ServiceCatalogItem saved = repo.save(s);
        audit.record("SERVICE_CREATED", "Service", saved.getId(),
                saved.getName() + " at " + Money.formatIndian(saved.getDefaultPrice()));
        return saved;
    }

    @Transactional
    public ServiceCatalogItem update(Long id, ServiceForm form) {
        validate(form, id);
        ServiceCatalogItem s = byId(id);
        BigDecimal oldPrice = s.getDefaultPrice();
        apply(s, form);
        ServiceCatalogItem saved = repo.save(s);
        audit.record("SERVICE_UPDATED", "Service", id, saved.getName()
                + " price " + Money.formatIndian(oldPrice) + " -> "
                + Money.formatIndian(saved.getDefaultPrice()));
        return saved;
    }

    @Transactional
    public void delete(Long id) {
        ServiceCatalogItem s = byId(id);
        boolean used = jobLines.findAll().stream()
                .anyMatch(l -> id.equals(l.getServiceId()));
        if (used) {
            s.setActive(false);
            repo.save(s);
            audit.record("SERVICE_DEACTIVATED", "Service", id,
                    s.getName() + " is used on job cards, so it was deactivated instead of deleted");
            return;
        }
        repo.delete(s);
        audit.record("SERVICE_DELETED", "Service", id, s.getName());
    }

    @Transactional(readOnly = true)
    public List<String> categories() {
        return List.of("Sticker Cutting", "Vinyl Wrapping", "Electrical", "LED Lighting",
                "Accessories", "Custom Mods", "Detailing", "Labour", "Other");
    }

    private void validate(ServiceForm f, Long existingId) {
        if (f.name() == null || f.name().isBlank()) {
            throw ApiException.badRequest("Please enter the service name.");
        }
        repo.findByNameIgnoreCase(f.name().trim()).ifPresent(other -> {
            if (existingId == null || !other.getId().equals(existingId)) {
                throw ApiException.conflict("A service called \"" + f.name().trim()
                        + "\" already exists.");
            }
        });
        if (Money.isNegative(f.defaultPrice())) {
            throw ApiException.badRequest("A price cannot be negative.");
        }
    }

    private void apply(ServiceCatalogItem s, ServiceForm f) {
        s.setName(f.name().trim());
        s.setCategory(f.category() == null || f.category().isBlank() ? "Other" : f.category().trim());
        s.setDescription(f.description() == null || f.description().isBlank() ? null : f.description().trim());
        s.setDefaultPrice(Money.of(f.defaultPrice()));
        s.setUnit(f.unit() == null || f.unit().isBlank() ? "JOB" : f.unit().trim().toUpperCase());
        s.setActive(f.active() == null || f.active());
    }
}
