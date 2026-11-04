package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.domain.Employee;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobCardEmployee;
import com.torquebay.workshop.domain.JobCardServiceLine;
import com.torquebay.workshop.domain.JobPhoto;
import com.torquebay.workshop.domain.JobStatus;
import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.StockMovement;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.repo.EmployeeRepository;
import com.torquebay.workshop.repo.InvoiceRepository;
import com.torquebay.workshop.repo.JobCardEmployeeRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.JobCardServiceLineRepository;
import com.torquebay.workshop.repo.JobPhotoRepository;
import com.torquebay.workshop.repo.PaymentRepository;
import com.torquebay.workshop.repo.ServiceCatalogItemRepository;
import com.torquebay.workshop.repo.StockMovementRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.ArrayList;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;
import java.util.Set;

@Service
@RequiredArgsConstructor
public class JobCardService {

    /**
     * Allowed status moves. Work can go forward, drop back to IN_PROGRESS when
     * quality check fails, and be cancelled from anywhere before delivery.
     * DELIVERED is terminal - undoing a delivery would desynchronise invoices.
     */
    private static final Map<JobStatus, Set<JobStatus>> TRANSITIONS = new EnumMap<>(JobStatus.class);

    static {
        TRANSITIONS.put(JobStatus.BOOKED,
                Set.of(JobStatus.VEHICLE_RECEIVED, JobStatus.CANCELLED));
        TRANSITIONS.put(JobStatus.VEHICLE_RECEIVED,
                Set.of(JobStatus.IN_PROGRESS, JobStatus.CANCELLED));
        TRANSITIONS.put(JobStatus.IN_PROGRESS,
                Set.of(JobStatus.WAITING_FOR_PARTS, JobStatus.QUALITY_CHECK, JobStatus.CANCELLED));
        TRANSITIONS.put(JobStatus.WAITING_FOR_PARTS,
                Set.of(JobStatus.IN_PROGRESS, JobStatus.CANCELLED));
        TRANSITIONS.put(JobStatus.QUALITY_CHECK,
                Set.of(JobStatus.READY_FOR_DELIVERY, JobStatus.IN_PROGRESS, JobStatus.CANCELLED));
        TRANSITIONS.put(JobStatus.READY_FOR_DELIVERY,
                Set.of(JobStatus.DELIVERED, JobStatus.QUALITY_CHECK, JobStatus.CANCELLED));
        TRANSITIONS.put(JobStatus.DELIVERED, Set.of());
        TRANSITIONS.put(JobStatus.CANCELLED, Set.of(JobStatus.BOOKED));
    }

    /** Progress automatically shown for each status unless the user overrides it. */
    private static final Map<JobStatus, Integer> DEFAULT_PROGRESS = new EnumMap<>(JobStatus.class);

    static {
        DEFAULT_PROGRESS.put(JobStatus.BOOKED, 0);
        DEFAULT_PROGRESS.put(JobStatus.VEHICLE_RECEIVED, 10);
        DEFAULT_PROGRESS.put(JobStatus.IN_PROGRESS, 40);
        DEFAULT_PROGRESS.put(JobStatus.WAITING_FOR_PARTS, 50);
        DEFAULT_PROGRESS.put(JobStatus.QUALITY_CHECK, 85);
        DEFAULT_PROGRESS.put(JobStatus.READY_FOR_DELIVERY, 95);
        DEFAULT_PROGRESS.put(JobStatus.DELIVERED, 100);
        DEFAULT_PROGRESS.put(JobStatus.CANCELLED, 0);
    }

    private final JobCardRepository repo;
    private final JobCardServiceLineRepository lines;
    private final JobCardEmployeeRepository assignments;
    private final JobPhotoRepository photos;
    private final ServiceCatalogItemRepository catalogue;
    private final EmployeeRepository employees;
    private final StockMovementRepository stockMovements;
    private final InvoiceRepository invoices;
    private final PaymentRepository payments;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final InventoryService inventory;
    private final DocumentNumberService numbers;
    private final AuditService audit;
    private final CurrentUser currentUser;

    // ------------------------------------------------------------------- payloads

    public record ServiceLineForm(Long serviceId, String description,
                                  BigDecimal quantity, BigDecimal unitPrice) {}

    public record AssignmentForm(Long employeeId, String roleInJob, BigDecimal commissionAmount) {}

    public record JobCardForm(
            Long customerId, Long vehicleId, Long bookingId, String description,
            LocalDate promisedDate, Integer odometerReading, BigDecimal estimatedPrice,
            List<ServiceLineForm> services, List<AssignmentForm> assignments
    ) {}

    public record PartConsumptionForm(Long productId, BigDecimal quantity, String notes) {}

    public record JobCardSummary(
            JobCard jobCard, String customerName, String customerPhone,
            String registrationNo, String vehicleDescription,
            int serviceCount, int photoCount, boolean invoiced, boolean delayed
    ) {}

    public record JobCardDetail(
            JobCard jobCard,
            Customer customer,
            Vehicle vehicle,
            List<JobCardServiceLine> services,
            List<AssignedEmployee> assignedEmployees,
            List<JobPhoto> photos,
            List<StockMovement> partsUsed,
            List<Payment> advances,
            BigDecimal servicesTotal,
            BigDecimal partsCost,
            BigDecimal advanceReceived,
            List<JobStatus> allowedNextStatuses,
            Long invoiceId,
            String invoiceNumber
    ) {}

    public record AssignedEmployee(Long id, Long employeeId, String employeeName,
                                   String employeeCode, String roleInJob,
                                   BigDecimal commissionAmount) {}

    // ------------------------------------------------------------------- reading

    @Transactional(readOnly = true)
    public List<JobCardSummary> list(String query, JobStatus status) {
        List<JobCard> found;
        if (query != null && !query.isBlank()) {
            found = repo.search(query.trim());
        } else if (status != null) {
            found = repo.findByStatusOrderByPromisedDateAsc(status);
        } else {
            found = repo.findAllByOrderByIdDesc();
        }
        // A STAFF user only ever sees work assigned to them.
        if (currentUser.isStaffOnly()) {
            Set<Long> allowed = myAssignedJobIds();
            found = found.stream().filter(j -> allowed.contains(j.getId())).toList();
        }
        return found.stream().map(this::summarise).toList();
    }

    @Transactional(readOnly = true)
    public List<JobCardSummary> board() {
        List<JobCard> active = repo.findByStatusInOrderByPromisedDateAsc(List.of(
                JobStatus.BOOKED, JobStatus.VEHICLE_RECEIVED, JobStatus.IN_PROGRESS,
                JobStatus.WAITING_FOR_PARTS, JobStatus.QUALITY_CHECK, JobStatus.READY_FOR_DELIVERY));
        if (currentUser.isStaffOnly()) {
            Set<Long> allowed = myAssignedJobIds();
            active = active.stream().filter(j -> allowed.contains(j.getId())).toList();
        }
        return active.stream().map(this::summarise).toList();
    }

    @Transactional(readOnly = true)
    public JobCard byId(Long id) {
        JobCard job = repo.findById(id).orElseThrow(() -> ApiException.notFound("Job card", id));
        if (currentUser.isStaffOnly() && !myAssignedJobIds().contains(id)) {
            throw new ApiException(org.springframework.http.HttpStatus.FORBIDDEN, "NOT_ASSIGNED",
                    "This job card is not assigned to you.");
        }
        return job;
    }

    @Transactional(readOnly = true)
    public JobCardDetail detail(Long id) {
        JobCard job = byId(id);
        List<JobCardServiceLine> serviceLines = lines.findByJobCardIdOrderByIdAsc(id);

        List<AssignedEmployee> assigned = new ArrayList<>();
        for (JobCardEmployee a : assignments.findByJobCardIdOrderByIdAsc(id)) {
            Employee e = employees.findById(a.getEmployeeId()).orElse(null);
            assigned.add(new AssignedEmployee(a.getId(), a.getEmployeeId(),
                    e == null ? "(removed)" : e.getName(),
                    e == null ? "" : e.getEmployeeCode(),
                    a.getRoleInJob(), Money.of(a.getCommissionAmount())));
        }

        BigDecimal servicesTotal = serviceLines.stream()
                .map(JobCardServiceLine::getLineTotal)
                .reduce(BigDecimal.ZERO, BigDecimal::add);

        var invoice = invoices.findByJobCardId(id).stream().findFirst();
        List<Payment> advances = payments.findByJobCardIdOrderByIdAsc(id);
        BigDecimal advanceTotal = advances.stream()
                .map(Payment::getAmount)
                .reduce(BigDecimal.ZERO, BigDecimal::add);

        return new JobCardDetail(
                job,
                customers.byId(job.getCustomerId()),
                vehicles.byId(job.getVehicleId()),
                serviceLines,
                assigned,
                photos.findByJobCardIdOrderByIdAsc(id),
                stockMovements.findByJobCardIdOrderByIdAsc(id),
                advances,
                Money.of(servicesTotal),
                Money.of(stockMovements.consumedCostForJob(id)),
                Money.of(advanceTotal),
                List.copyOf(TRANSITIONS.getOrDefault(job.getStatus(), Set.of())),
                invoice.map(i -> i.getId()).orElse(null),
                invoice.map(i -> i.getInvoiceNumber()).orElse(null)
        );
    }

    @Transactional(readOnly = true)
    public List<JobCardSummary> delayed() {
        return repo.findDelayed(LocalDate.now()).stream().map(this::summarise).toList();
    }

    // ------------------------------------------------------------------- writing

    @Transactional
    public JobCard create(JobCardForm form) {
        if (form.customerId() == null || form.vehicleId() == null) {
            throw ApiException.badRequest("A job card needs both a customer and a vehicle.");
        }
        Customer customer = customers.byId(form.customerId());
        Vehicle vehicle = vehicles.byId(form.vehicleId());
        if (!vehicle.getCustomerId().equals(customer.getId())) {
            throw ApiException.badRequest(
                    "That vehicle belongs to a different customer. Pick a vehicle owned by "
                            + customer.getName() + ".");
        }
        if (form.promisedDate() != null && form.promisedDate().isBefore(LocalDate.now())) {
            throw ApiException.badRequest("The promised delivery date cannot be in the past.");
        }

        JobCard job = new JobCard();
        job.setJobNumber(numbers.next(DocumentNumberService.JOB_CARD));
        job.setCustomerId(customer.getId());
        job.setVehicleId(vehicle.getId());
        job.setBookingId(form.bookingId());
        job.setDescription(blankToNull(form.description()));
        job.setStatus(JobStatus.BOOKED);
        job.setPromisedDate(form.promisedDate());
        job.setOdometerReading(form.odometerReading());
        job.setProgressPercent(0);
        job.setCustomerApproved(false);
        job.setCreatedBy(currentUser.username());
        job.setCreatedAt(LocalDateTime.now());
        job.setEstimatedPrice(BigDecimal.ZERO);
        JobCard saved = repo.save(job);

        replaceServiceLines(saved.getId(), form.services());
        replaceAssignments(saved.getId(), form.assignments());
        recalculateEstimate(saved.getId(), form.estimatedPrice());

        audit.record("JOB_CREATED", "JobCard", saved.getId(),
                saved.getJobNumber() + " for " + vehicle.getRegistrationNo());
        return repo.findById(saved.getId()).orElseThrow();
    }

    @Transactional
    public JobCard update(Long id, JobCardForm form) {
        JobCard job = byId(id);
        requireNotTerminal(job, "edited");

        if (form.vehicleId() != null && !form.vehicleId().equals(job.getVehicleId())) {
            Vehicle v = vehicles.byId(form.vehicleId());
            if (!v.getCustomerId().equals(job.getCustomerId())) {
                throw ApiException.badRequest("That vehicle belongs to a different customer.");
            }
            job.setVehicleId(form.vehicleId());
        }
        if (form.description() != null) {
            job.setDescription(blankToNull(form.description()));
        }
        if (form.promisedDate() != null) {
            job.setPromisedDate(form.promisedDate());
        }
        if (form.odometerReading() != null) {
            job.setOdometerReading(form.odometerReading());
        }
        job.setUpdatedAt(LocalDateTime.now());
        repo.save(job);

        if (form.services() != null) {
            replaceServiceLines(id, form.services());
        }
        if (form.assignments() != null) {
            replaceAssignments(id, form.assignments());
        }
        recalculateEstimate(id, form.estimatedPrice());

        audit.record("JOB_UPDATED", "JobCard", id, job.getJobNumber());
        return repo.findById(id).orElseThrow();
    }

    @Transactional
    public JobCard changeStatus(Long id, JobStatus target, String note) {
        JobCard job = byId(id);
        JobStatus from = job.getStatus();
        if (from == target) {
            return job;
        }
        Set<JobStatus> allowed = TRANSITIONS.getOrDefault(from, Set.of());
        if (!allowed.contains(target)) {
            throw ApiException.conflict("A job cannot move from " + pretty(from) + " to "
                    + pretty(target) + ". Allowed from here: "
                    + (allowed.isEmpty() ? "nothing, this job is closed"
                                         : allowed.stream().map(JobCardService::pretty).sorted()
                                                  .reduce((a, b) -> a + ", " + b).orElse("")) + ".");
        }
        if (target == JobStatus.READY_FOR_DELIVERY && !job.isCustomerApproved()) {
            throw ApiException.conflict(
                    "Record the customer's approval before marking this job ready for delivery.");
        }

        job.setStatus(target);
        job.setProgressPercent(DEFAULT_PROGRESS.getOrDefault(target, job.getProgressPercent()));
        if (target == JobStatus.VEHICLE_RECEIVED && job.getReceivedAt() == null) {
            job.setReceivedAt(LocalDateTime.now());
        }
        if (target == JobStatus.DELIVERED) {
            job.setDeliveredAt(LocalDateTime.now());
            job.setProgressPercent(100);
        }
        job.setUpdatedAt(LocalDateTime.now());
        JobCard saved = repo.save(job);

        audit.record("JOB_STATUS_CHANGED", "JobCard", id,
                job.getJobNumber() + ": " + from + " -> " + target
                        + (note == null || note.isBlank() ? "" : " (" + note.trim() + ")"));
        return saved;
    }

    @Transactional
    public JobCard setProgress(Long id, int percent) {
        if (percent < 0 || percent > 100) {
            throw ApiException.badRequest("Progress must be between 0 and 100.");
        }
        JobCard job = byId(id);
        job.setProgressPercent(percent);
        job.setUpdatedAt(LocalDateTime.now());
        return repo.save(job);
    }

    @Transactional
    public JobCard recordApproval(Long id, boolean approved, String note) {
        JobCard job = byId(id);
        job.setCustomerApproved(approved);
        job.setCustomerApprovalNote(blankToNull(note));
        job.setApprovedAt(approved ? LocalDateTime.now() : null);
        job.setUpdatedAt(LocalDateTime.now());
        JobCard saved = repo.save(job);
        audit.record(approved ? "JOB_APPROVED" : "JOB_APPROVAL_WITHDRAWN", "JobCard", id,
                job.getJobNumber() + (note == null ? "" : ": " + note));
        return saved;
    }

    /** Issues parts from stock onto this job. Fails cleanly if stock is short. */
    @Transactional
    public StockMovement consumePart(Long id, PartConsumptionForm form) {
        JobCard job = byId(id);
        requireNotTerminal(job, "issued parts");
        return inventory.consumeForJob(form.productId(), form.quantity(), job.getId(),
                form.notes() == null ? "Issued to " + job.getJobNumber() : form.notes());
    }

    @Transactional
    public StockMovement returnPart(Long id, PartConsumptionForm form) {
        JobCard job = byId(id);
        return inventory.returnFromJob(form.productId(), form.quantity(), job.getId(),
                form.notes() == null ? "Returned from " + job.getJobNumber() : form.notes());
    }

    @Transactional
    public void delete(Long id) {
        JobCard job = byId(id);
        if (!invoices.findByJobCardId(id).isEmpty()) {
            throw ApiException.conflict("This job card has been invoiced and cannot be deleted. "
                    + "Cancel the invoice first, or cancel the job card instead.");
        }
        if (!stockMovements.findByJobCardIdOrderByIdAsc(id).isEmpty()) {
            throw ApiException.conflict("Parts have been issued to this job card. "
                    + "Return them to stock first, or cancel the job card instead.");
        }
        if (!payments.findByJobCardIdOrderByIdAsc(id).isEmpty()) {
            throw ApiException.conflict("An advance has been received against this job card. "
                    + "Cancel the job card instead of deleting it.");
        }
        lines.deleteByJobCardId(id);
        assignments.deleteByJobCardId(id);
        repo.delete(job);
        audit.record("JOB_DELETED", "JobCard", id, job.getJobNumber());
    }

    // ------------------------------------------------------------------ internals

    /** Job ids assigned to the signed-in user, resolved via their employee code. */
    private Set<Long> myAssignedJobIds() {
        String username = currentUser.username();
        return employees.findAllByOrderByNameAsc().stream()
                .filter(e -> username.equalsIgnoreCase(e.getEmployeeCode())
                          || username.equalsIgnoreCase(e.getName()))
                .flatMap(e -> assignments.findByEmployeeId(e.getId()).stream())
                .map(JobCardEmployee::getJobCardId)
                .collect(java.util.stream.Collectors.toSet());
    }

    private void replaceServiceLines(Long jobCardId, List<ServiceLineForm> forms) {
        lines.deleteByJobCardId(jobCardId);
        if (forms == null) {
            return;
        }
        for (ServiceLineForm f : forms) {
            String description = f.description();
            BigDecimal unitPrice = f.unitPrice();
            if (f.serviceId() != null) {
                var cat = catalogue.findById(f.serviceId())
                        .orElseThrow(() -> ApiException.notFound("Service", f.serviceId()));
                if (description == null || description.isBlank()) {
                    description = cat.getName();
                }
                if (unitPrice == null) {
                    unitPrice = cat.getDefaultPrice();
                }
            }
            if (description == null || description.isBlank()) {
                throw ApiException.badRequest("Every service line needs a description.");
            }
            JobCardServiceLine line = new JobCardServiceLine();
            line.setJobCardId(jobCardId);
            line.setServiceId(f.serviceId());
            line.setDescription(description.trim());
            line.setQuantity(Money.qtyOrOne(f.quantity()));
            line.setUnitPrice(Money.of(unitPrice));
            line.setLineTotal(Money.lineTotal(f.quantity(), unitPrice));
            line.setCompleted(false);
            lines.save(line);
        }
    }

    private void replaceAssignments(Long jobCardId, List<AssignmentForm> forms) {
        assignments.deleteByJobCardId(jobCardId);
        if (forms == null) {
            return;
        }
        for (AssignmentForm f : forms) {
            if (f.employeeId() == null) {
                continue;
            }
            Employee e = employees.findById(f.employeeId())
                    .orElseThrow(() -> ApiException.notFound("Employee", f.employeeId()));
            if (assignments.existsByJobCardIdAndEmployeeId(jobCardId, e.getId())) {
                continue;
            }
            JobCardEmployee a = new JobCardEmployee();
            a.setJobCardId(jobCardId);
            a.setEmployeeId(e.getId());
            a.setRoleInJob(f.roleInJob());
            a.setCommissionAmount(Money.of(f.commissionAmount()));
            assignments.save(a);
        }
    }

    /**
     * The estimate is the sum of the service lines unless the user typed an
     * explicit figure, which wins (shops often quote a round number).
     */
    private void recalculateEstimate(Long jobCardId, BigDecimal explicitEstimate) {
        JobCard job = repo.findById(jobCardId).orElseThrow();
        if (explicitEstimate != null && Money.isPositive(explicitEstimate)) {
            job.setEstimatedPrice(Money.of(explicitEstimate));
        } else {
            BigDecimal sum = lines.findByJobCardIdOrderByIdAsc(jobCardId).stream()
                    .map(JobCardServiceLine::getLineTotal)
                    .reduce(BigDecimal.ZERO, BigDecimal::add);
            job.setEstimatedPrice(Money.of(sum));
        }
        repo.save(job);
    }

    private void requireNotTerminal(JobCard job, String what) {
        if (job.getStatus() == JobStatus.DELIVERED) {
            throw ApiException.conflict("Job " + job.getJobNumber()
                    + " has been delivered and can no longer be " + what + ".");
        }
        if (job.getStatus() == JobStatus.CANCELLED) {
            throw ApiException.conflict("Job " + job.getJobNumber()
                    + " is cancelled. Re-open it before it can be " + what + ".");
        }
    }

    private JobCardSummary summarise(JobCard job) {
        Customer c = customers.byId(job.getCustomerId());
        Vehicle v = vehicles.byId(job.getVehicleId());
        boolean delayed = job.getPromisedDate() != null
                && job.getPromisedDate().isBefore(LocalDate.now())
                && job.getStatus() != JobStatus.DELIVERED
                && job.getStatus() != JobStatus.CANCELLED;
        String vehicleDescription = String.join(" ",
                v.getBrand() == null ? "" : v.getBrand(),
                v.getModel() == null ? "" : v.getModel()).trim();
        return new JobCardSummary(
                job, c.getName(), c.getPhone(), v.getRegistrationNo(),
                vehicleDescription.isEmpty() ? "Vehicle" : vehicleDescription,
                lines.findByJobCardIdOrderByIdAsc(job.getId()).size(),
                photos.findByJobCardIdOrderByIdAsc(job.getId()).size(),
                !invoices.findByJobCardId(job.getId()).isEmpty(),
                delayed);
    }

    static String pretty(JobStatus s) {
        return s.name().charAt(0) + s.name().substring(1).toLowerCase().replace('_', ' ');
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
