"""Generates the dashboard / report / marketing / backup / settings / user / audit controllers."""
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "backend/src/main/java/com/torquebay/workshop/web"

FILES = {}

FILES["DashboardController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.service.DashboardService;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;

@RestController
@RequestMapping("/api/dashboard")
@RequiredArgsConstructor
public class DashboardController {

    private final DashboardService dashboard;

    /** One call returns every tile, list and chart series on the home screen. */
    @GetMapping
    public DashboardService.Snapshot snapshot() {
        return dashboard.snapshot();
    }

    @GetMapping("/revenue-trend")
    public List<DashboardService.RevenuePoint> revenueTrend(
            @RequestParam(defaultValue = "14") int days) {
        return dashboard.revenueTrend(Math.min(Math.max(days, 1), 120));
    }

    @GetMapping("/jobs-by-status")
    public List<DashboardService.StatusCount> jobsByStatus() {
        return dashboard.jobsByStatus();
    }
}
'''

FILES["ReportController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.service.ReportService;
import lombok.RequiredArgsConstructor;
import org.springframework.core.io.ByteArrayResource;
import org.springframework.core.io.Resource;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.http.ContentDisposition;
import org.springframework.http.HttpHeaders;
import org.springframework.http.MediaType;
import org.springframework.http.ResponseEntity;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;

@RestController
@RequestMapping("/api/reports")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class ReportController {

    private final ReportService reports;

    @GetMapping
    public List<ReportService.ReportDescriptor> available() {
        return reports.available();
    }

    @GetMapping("/{key}")
    public ReportService.Report build(
            @PathVariable String key,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return reports.build(key, from, to);
    }

    @GetMapping("/{key}/csv")
    public ResponseEntity<Resource> csv(
            @PathVariable String key,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        byte[] bytes = reports.toCsv(reports.build(key, from, to));
        return ResponseEntity.ok()
                .contentType(MediaType.parseMediaType("text/csv; charset=UTF-8"))
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.attachment()
                        .filename(key + "-" + LocalDate.now() + ".csv").build().toString())
                .contentLength(bytes.length)
                .body(new ByteArrayResource(bytes));
    }

    @GetMapping("/{key}/pdf")
    public ResponseEntity<Resource> pdf(
            @PathVariable String key,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        byte[] bytes = reports.toPdf(reports.build(key, from, to));
        return JobCardController.download(bytes, key + "-" + LocalDate.now() + ".pdf");
    }
}
'''

FILES["MarketingController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.ContentCalendarEntry;
import com.torquebay.workshop.domain.MarketingTemplate;
import com.torquebay.workshop.domain.TemplateType;
import com.torquebay.workshop.service.MarketingService;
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
@RequestMapping("/api/marketing")
@PreAuthorize("hasRole('MANAGER')")
@RequiredArgsConstructor
public class MarketingController {

    private final MarketingService marketing;

    public record PostedRequest(Boolean posted) {}

    // ---------------------------------------------------------------- templates

    @GetMapping("/templates")
    public List<MarketingTemplate> templates(@RequestParam(required = false) TemplateType type) {
        return marketing.list(type);
    }

    @PostMapping("/templates")
    public MarketingTemplate create(@RequestBody MarketingService.TemplateForm form) {
        return marketing.create(form);
    }

    @PutMapping("/templates/{id}")
    public MarketingTemplate update(@PathVariable Long id,
                                    @RequestBody MarketingService.TemplateForm form) {
        return marketing.update(id, form);
    }

    @DeleteMapping("/templates/{id}")
    public Map<String, Object> delete(@PathVariable Long id) {
        marketing.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/placeholders")
    public List<String> placeholders() {
        return marketing.placeholderReference();
    }

    // ----------------------------------------------------------------- generate

    /** Instagram captions (or any job-based template) filled from real job data. */
    @GetMapping("/generate/job/{jobCardId}")
    public List<MarketingService.GeneratedCopy> forJob(@PathVariable Long jobCardId,
                                                       @RequestParam(required = false) TemplateType type) {
        return marketing.forJobCard(jobCardId, type);
    }

    /** WhatsApp message carrying a quotation, ready to copy and send. */
    @GetMapping("/generate/quotation/{quotationId}")
    public List<MarketingService.GeneratedCopy> forQuotation(@PathVariable Long quotationId) {
        return marketing.forQuotation(quotationId);
    }

    @GetMapping("/render/{templateId}")
    public MarketingService.GeneratedCopy render(@PathVariable Long templateId,
                                                 @RequestParam(required = false) Long jobCardId) {
        return marketing.render(templateId, jobCardId);
    }

    // ------------------------------------------------------------------ gallery

    @GetMapping("/gallery")
    public List<MarketingService.GalleryItem> gallery() {
        return marketing.gallery();
    }

    // ----------------------------------------------------------------- calendar

    @GetMapping("/calendar")
    public List<ContentCalendarEntry> calendar(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return (from != null && to != null) ? marketing.calendarBetween(from, to)
                                            : marketing.calendarAll();
    }

    @PostMapping("/calendar")
    public ContentCalendarEntry schedule(@RequestBody MarketingService.CalendarForm form) {
        return marketing.schedule(form);
    }

    @PostMapping("/calendar/{id}/posted")
    public ContentCalendarEntry markPosted(@PathVariable Long id,
                                           @RequestBody PostedRequest body) {
        return marketing.markPosted(id, body.posted() == null || body.posted());
    }

    @DeleteMapping("/calendar/{id}")
    public Map<String, Object> deleteEntry(@PathVariable Long id) {
        marketing.deleteCalendarEntry(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/channels")
    public List<String> channels() {
        return marketing.channels();
    }
}
'''

FILES["BackupController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.service.BackupService;
import lombok.RequiredArgsConstructor;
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
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.List;
import java.util.Map;

/**
 * Backup and restore. ADMIN only: a restore replaces every business record.
 */
@RestController
@RequestMapping("/api/backup")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class BackupController {

    private final BackupService backups;

    public record CreateRequest(String label) {}

    public record RestoreRequest(String fileName, Boolean confirm) {}

    @GetMapping
    public List<BackupService.BackupFile> list() {
        return backups.list();
    }

    @PostMapping
    public BackupService.BackupResult create(@RequestBody(required = false) CreateRequest body) {
        return backups.createBackup(body == null ? null : body.label());
    }

    /** Validates a backup before the user is asked to confirm the restore. */
    @GetMapping("/{fileName}/inspect")
    public BackupService.RestorePreview inspect(@PathVariable String fileName) {
        return backups.inspect(fileName);
    }

    @PostMapping("/restore")
    public BackupService.BackupResult restore(@RequestBody RestoreRequest body) {
        return backups.restore(body.fileName(), Boolean.TRUE.equals(body.confirm()));
    }

    @GetMapping("/{fileName}/download")
    public ResponseEntity<Resource> download(@PathVariable String fileName) {
        var path = backups.fileFor(fileName);
        return ResponseEntity.ok()
                .contentType(MediaType.APPLICATION_OCTET_STREAM)
                .header(HttpHeaders.CONTENT_DISPOSITION, ContentDisposition.attachment()
                        .filename(fileName).build().toString())
                .body(new FileSystemResource(path));
    }

    @DeleteMapping("/{fileName}")
    public Map<String, Object> delete(@PathVariable String fileName) {
        backups.deleteBackup(fileName);
        return Map.of("deleted", true);
    }

    @PostMapping("/prune")
    public Map<String, Object> prune() {
        return Map.of("removed", backups.pruneOldAutomaticBackups());
    }
}
'''

FILES["SettingsController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.config.StoragePaths;
import com.torquebay.workshop.service.DocumentNumberService;
import com.torquebay.workshop.service.SettingService;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.LinkedHashMap;
import java.util.Map;

@RestController
@RequestMapping("/api/settings")
@RequiredArgsConstructor
public class SettingsController {

    private final SettingService settings;
    private final DocumentNumberService numbers;
    private final StoragePaths paths;

    public record NumberingRequest(String sequenceKey, Long nextValue,
                                   String prefix, Integer padWidth) {}

    /**
     * Readable by any signed-in user: the UI needs the business name, currency
     * symbol and date format to render anything. Only ADMIN may write.
     */
    @GetMapping
    public Map<String, String> all() {
        return settings.all();
    }

    @GetMapping("/summary")
    public Map<String, Object> summary() {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("businessName", settings.businessName());
        out.put("currencySymbol", settings.currencySymbol());
        out.put("dateFormat", settings.get("locale.dateFormat", "DD-MM-YYYY"));
        out.put("taxEnabled", settings.taxEnabled());
        out.put("taxLabel", settings.get("tax.label", "GST"));
        out.put("defaultTaxPercent", settings.defaultTaxPercent());
        out.put("financialYearStart", settings.financialYearStart(LocalDate.now()));
        out.put("financialYearEnd", settings.financialYearEnd(LocalDate.now()));
        out.put("dataDirectory", paths.root().toString());
        out.put("nextInvoiceNumber", numbers.preview(DocumentNumberService.INVOICE));
        out.put("nextJobNumber", numbers.preview(DocumentNumberService.JOB_CARD));
        out.put("nextQuotationNumber", numbers.preview(DocumentNumberService.QUOTATION));
        out.put("nextReceiptNumber", numbers.preview(DocumentNumberService.RECEIPT));
        return out;
    }

    @PutMapping
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, String> update(@RequestBody Map<String, String> values) {
        return settings.putAll(values);
    }

    /** Lets the owner align document numbering with their old paper books. */
    @PostMapping("/numbering")
    @PreAuthorize("hasRole('ADMIN')")
    public Map<String, Object> numbering(@RequestBody NumberingRequest body) {
        numbers.setNextValue(body.sequenceKey(),
                body.nextValue() == null ? 1L : body.nextValue(),
                body.prefix(),
                body.padWidth() == null ? 4 : body.padWidth());
        return Map.of("sequenceKey", body.sequenceKey(),
                      "nextNumber", numbers.preview(body.sequenceKey()));
    }
}
'''

FILES["UserController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Role;
import com.torquebay.workshop.domain.User;
import com.torquebay.workshop.service.UserService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/users")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class UserController {

    private final UserService users;

    public record CreateRequest(@NotBlank String username, @NotBlank String fullName,
                                @NotBlank String password, Role role,
                                Boolean mustChangePassword) {}

    public record UpdateRequest(String fullName, Role role, Boolean active) {}

    public record ResetRequest(@NotBlank String password, Boolean mustChange) {}

    /** Password hashes are never serialised - only these fields leave the server. */
    @GetMapping
    public List<Map<String, Object>> list() {
        return users.list().stream().map(UserController::describe).toList();
    }

    @GetMapping("/{id}")
    public Map<String, Object> one(@PathVariable Long id) {
        return describe(users.byId(id));
    }

    @PostMapping
    public Map<String, Object> create(@Valid @RequestBody CreateRequest body) {
        return describe(users.create(body.username(), body.fullName(), body.password(),
                body.role() == null ? Role.STAFF : body.role(),
                body.mustChangePassword() != null && body.mustChangePassword()));
    }

    @PutMapping("/{id}")
    public Map<String, Object> update(@PathVariable Long id, @RequestBody UpdateRequest body) {
        return describe(users.update(id, body.fullName(), body.role(), body.active()));
    }

    @PostMapping("/{id}/reset-password")
    public Map<String, Object> reset(@PathVariable Long id, @Valid @RequestBody ResetRequest body) {
        users.resetPassword(id, body.password(), body.mustChange() == null || body.mustChange());
        return Map.of("reset", true);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable Long id) {
        users.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/roles")
    public List<Map<String, String>> roles() {
        return List.of(
                Map.of("value", "ADMIN", "label", "Administrator",
                       "description", "Full access including money, staff, settings and backups."),
                Map.of("value", "MANAGER", "label", "Manager",
                       "description", "Customers, vehicles, jobs, quotations, invoices, "
                                      + "inventory and reports."),
                Map.of("value", "STAFF", "label", "Staff",
                       "description", "Only their assigned work and the job updates it needs."));
    }

    private static Map<String, Object> describe(User u) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", u.getId());
        m.put("username", u.getUsername());
        m.put("fullName", u.getFullName());
        m.put("role", u.getRole().name());
        m.put("active", u.isActive());
        m.put("mustChangePassword", u.isMustChangePassword());
        m.put("createdAt", u.getCreatedAt());
        m.put("lastLoginAt", u.getLastLoginAt());
        return m;
    }
}
'''

FILES["AuditController.java"] = '''package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.AuditLog;
import com.torquebay.workshop.service.AuditService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.time.LocalTime;
import java.util.List;

/** The audit trail. ADMIN only - it records who touched the money. */
@RestController
@RequestMapping("/api/audit")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class AuditController {

    private final AuditService audit;

    @GetMapping
    public List<AuditLog> recent(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        if (from != null && to != null) {
            return audit.between(from.atStartOfDay(), to.atTime(LocalTime.MAX));
        }
        return audit.recent();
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
