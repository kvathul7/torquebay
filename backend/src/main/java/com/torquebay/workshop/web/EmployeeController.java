package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Attendance;
import com.torquebay.workshop.domain.Employee;
import com.torquebay.workshop.domain.Incentive;
import com.torquebay.workshop.domain.LeaveRequest;
import com.torquebay.workshop.domain.LeaveStatus;
import com.torquebay.workshop.domain.SalaryAdvance;
import com.torquebay.workshop.service.CurrentUser;
import com.torquebay.workshop.service.EmployeeService;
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
@RequestMapping("/api")
@RequiredArgsConstructor
public class EmployeeController {

    private final EmployeeService employees;
    private final CurrentUser currentUser;

    public record LeaveDecision(LeaveStatus decision) {}

    /** MANAGER needs the staff list to assign work; only ADMIN may edit records. */
    @GetMapping("/employees")
    @PreAuthorize("hasRole('MANAGER')")
    public List<Employee> list(@RequestParam(defaultValue = "true") boolean activeOnly) {
        return employees.list(activeOnly);
    }

    @GetMapping("/employees/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public EmployeeService.EmployeeDetail detail(@PathVariable Long id) {
        return employees.detail(id);
    }

    @PostMapping("/employees")
    @PreAuthorize("hasRole('ADMIN')")
    public Employee create(@RequestBody EmployeeService.EmployeeForm form) {
        return employees.create(form);
    }

    @PutMapping("/employees/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Employee update(@PathVariable Long id,
                           @RequestBody EmployeeService.EmployeeForm form) {
        return employees.update(id, form);
    }

    @DeleteMapping("/employees/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        employees.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/employees/designations")
    @PreAuthorize("hasRole('MANAGER')")
    public List<String> designations() {
        return employees.designations();
    }

    // -------------------------------------------------------------- attendance

    @GetMapping("/attendance")
    @PreAuthorize("hasRole('MANAGER')")
    public List<Attendance> attendance(
            @RequestParam(required = false) Long employeeId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        if (employeeId != null && from != null && to != null) {
            return employees.attendanceFor(employeeId, from, to);
        }
        return employees.attendanceOn(date == null ? LocalDate.now() : date);
    }

    @PostMapping("/attendance")
    @PreAuthorize("hasRole('MANAGER')")
    public Attendance mark(@RequestBody EmployeeService.AttendanceForm form) {
        return employees.markAttendance(form);
    }

    // ------------------------------------------------------------------- leave

    @GetMapping("/leaves")
    @PreAuthorize("hasRole('MANAGER')")
    public List<LeaveRequest> leaves(@RequestParam(required = false) LeaveStatus status) {
        return employees.leaveRequests(status);
    }

    @PostMapping("/leaves")
    @PreAuthorize("hasRole('MANAGER')")
    public LeaveRequest request(@RequestBody EmployeeService.LeaveForm form) {
        return employees.requestLeave(form);
    }

    @PostMapping("/leaves/{id}/decide")
    @PreAuthorize("hasRole('ADMIN')")
    public LeaveRequest decide(@PathVariable Long id, @RequestBody LeaveDecision body) {
        return employees.decideLeave(id, body.decision(), currentUser.username());
    }

    // ------------------------------------------------------- advances, salary

    @PostMapping("/salary-advances")
    @PreAuthorize("hasRole('ADMIN')")
    public SalaryAdvance advance(@RequestBody EmployeeService.AdvanceForm form) {
        return employees.giveAdvance(form);
    }

    @PostMapping("/incentives")
    @PreAuthorize("hasRole('ADMIN')")
    public Incentive incentive(@RequestBody EmployeeService.IncentiveForm form) {
        return employees.giveIncentive(form);
    }

    @PostMapping("/employees/{id}/settle-advances")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> settle(@PathVariable Long id) {
        employees.settleAdvances(id);
        return Map.of("settled", true);
    }

    /** Monthly salary run: pro-rated pay, commission, incentives, advances deducted. */
    @GetMapping("/salary-report")
    @PreAuthorize("hasRole('ADMIN')")
    public List<EmployeeService.SalarySlip> salaryReport(@RequestParam int year,
                                                         @RequestParam int month) {
        return employees.salaryReport(year, month);
    }

    @GetMapping("/employee-performance")
    @PreAuthorize("hasRole('MANAGER')")
    public List<EmployeeService.PerformanceRow> performance(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return employees.performance(from, to);
    }
}
