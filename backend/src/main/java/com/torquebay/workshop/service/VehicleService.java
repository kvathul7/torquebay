package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobPhoto;
import com.torquebay.workshop.domain.PhotoType;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.JobPhotoRepository;
import com.torquebay.workshop.repo.VehicleRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.List;

@Service
@RequiredArgsConstructor
public class VehicleService {

    private final VehicleRepository repo;
    private final CustomerService customers;
    private final JobCardRepository jobCards;
    private final JobPhotoRepository photos;
    private final AuditService audit;

    public record VehicleForm(
            Long customerId, String registrationNo, String brand, String model,
            String color, Integer yearOfManufacture, String vin, String notes
    ) {}

    /** A past modification on this vehicle, with the photos taken at the time. */
    public record PastModification(
            Long jobCardId, String jobNumber, String status, String description,
            LocalDateTime deliveredAt, List<JobPhoto> beforePhotos, List<JobPhoto> afterPhotos
    ) {}

    public record VehicleDetail(
            Vehicle vehicle, String customerName, String customerPhone,
            List<PastModification> history
    ) {}

    @Transactional(readOnly = true)
    public List<Vehicle> list(String query) {
        if (query == null || query.isBlank()) {
            return repo.findAll(org.springframework.data.domain.Sort.by(
                    org.springframework.data.domain.Sort.Direction.DESC, "id"));
        }
        return repo.search(query.trim());
    }

    @Transactional(readOnly = true)
    public List<Vehicle> forCustomer(Long customerId) {
        return repo.findByCustomerIdOrderByIdDesc(customerId);
    }

    @Transactional(readOnly = true)
    public Vehicle byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Vehicle", id));
    }

    @Transactional(readOnly = true)
    public VehicleDetail detail(Long id) {
        Vehicle v = byId(id);
        var owner = customers.byId(v.getCustomerId());

        List<PastModification> history = new ArrayList<>();
        for (JobCard job : jobCards.findByVehicleIdOrderByIdDesc(id)) {
            history.add(new PastModification(
                    job.getId(),
                    job.getJobNumber(),
                    job.getStatus().name(),
                    job.getDescription(),
                    job.getDeliveredAt(),
                    photos.findByJobCardIdAndPhotoTypeOrderByIdAsc(job.getId(), PhotoType.BEFORE),
                    photos.findByJobCardIdAndPhotoTypeOrderByIdAsc(job.getId(), PhotoType.AFTER)
            ));
        }
        return new VehicleDetail(v, owner.getName(), owner.getPhone(), history);
    }

    @Transactional
    public Vehicle create(VehicleForm form) {
        validate(form, null);
        Vehicle v = new Vehicle();
        apply(v, form);
        v.setCreatedAt(LocalDateTime.now());
        Vehicle saved = repo.save(v);
        audit.record("VEHICLE_CREATED", "Vehicle", saved.getId(), saved.getRegistrationNo());
        return saved;
    }

    @Transactional
    public Vehicle update(Long id, VehicleForm form) {
        validate(form, id);
        Vehicle v = byId(id);
        apply(v, form);
        Vehicle saved = repo.save(v);
        audit.record("VEHICLE_UPDATED", "Vehicle", id, saved.getRegistrationNo());
        return saved;
    }

    @Transactional
    public void delete(Long id) {
        Vehicle v = byId(id);
        if (!jobCards.findByVehicleIdOrderByIdDesc(id).isEmpty()) {
            throw ApiException.conflict(
                    "This vehicle has job cards against it and cannot be deleted.");
        }
        repo.delete(v);
        audit.record("VEHICLE_DELETED", "Vehicle", id, v.getRegistrationNo());
    }

    @Transactional(readOnly = true)
    public List<String> commonBrands() {
        return List.of("Maruti Suzuki", "Hyundai", "Tata", "Mahindra", "Toyota", "Honda",
                "Kia", "MG", "Renault", "Nissan", "Skoda", "Volkswagen", "Ford",
                "Jeep", "BMW", "Mercedes-Benz", "Audi", "Volvo", "Other");
    }

    // ------------------------------------------------------------------ internals

    private void validate(VehicleForm f, Long existingId) {
        if (f.customerId() == null) {
            throw ApiException.badRequest("Please choose the customer this vehicle belongs to.");
        }
        customers.byId(f.customerId());   // 404s if the customer does not exist

        String reg = normaliseRegistration(f.registrationNo());
        if (reg.length() < 4) {
            throw ApiException.badRequest("Please enter the vehicle registration number.");
        }
        repo.findByRegistrationNoIgnoreCase(reg).ifPresent(other -> {
            if (existingId == null || !other.getId().equals(existingId)) {
                throw ApiException.conflict(
                        "Registration " + reg + " is already on file for another vehicle.");
            }
        });
        if (f.yearOfManufacture() != null) {
            int year = f.yearOfManufacture();
            int thisYear = java.time.LocalDate.now().getYear();
            if (year < 1950 || year > thisYear + 1) {
                throw ApiException.badRequest("Please enter a manufacturing year between 1950 and "
                        + (thisYear + 1) + ".");
            }
        }
    }

    private void apply(Vehicle v, VehicleForm f) {
        v.setCustomerId(f.customerId());
        v.setRegistrationNo(normaliseRegistration(f.registrationNo()));
        v.setBrand(blankToNull(f.brand()));
        v.setModel(blankToNull(f.model()));
        v.setColor(blankToNull(f.color()));
        v.setYearOfManufacture(f.yearOfManufacture());
        v.setVin(blankToNull(f.vin()));
        v.setNotes(blankToNull(f.notes()));
    }

    /** KL 14 AB 1234 and kl14ab1234 are the same vehicle; store it uppercase and unspaced. */
    static String normaliseRegistration(String reg) {
        if (reg == null) return "";
        return reg.toUpperCase().replaceAll("[^A-Z0-9]", "");
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
