package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Attendance;
import com.torquebay.workshop.domain.AttendanceStatus;
import com.torquebay.workshop.domain.Employee;
import com.torquebay.workshop.domain.Incentive;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobCardEmployee;
import com.torquebay.workshop.domain.JobStatus;
import com.torquebay.workshop.domain.LeaveRequest;
import com.torquebay.workshop.domain.LeaveStatus;
import com.torquebay.workshop.domain.SalaryAdvance;
import com.torquebay.workshop.repo.AttendanceRepository;
import com.torquebay.workshop.repo.EmployeeRepository;
import com.torquebay.workshop.repo.IncentiveRepository;
import com.torquebay.workshop.repo.JobCardEmployeeRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.LeaveRequestRepository;
import com.torquebay.workshop.repo.SalaryAdvanceRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.YearMonth;
import java.util.ArrayList;
import java.util.List;

/** Staff records, attendance, leave, commission, advances and the salary run. */
@Service
@RequiredArgsConstructor
public class EmployeeService {

    private final EmployeeRepository repo;
    private final AttendanceRepository attendance;
    private final LeaveRequestRepository leaves;
    private final SalaryAdvanceRepository advances;
    private final IncentiveRepository incentives;
    private final JobCardEmployeeRepository assignments;
    private final JobCardRepository jobCards;
    private final DocumentNumberService numbers;
    private final AuditService audit;

    public record EmployeeForm(String employeeCode, String name, String phone, String designation,
                               LocalDate joinDate, BigDecimal monthlySalary,
                               BigDecimal commissionPercent, String address, String notes,
                               Boolean active) {}

    public record AttendanceForm(Long employeeId, LocalDate attendanceDate, AttendanceStatus status,
                                 String checkIn, String checkOut, String notes) {}

    public record LeaveForm(Long employeeId, LocalDate fromDate, LocalDate toDate, String reason) {}

    public record AdvanceForm(Long employeeId, BigDecimal amount, LocalDate advanceDate, String notes) {}

    public record IncentiveForm(Long employeeId, BigDecimal amount, LocalDate incentiveDate, String reason) {}

    public record EmployeeDetail(Employee employee, List<Attendance> recentAttendance,
                                 List<LeaveRequest> leaveRequests, List<SalaryAdvance> advances,
                                 List<Incentive> incentives, List<AssignedJob> assignedJobs,
                                 BigDecimal unsettledAdvance, BigDecimal commissionThisMonth) {}

    public record AssignedJob(Long jobCardId, String jobNumber, String status,
                              String roleInJob, BigDecimal commissionAmount,
                              LocalDate promisedDate) {}

    /** One row of the monthly salary report. */
    public record SalarySlip(Long employeeId, String employeeCode, String employeeName,
                             int year, int month, BigDecimal baseSalary,
                             long daysPresent, long daysHalf, long daysAbsent, long daysLeave,
                             int workingDays, BigDecimal earnedSalary,
                             BigDecimal commission, BigDecimal incentive,
                             BigDecimal advanceDeducted, BigDecimal netPayable) {}

    public record PerformanceRow(Long employeeId, String employeeName, long jobsAssigned,
                                 long jobsDelivered, BigDecimal commissionEarned) {}

    // ------------------------------------------------------------------ employees

    @Transactional(readOnly = true)
    public List<Employee> list(boolean activeOnly) {
        return activeOnly ? repo.findByActiveTrueOrderByNameAsc() : repo.findAllByOrderByNameAsc();
    }

    @Transactional(readOnly = true)
    public Employee byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Employee", id));
    }

    @Transactional(readOnly = true)
    public EmployeeDetail detail(Long id) {
        Employee e = byId(id);
        LocalDate today = LocalDate.now();
        YearMonth thisMonth = YearMonth.from(today);

        List<AssignedJob> jobs = new ArrayList<>();
        BigDecimal commissionThisMonth = BigDecimal.ZERO;
        for (JobCardEmployee a : assignments.findByEmployeeId(id)) {
            JobCard job = jobCards.findById(a.getJobCardId()).orElse(null);
            if (job == null) {
                continue;
            }
            jobs.add(new AssignedJob(job.getId(), job.getJobNumber(), job.getStatus().name(),
                    a.getRoleInJob(), Money.of(a.getCommissionAmount()), job.getPromisedDate()));
            if (job.getDeliveredAt() != null
                    && YearMonth.from(job.getDeliveredAt().toLocalDate()).equals(thisMonth)) {
                commissionThisMonth = Money.add(commissionThisMonth, a.getCommissionAmount());
            }
        }

        return new EmployeeDetail(e,
                attendance.findByEmployeeIdAndAttendanceDateBetweenOrderByAttendanceDateAsc(
                        id, today.minusDays(45), today),
                leaves.findByEmployeeIdOrderByIdDesc(id),
                advances.findByEmployeeIdOrderByIdDesc(id),
                incentives.findByEmployeeIdOrderByIdDesc(id),
                jobs,
                Money.of(advances.unsettledFor(id)),
                commissionThisMonth);
    }

    @Transactional
    public Employee create(EmployeeForm form) {
        if (form.name() == null || form.name().isBlank()) {
            throw ApiException.badRequest("Please enter the employee's name.");
        }
        Employee e = new Employee();
        String code = form.employeeCode();
        if (code == null || code.isBlank()) {
            code = numbers.next(DocumentNumberService.EMPLOYEE);
        } else {
            code = code.trim().toUpperCase();
            if (repo.findByEmployeeCode(code).isPresent()) {
                throw ApiException.conflict("Employee code " + code + " is already in use.");
            }
        }
        e.setEmployeeCode(code);
        apply(e, form);
        e.setCreatedAt(LocalDateTime.now());
        Employee saved = repo.save(e);
        audit.record("EMPLOYEE_CREATED", "Employee", saved.getId(),
                saved.getEmployeeCode() + " " + saved.getName());
        return saved;
    }

    @Transactional
    public Employee update(Long id, EmployeeForm form) {
        if (form.name() == null || form.name().isBlank()) {
            throw ApiException.badRequest("Please enter the employee's name.");
        }
        Employee e = byId(id);
        apply(e, form);
        Employee saved = repo.save(e);
        audit.record("EMPLOYEE_UPDATED", "Employee", id, saved.getName());
        return saved;
    }

    @Transactional
    public void delete(Long id) {
        Employee e = byId(id);
        if (!assignments.findByEmployeeId(id).isEmpty()) {
            e.setActive(false);
            repo.save(e);
            audit.record("EMPLOYEE_DEACTIVATED", "Employee", id,
                    e.getName() + " has job history, so the record was deactivated");
            return;
        }
        repo.delete(e);
        audit.record("EMPLOYEE_DELETED", "Employee", id, e.getName());
    }

    // ------------------------------------------------------------------ attendance

    @Transactional
    public Attendance markAttendance(AttendanceForm form) {
        Employee e = byId(form.employeeId());
        LocalDate date = form.attendanceDate() == null ? LocalDate.now() : form.attendanceDate();
        if (date.isAfter(LocalDate.now())) {
            throw ApiException.badRequest("Attendance cannot be marked for a future date.");
        }
        if (form.status() == null) {
            throw ApiException.badRequest("Please choose the attendance status.");
        }

        // Upsert, so correcting a mistake does not need a delete first.
        Attendance a = attendance.findByEmployeeIdAndAttendanceDate(e.getId(), date)
                .orElseGet(Attendance::new);
        a.setEmployeeId(e.getId());
        a.setAttendanceDate(date);
        a.setStatus(form.status());
        a.setCheckIn(blankToNull(form.checkIn()));
        a.setCheckOut(blankToNull(form.checkOut()));
        a.setNotes(blankToNull(form.notes()));
        Attendance saved = attendance.save(a);
        audit.record("ATTENDANCE_MARKED", "Employee", e.getId(),
                e.getName() + " " + date + " " + form.status());
        return saved;
    }

    @Transactional(readOnly = true)
    public List<Attendance> attendanceOn(LocalDate date) {
        return attendance.findByAttendanceDateOrderByEmployeeIdAsc(date);
    }

    @Transactional(readOnly = true)
    public List<Attendance> attendanceFor(Long employeeId, LocalDate from, LocalDate to) {
        return attendance.findByEmployeeIdAndAttendanceDateBetweenOrderByAttendanceDateAsc(
                employeeId, from, to);
    }

    // ---------------------------------------------------------------------- leave

    @Transactional
    public LeaveRequest requestLeave(LeaveForm form) {
        Employee e = byId(form.employeeId());
        if (form.fromDate() == null || form.toDate() == null) {
            throw ApiException.badRequest("Please enter both leave dates.");
        }
        if (form.toDate().isBefore(form.fromDate())) {
            throw ApiException.badRequest("The leave end date cannot be before the start date.");
        }
        LeaveRequest r = new LeaveRequest();
        r.setEmployeeId(e.getId());
        r.setFromDate(form.fromDate());
        r.setToDate(form.toDate());
        r.setReason(blankToNull(form.reason()));
        r.setStatus(LeaveStatus.PENDING);
        r.setCreatedAt(LocalDateTime.now());
        LeaveRequest saved = leaves.save(r);
        audit.record("LEAVE_REQUESTED", "Employee", e.getId(),
                e.getName() + " " + form.fromDate() + " to " + form.toDate());
        return saved;
    }

    @Transactional
    public LeaveRequest decideLeave(Long id, LeaveStatus decision, String decidedBy) {
        if (decision != LeaveStatus.APPROVED && decision != LeaveStatus.REJECTED) {
            throw ApiException.badRequest("A leave request can only be approved or rejected.");
        }
        LeaveRequest r = leaves.findById(id)
                .orElseThrow(() -> ApiException.notFound("Leave request", id));
        if (r.getStatus() != LeaveStatus.PENDING) {
            throw ApiException.conflict("That leave request has already been "
                    + r.getStatus().name().toLowerCase() + ".");
        }
        r.setStatus(decision);
        r.setDecidedBy(decidedBy);
        r.setDecidedAt(LocalDateTime.now());
        LeaveRequest saved = leaves.save(r);

        // An approved leave fills in the attendance register automatically.
        if (decision == LeaveStatus.APPROVED) {
            for (LocalDate d = r.getFromDate(); !d.isAfter(r.getToDate()); d = d.plusDays(1)) {
                if (d.isAfter(LocalDate.now())) {
                    continue;
                }
                Attendance a = attendance.findByEmployeeIdAndAttendanceDate(r.getEmployeeId(), d)
                        .orElseGet(Attendance::new);
                a.setEmployeeId(r.getEmployeeId());
                a.setAttendanceDate(d);
                a.setStatus(AttendanceStatus.LEAVE);
                a.setNotes("Approved leave");
                attendance.save(a);
            }
        }
        audit.record("LEAVE_" + decision.name(), "Employee", r.getEmployeeId(),
                "Leave " + r.getFromDate() + " to " + r.getToDate() + " " + decision);
        return saved;
    }

    @Transactional(readOnly = true)
    public List<LeaveRequest> leaveRequests(LeaveStatus status) {
        return status == null ? leaves.findAllByOrderByIdDesc()
                              : leaves.findByStatusOrderByIdDesc(status);
    }

    // ------------------------------------------------------------- advances, etc.

    @Transactional
    public SalaryAdvance giveAdvance(AdvanceForm form) {
        Employee e = byId(form.employeeId());
        if (!Money.isPositive(form.amount())) {
            throw ApiException.badRequest("Please enter an amount greater than zero.");
        }
        SalaryAdvance a = new SalaryAdvance();
        a.setEmployeeId(e.getId());
        a.setAmount(Money.of(form.amount()));
        a.setAdvanceDate(form.advanceDate() == null ? LocalDate.now() : form.advanceDate());
        a.setSettled(false);
        a.setNotes(blankToNull(form.notes()));
        a.setCreatedAt(LocalDateTime.now());
        SalaryAdvance saved = advances.save(a);
        audit.record("SALARY_ADVANCE", "Employee", e.getId(),
                Money.formatIndian(a.getAmount()) + " advanced to " + e.getName());
        return saved;
    }

    @Transactional
    public Incentive giveIncentive(IncentiveForm form) {
        Employee e = byId(form.employeeId());
        if (!Money.isPositive(form.amount())) {
            throw ApiException.badRequest("Please enter an amount greater than zero.");
        }
        Incentive i = new Incentive();
        i.setEmployeeId(e.getId());
        i.setAmount(Money.of(form.amount()));
        i.setIncentiveDate(form.incentiveDate() == null ? LocalDate.now() : form.incentiveDate());
        i.setReason(blankToNull(form.reason()));
        i.setCreatedAt(LocalDateTime.now());
        Incentive saved = incentives.save(i);
        audit.record("INCENTIVE_GIVEN", "Employee", e.getId(),
                Money.formatIndian(i.getAmount()) + " to " + e.getName());
        return saved;
    }

    // --------------------------------------------------------------- salary report

    /**
     * Monthly salary run.
     *
     * Earned salary is pro-rated on attendance: present and holiday count as a
     * full day, half day as half, approved leave as a full day, absent as zero.
     * Commission comes from job cards delivered inside the month. Unsettled
     * advances are deducted, capped at the net so a slip never goes negative.
     */
    @Transactional(readOnly = true)
    public List<SalarySlip> salaryReport(int year, int month) {
        YearMonth ym = YearMonth.of(year, month);
        LocalDate from = ym.atDay(1);
        LocalDate to = ym.atEndOfMonth();
        int daysInMonth = ym.lengthOfMonth();

        List<SalarySlip> slips = new ArrayList<>();
        for (Employee e : repo.findAllByOrderByNameAsc()) {
            long present = attendance.countByEmployeeIdAndAttendanceDateBetweenAndStatus(
                    e.getId(), from, to, AttendanceStatus.PRESENT);
            long half = attendance.countByEmployeeIdAndAttendanceDateBetweenAndStatus(
                    e.getId(), from, to, AttendanceStatus.HALF_DAY);
            long absent = attendance.countByEmployeeIdAndAttendanceDateBetweenAndStatus(
                    e.getId(), from, to, AttendanceStatus.ABSENT);
            long onLeave = attendance.countByEmployeeIdAndAttendanceDateBetweenAndStatus(
                    e.getId(), from, to, AttendanceStatus.LEAVE);
            long holiday = attendance.countByEmployeeIdAndAttendanceDateBetweenAndStatus(
                    e.getId(), from, to, AttendanceStatus.HOLIDAY);

            BigDecimal base = Money.of(e.getMonthlySalary());
            long marked = present + half + absent + onLeave + holiday;

            // Nothing marked at all: pay the full salary rather than zero, since an
            // empty register means the owner is not using attendance, not that
            // nobody turned up.
            BigDecimal earned;
            if (marked == 0) {
                earned = base;
            } else {
                BigDecimal payableDays = BigDecimal.valueOf(present + onLeave + holiday)
                        .add(BigDecimal.valueOf(half).multiply(new BigDecimal("0.5")));
                earned = Money.of(base.multiply(payableDays)
                        .divide(BigDecimal.valueOf(daysInMonth), 6, java.math.RoundingMode.HALF_UP));
            }

            BigDecimal commission = BigDecimal.ZERO;
            for (JobCardEmployee a : assignments.findByEmployeeId(e.getId())) {
                JobCard job = jobCards.findById(a.getJobCardId()).orElse(null);
                if (job != null && job.getStatus() == JobStatus.DELIVERED
                        && job.getDeliveredAt() != null
                        && YearMonth.from(job.getDeliveredAt().toLocalDate()).equals(ym)) {
                    commission = Money.add(commission, a.getCommissionAmount());
                }
            }

            BigDecimal incentiveTotal = incentives
                    .findByEmployeeIdAndIncentiveDateBetween(e.getId(), from, to).stream()
                    .map(Incentive::getAmount)
                    .reduce(BigDecimal.ZERO, Money::add);

            BigDecimal gross = Money.add(Money.add(earned, commission), incentiveTotal);
            BigDecimal unsettled = Money.of(advances.unsettledFor(e.getId()));
            BigDecimal deduct = unsettled.compareTo(gross) > 0 ? gross : unsettled;

            slips.add(new SalarySlip(e.getId(), e.getEmployeeCode(), e.getName(), year, month,
                    base, present, half, absent, onLeave, daysInMonth,
                    earned, commission, incentiveTotal, deduct,
                    Money.subtract(gross, deduct)));
        }
        return slips;
    }

    /** Employee performance for the reports screen. */
    @Transactional(readOnly = true)
    public List<PerformanceRow> performance(LocalDate from, LocalDate to) {
        List<PerformanceRow> rows = new ArrayList<>();
        for (Employee e : repo.findAllByOrderByNameAsc()) {
            long assigned = 0;
            long delivered = 0;
            BigDecimal commission = BigDecimal.ZERO;
            for (JobCardEmployee a : assignments.findByEmployeeId(e.getId())) {
                JobCard job = jobCards.findById(a.getJobCardId()).orElse(null);
                if (job == null || job.getCreatedAt() == null) {
                    continue;
                }
                LocalDate created = job.getCreatedAt().toLocalDate();
                if (created.isBefore(from) || created.isAfter(to)) {
                    continue;
                }
                assigned++;
                if (job.getStatus() == JobStatus.DELIVERED) {
                    delivered++;
                    commission = Money.add(commission, a.getCommissionAmount());
                }
            }
            if (assigned > 0) {
                rows.add(new PerformanceRow(e.getId(), e.getName(), assigned, delivered, commission));
            }
        }
        rows.sort((a, b) -> Long.compare(b.jobsDelivered(), a.jobsDelivered()));
        return rows;
    }

    @Transactional
    public void settleAdvances(Long employeeId) {
        Employee e = byId(employeeId);
        List<SalaryAdvance> open = advances.findByEmployeeIdOrderByIdDesc(employeeId).stream()
                .filter(a -> !a.isSettled())
                .toList();
        open.forEach(a -> {
            a.setSettled(true);
            advances.save(a);
        });
        audit.record("ADVANCES_SETTLED", "Employee", employeeId,
                open.size() + " advance(s) marked settled for " + e.getName());
    }

    @Transactional(readOnly = true)
    public List<String> designations() {
        return List.of("Wrap Technician", "Sticker Artist", "Auto Electrician", "Detailer",
                "Helper", "Workshop Supervisor", "Service Advisor", "Accountant", "Other");
    }

    private void apply(Employee e, EmployeeForm f) {
        e.setName(f.name().trim());
        e.setPhone(blankToNull(f.phone()));
        e.setDesignation(blankToNull(f.designation()));
        e.setJoinDate(f.joinDate());
        e.setMonthlySalary(Money.of(f.monthlySalary()));
        BigDecimal pct = Money.nz(f.commissionPercent());
        if (Money.isNegative(pct) || pct.compareTo(new BigDecimal("100")) > 0) {
            throw ApiException.badRequest("The commission percentage must be between 0 and 100.");
        }
        e.setCommissionPercent(pct);
        e.setAddress(blankToNull(f.address()));
        e.setNotes(blankToNull(f.notes()));
        e.setActive(f.active() == null || f.active());
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
