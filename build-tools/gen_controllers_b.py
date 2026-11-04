"""Generates the job card / booking / quotation / invoice / payment / employee controllers."""
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "backend/src/main/java/com/torquebay/workshop/web"

FILES = {}

FILES["JobCardController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobPhoto;
import com.torquebay.workshop.domain.JobStatus;
import com.torquebay.workshop.domain.PhotoType;
import com.torquebay.workshop.domain.StockMovement;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.CustomerService;
import com.torquebay.workshop.service.JobCardService;
import com.torquebay.workshop.service.JobPhotoService;
import com.torquebay.workshop.service.VehicleService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.core.io.FileSystemResource;
import org.springframework.core.io.Resource;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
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
import org.springframework.web.multipart.MultipartFile;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/job-cards")
@RequiredArgsConstructor
public class JobCardController {

    private final JobCardService jobCards;
    private final JobPhotoService photos;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final PdfService pdf;

    public record StatusChange(JobStatus status, String note) {}

    public record ApprovalRequest(Boolean approved, String note) {}

    public record ProgressRequest(Integer progressPercent) {}

    /** STAFF see only jobs assigned to them; the service applies that filter. */
    @GetMapping
    public List<JobCardService.JobCardSummary> list(@RequestParam(required = false) String q,
                                                    @RequestParam(required = false) JobStatus status) {
        return jobCards.list(q, status);
    }

    /** Active jobs for the workshop board. */
    @GetMapping("/board")
    public List<JobCardService.JobCardSummary> board() {
        return jobCards.board();
    }

    @GetMapping("/delayed")
    public List<JobCardService.JobCardSummary> delayed() {
        return jobCards.delayed();
    }

    @GetMapping("/{id}")
    public JobCardService.JobCardDetail detail(@PathVariable Long id) {
        return jobCards.detail(id);
    }

    @PostMapping
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard create(@RequestBody JobCardService.JobCardForm form) {
        return jobCards.create(form);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard update(@PathVariable Long id, @RequestBody JobCardService.JobCardForm form) {
        return jobCards.update(id, form);
    }

    /** Status moves are open to STAFF: updating their own work is the point. */
    @PostMapping("/{id}/status")
    public JobCard changeStatus(@PathVariable Long id, @RequestBody StatusChange body) {
        return jobCards.changeStatus(id, body.status(), body.note());
    }

    @PostMapping("/{id}/progress")
    public JobCard progress(@PathVariable Long id, @RequestBody ProgressRequest body) {
        return jobCards.setProgress(id, body.progressPercent() == null ? 0 : body.progressPercent());
    }

    @PostMapping("/{id}/approval")
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard approval(@PathVariable Long id, @RequestBody ApprovalRequest body) {
        return jobCards.recordApproval(id, Boolean.TRUE.equals(body.approved()), body.note());
    }

    @PostMapping("/{id}/consume-part")
    public StockMovement consumePart(@PathVariable Long id,
                                     @RequestBody JobCardService.PartConsumptionForm form) {
        return jobCards.consumePart(id, form);
    }

    @PostMapping("/{id}/return-part")
    @PreAuthorize("hasRole('MANAGER')")
    public StockMovement returnPart(@PathVariable Long id,
                                    @RequestBody JobCardService.PartConsumptionForm form) {
        return jobCards.returnPart(id, form);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        jobCards.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/statuses")
    public List<Map<String, String>> statuses() {
        return java.util.Arrays.stream(JobStatus.values())
                .map(s -> Map.of("value", s.name(), "label", PdfService.pretty(s.name())))
                .toList();
    }

    // ------------------------------------------------------------------- photos

    @GetMapping("/{id}/photos")
    public List<JobPhoto> listPhotos(@PathVariable Long id) {
        return photos.forJob(id);
    }

    @PostMapping("/{id}/photos")
    public JobPhoto upload(@PathVariable Long id,
                           @RequestParam PhotoType type,
                           @RequestParam("file") MultipartFile file,
                           @RequestParam(required = false) String caption) {
        return photos.upload(id, type, file, caption);
    }

    @GetMapping("/photos/{photoId}/file")
    public ResponseEntity<Resource> photoFile(@PathVariable Long photoId) {
        JobPhoto photo = photos.byId(photoId);
        FileSystemResource resource = new FileSystemResource(photos.fileFor(photoId));
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType(
                        photo.getContentType() == null ? "application/octet-stream"
                                                       : photo.getContentType()))
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.inline()
                        .filename(photo.getOriginalName() == null ? "photo" : photo.getOriginalName())
                        .build().toString())
                .body(resource);
    }

    @DeleteMapping("/photos/{photoId}")
    @PreAuthorize("hasRole('MANAGER')")
    public Map<String, Object> deletePhoto(@PathVariable Long photoId) {
        photos.delete(photoId);
        return Map.of("deleted", true);
    }

    // ---------------------------------------------------------------------- pdf

    /** Printable job card for the customer to sign. */
    @GetMapping("/{id}/pdf")
    public ResponseEntity<Resource> jobCardPdf(@PathVariable Long id) {
        JobCardService.JobCardDetail detail = jobCards.detail(id);
        byte[] bytes = pdf.jobCard(new PdfService.JobCardDocument(
                detail.jobCard(),
                detail.customer(),
                detail.vehicle(),
                detail.services(),
                detail.assignedEmployees().stream()
                        .map(JobCardService.AssignedEmployee::employeeName).toList()));
        return download(bytes, detail.jobCard().getJobNumber() + "-job-card.pdf");
    }

    static ResponseEntity<Resource> download(byte[] bytes, String filename) {
        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_PDF)
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.inline()
                        .filename(filename).build().toString())
                .contentLength(bytes.length)
                .body(new ByteArrayResource(bytes));
    }
}
'''

FILES["BookingController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Booking;
import com.torquebay.workshop.domain.BookingStatus;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.service.BookingService;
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
@RequestMapping("/api/bookings")
@RequiredArgsConstructor
public class BookingController {

    private final BookingService bookings;

    public record StatusChange(BookingStatus status, String note) {}

    public record FollowUpRequest(
            @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate followUpDate, String note) {}

    @GetMapping
    public List<Booking> list(@RequestParam(required = false) BookingStatus status,
                              @RequestParam(required = false)
                              @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date) {
        return date != null ? bookings.onDate(date) : bookings.list(status);
    }

    @GetMapping("/{id}")
    public Booking one(@PathVariable Long id) {
        return bookings.byId(id);
    }

    /** Slot availability for one day, so the UI can stop double booking. */
    @GetMapping("/schedule")
    public BookingService.DaySchedule schedule(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date) {
        return bookings.schedule(date);
    }

    @GetMapping("/calendar")
    public List<Booking> calendar(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return bookings.between(from, to);
    }

    @GetMapping("/follow-ups")
    public List<Booking> followUps() {
        return bookings.followUpsDue();
    }

    @GetMapping("/slots")
    public List<String> slots() {
        return bookings.slots();
    }

    @PostMapping
    @PreAuthorize("hasRole('MANAGER')")
    public Booking create(@RequestBody BookingService.BookingForm form) {
        return bookings.create(form);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public Booking update(@PathVariable Long id, @RequestBody BookingService.BookingForm form) {
        return bookings.update(id, form);
    }

    @PostMapping("/{id}/status")
    @PreAuthorize("hasRole('MANAGER')")
    public Booking changeStatus(@PathVariable Long id, @RequestBody StatusChange body) {
        return bookings.changeStatus(id, body.status(), body.note());
    }

    @PostMapping("/{id}/follow-up")
    @PreAuthorize("hasRole('MANAGER')")
    public Booking followUp(@PathVariable Long id, @RequestBody FollowUpRequest body) {
        return bookings.setFollowUp(id, body.followUpDate(), body.note());
    }

    /** Creates or reuses the customer and vehicle, then opens a job card. */
    @PostMapping("/{id}/convert")
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard convert(@PathVariable Long id, @RequestBody BookingService.ConvertForm form) {
        return bookings.convertToJobCard(id, form);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public Map<String, Object> delete(@PathVariable Long id) {
        bookings.delete(id);
        return Map.of("deleted", true);
    }
}
'''

FILES["QuotationController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Quotation;
import com.torquebay.workshop.domain.QuotationStatus;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.QuotationService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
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
import org.springframework.http.ResponseEntity;

import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/quotations")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class QuotationController {

    private final QuotationService quotations;
    private final PdfService pdf;

    public record StatusChange(QuotationStatus status, String note) {}

    @GetMapping
    public List<QuotationService.QuotationSummary> list(
            @RequestParam(required = false) QuotationStatus status) {
        return quotations.list(status);
    }

    @GetMapping("/{id}")
    public QuotationService.QuotationDetail detail(@PathVariable Long id) {
        return quotations.detail(id);
    }

    /** Pre-fills a quotation from the services already on a job card. */
    @GetMapping("/draft-from-job/{jobCardId}")
    public QuotationService.QuotationForm draftFromJob(@PathVariable Long jobCardId,
                                                       @RequestParam Long customerId,
                                                       @RequestParam(required = false) Long vehicleId) {
        return quotations.draftFromJobCard(jobCardId, customerId, vehicleId);
    }

    @PostMapping
    public Quotation create(@RequestBody QuotationService.QuotationForm form) {
        return quotations.create(form);
    }

    @PutMapping("/{id}")
    public Quotation update(@PathVariable Long id,
                            @RequestBody QuotationService.QuotationForm form) {
        return quotations.update(id, form);
    }

    @PostMapping("/{id}/status")
    public Quotation changeStatus(@PathVariable Long id, @RequestBody StatusChange body) {
        return quotations.changeStatus(id, body.status(), body.note());
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        quotations.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/{id}/pdf")
    public ResponseEntity<Resource> quotationPdf(@PathVariable Long id) {
        QuotationService.QuotationDetail d = quotations.detail(id);
        byte[] bytes = pdf.quotation(new PdfService.QuotationDocument(
                d.quotation(), d.customer(), d.vehicle(), d.items()));
        return JobCardController.download(bytes,
                d.quotation().getQuotationNumber() + "-quotation.pdf");
    }

    @PostMapping("/expire-stale")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> expireStale() {
        return Map.of("expired", quotations.expireStale());
    }
}
'''

FILES["InvoiceController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceStatus;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.InvoiceService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ResponseEntity;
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
@RequestMapping("/api/invoices")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class InvoiceController {

    private final InvoiceService invoices;
    private final PdfService pdf;

    public record ConvertRequest(Boolean deductStock,
                                 @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate invoiceDate) {}

    public record CancelRequest(String reason) {}

    @GetMapping
    public List<InvoiceService.InvoiceSummary> list(@RequestParam(required = false) String q,
                                                    @RequestParam(required = false) InvoiceStatus status) {
        return invoices.list(q, status);
    }

    @GetMapping("/outstanding")
    public List<InvoiceService.InvoiceSummary> outstanding() {
        return invoices.outstanding();
    }

    @GetMapping("/{id}")
    public InvoiceService.InvoiceDetail detail(@PathVariable Long id) {
        return invoices.detail(id);
    }

    @PostMapping
    public Invoice create(@RequestBody InvoiceService.InvoiceForm form) {
        return invoices.create(form);
    }

    /** Turns an approved quotation into an invoice, copying every line. */
    @PostMapping("/from-quotation/{quotationId}")
    public Invoice fromQuotation(@PathVariable Long quotationId,
                                 @RequestBody(required = false) ConvertRequest body) {
        return invoices.createFromQuotation(quotationId,
                body == null ? null : body.deductStock(),
                body == null ? null : body.invoiceDate());
    }

    @PutMapping("/{id}")
    public Invoice update(@PathVariable Long id, @RequestBody InvoiceService.InvoiceForm form) {
        return invoices.update(id, form);
    }

    /** Cancelling returns any stock this invoice issued and releases its payments. */
    @PostMapping("/{id}/cancel")
    public Invoice cancel(@PathVariable Long id, @RequestBody(required = false) CancelRequest body) {
        return invoices.cancel(id, body == null ? null : body.reason());
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id) {
        invoices.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/{id}/pdf")
    public ResponseEntity<Resource> invoicePdf(@PathVariable Long id) {
        InvoiceService.InvoiceDetail d = invoices.detail(id);
        byte[] bytes = pdf.invoice(new PdfService.InvoiceDocument(
                d.invoice(), d.customer(), d.vehicle(), d.jobCard(), d.items(), d.payments()));
        return JobCardController.download(bytes, d.invoice().getInvoiceNumber() + "-invoice.pdf");
    }
}
'''

FILES["PaymentController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.PaymentMode;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.service.CustomerService;
import com.torquebay.workshop.service.InvoiceService;
import com.torquebay.workshop.service.PaymentService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.Resource;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/payments")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class PaymentController {

    private final PaymentService payments;
    private final InvoiceService invoices;
    private final CustomerService customers;
    private final PdfService pdf;

    public record DeleteRequest(String reason) {}

    @GetMapping
    public List<Payment> list(
            @RequestParam(required = false) Long invoiceId,
            @RequestParam(required = false) Long customerId,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        if (invoiceId != null)  return payments.forInvoice(invoiceId);
        if (customerId != null) return payments.forCustomer(customerId);
        if (from != null && to != null) return payments.between(from, to);
        return payments.recent();
    }

    @GetMapping("/{id}")
    public Payment one(@PathVariable Long id) {
        return payments.byId(id);
    }

    /**
     * Records money received. Omit invoiceId to take an advance against a job
     * card or the customer; it is applied automatically when the invoice is raised.
     */
    @PostMapping
    public PaymentService.PaymentReceipt record(@RequestBody PaymentService.PaymentForm form) {
        return payments.record(form);
    }

    /** Only ADMIN may remove a receipt; the audit entry remains either way. */
    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> delete(@PathVariable Long id,
                                      @RequestBody(required = false) DeleteRequest body) {
        payments.delete(id, body == null ? null : body.reason());
        return Map.of("deleted", true);
    }

    @GetMapping("/{id}/receipt")
    public ResponseEntity<Resource> receipt(@PathVariable Long id) {
        Payment payment = payments.byId(id);
        String invoiceNumber = null;
        java.math.BigDecimal balance = null;
        if (payment.getInvoiceId() != null) {
            var inv = invoices.byId(payment.getInvoiceId());
            invoiceNumber = inv.getInvoiceNumber();
            balance = inv.getBalanceDue();
        }
        byte[] bytes = pdf.receipt(payment, customers.byId(payment.getCustomerId()),
                invoiceNumber, balance);
        return JobCardController.download(bytes, payment.getReceiptNumber() + "-receipt.pdf");
    }

    @GetMapping("/modes")
    public List<Map<String, String>> modes() {
        return java.util.Arrays.stream(PaymentMode.values())
                .map(m -> Map.of("value", m.name(), "label", PdfService.pretty(m.name())))
                .toList();
    }
}
'''

FILES["EmployeeController.java"] = '''package com.torquebay.workshop.web;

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
'''


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for name, body in FILES.items():
        (OUT / name).write_text(body, encoding="utf-8")
    print("wrote %d controllers" % len(FILES))


if __name__ == "__main__":
    main()
