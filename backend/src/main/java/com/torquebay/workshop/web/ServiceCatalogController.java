package com.torquebay.workshop.web;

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
