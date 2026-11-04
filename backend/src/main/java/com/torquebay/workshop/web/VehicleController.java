package com.torquebay.workshop.web;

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
