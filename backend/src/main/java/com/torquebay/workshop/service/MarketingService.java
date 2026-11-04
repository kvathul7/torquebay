package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.ContentCalendarEntry;
import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobCardServiceLine;
import com.torquebay.workshop.domain.JobPhoto;
import com.torquebay.workshop.domain.MarketingTemplate;
import com.torquebay.workshop.domain.PhotoType;
import com.torquebay.workshop.domain.Quotation;
import com.torquebay.workshop.domain.QuotationItem;
import com.torquebay.workshop.domain.TemplateType;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.repo.ContentCalendarEntryRepository;
import com.torquebay.workshop.repo.InvoiceRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.JobCardServiceLineRepository;
import com.torquebay.workshop.repo.JobPhotoRepository;
import com.torquebay.workshop.repo.MarketingTemplateRepository;
import com.torquebay.workshop.repo.QuotationItemRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Marketing assistant.
 *
 * Copy is produced by filling local {{placeholder}} templates with real job and
 * customer data. No paid AI service is required or contacted - the application
 * works with no internet connection at all. An optional local model endpoint
 * can be configured in Settings for users who run one; when it is blank, which
 * is the default, templates are used.
 */
@Service
@RequiredArgsConstructor
public class MarketingService {

    private static final DateTimeFormatter DATE = DateTimeFormatter.ofPattern("dd-MM-yyyy");

    private final MarketingTemplateRepository templates;
    private final ContentCalendarEntryRepository calendar;
    private final JobCardRepository jobCards;
    private final JobCardServiceLineRepository jobLines;
    private final JobPhotoRepository photos;
    private final QuotationItemRepository quotationItems;
    private final InvoiceRepository invoices;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final QuotationService quotations;
    private final SettingService settings;
    private final AuditService audit;

    public record TemplateForm(String name, TemplateType templateType, String body) {}

    public record GeneratedCopy(String templateName, TemplateType type, String text,
                                Map<String, String> placeholdersUsed) {}

    public record CalendarForm(LocalDate scheduledDate, String channel, String title,
                               String content, Long jobCardId) {}

    public record GalleryItem(Long jobCardId, String jobNumber, String vehicle,
                              String services, LocalDate deliveredOn,
                              List<JobPhoto> before, List<JobPhoto> after) {}

    // ---------------------------------------------------------------- templates

    @Transactional(readOnly = true)
    public List<MarketingTemplate> list(TemplateType type) {
        return type == null ? templates.findAllByOrderByTemplateTypeAscNameAsc()
                            : templates.findByTemplateTypeOrderByNameAsc(type);
    }

    @Transactional(readOnly = true)
    public MarketingTemplate byId(Long id) {
        return templates.findById(id).orElseThrow(() -> ApiException.notFound("Template", id));
    }

    @Transactional
    public MarketingTemplate create(TemplateForm form) {
        if (form.name() == null || form.name().isBlank()) {
            throw ApiException.badRequest("Please name the template.");
        }
        if (form.templateType() == null) {
            throw ApiException.badRequest("Please choose what kind of template this is.");
        }
        if (form.body() == null || form.body().isBlank()) {
            throw ApiException.badRequest("The template body cannot be empty.");
        }
        MarketingTemplate t = new MarketingTemplate();
        t.setName(form.name().trim());
        t.setTemplateType(form.templateType());
        t.setBody(form.body());
        t.setBuiltIn(false);
        t.setCreatedAt(LocalDateTime.now());
        MarketingTemplate saved = templates.save(t);
        audit.record("TEMPLATE_CREATED", "MarketingTemplate", saved.getId(), saved.getName());
        return saved;
    }

    @Transactional
    public MarketingTemplate update(Long id, TemplateForm form) {
        MarketingTemplate t = byId(id);
        if (form.name() != null && !form.name().isBlank()) {
            t.setName(form.name().trim());
        }
        if (form.body() != null && !form.body().isBlank()) {
            t.setBody(form.body());
        }
        if (form.templateType() != null) {
            t.setTemplateType(form.templateType());
        }
        // A built-in that has been edited is no longer a built-in.
        t.setBuiltIn(false);
        return templates.save(t);
    }

    @Transactional
    public void delete(Long id) {
        MarketingTemplate t = byId(id);
        templates.delete(t);
        audit.record("TEMPLATE_DELETED", "MarketingTemplate", id, t.getName());
    }

    @Transactional(readOnly = true)
    public List<String> placeholderReference() {
        return List.of(
                "{{businessName}}", "{{businessPhone}}", "{{businessAddress}}",
                "{{customerName}}", "{{customerPhone}}",
                "{{vehicleBrand}}", "{{vehicleModel}}", "{{vehicleColor}}",
                "{{vehicleBrandTag}}", "{{registrationNo}}",
                "{{jobNumber}}", "{{serviceList}}", "{{serviceInterest}}", "{{vehicleInfo}}",
                "{{turnaroundDays}}", "{{deliveredOn}}",
                "{{quotationNumber}}", "{{itemLines}}", "{{subtotal}}", "{{discount}}",
                "{{total}}", "{{validUntil}}", "{{balanceDue}}", "{{invoiceNumber}}");
    }

    // ------------------------------------------------------------------ generate

    /** Instagram caption (or any job-based template) for a finished job. */
    @Transactional(readOnly = true)
    public List<GeneratedCopy> forJobCard(Long jobCardId, TemplateType type) {
        JobCard job = jobCards.findById(jobCardId)
                .orElseThrow(() -> ApiException.notFound("Job card", jobCardId));
        Map<String, String> values = jobPlaceholders(job);

        List<MarketingTemplate> chosen = type == null
                ? templates.findByTemplateTypeOrderByNameAsc(TemplateType.INSTAGRAM_CAPTION)
                : templates.findByTemplateTypeOrderByNameAsc(type);

        return chosen.stream()
                .map(t -> new GeneratedCopy(t.getName(), t.getTemplateType(),
                        fill(t.getBody(), values), values))
                .toList();
    }

    /** WhatsApp message carrying a quotation. */
    @Transactional(readOnly = true)
    public List<GeneratedCopy> forQuotation(Long quotationId) {
        Quotation q = quotations.byId(quotationId);
        Customer customer = customers.byId(q.getCustomerId());
        Vehicle vehicle = q.getVehicleId() == null ? null : vehicles.byId(q.getVehicleId());

        StringBuilder lines = new StringBuilder();
        for (QuotationItem item : quotationItems.findByQuotationIdOrderBySortOrderAscIdAsc(quotationId)) {
            lines.append("- ").append(item.getDescription())
                 .append(" x ").append(item.getQuantity().stripTrailingZeros().toPlainString())
                 .append("  ").append(money(item.getLineTotal()))
                 .append('\n');
        }

        Map<String, String> values = new LinkedHashMap<>(businessPlaceholders());
        values.put("customerName", customer.getName());
        values.put("customerPhone", customer.getPhone());
        values.put("vehicleBrand", vehicle == null ? "" : nz(vehicle.getBrand()));
        values.put("vehicleModel", vehicle == null ? "" : nz(vehicle.getModel()));
        values.put("vehicleColor", vehicle == null ? "" : nz(vehicle.getColor()));
        values.put("registrationNo", vehicle == null ? "" : vehicle.getRegistrationNo());
        values.put("quotationNumber", q.getQuotationNumber());
        values.put("itemLines", lines.toString().trim());
        values.put("subtotal", money(q.getSubtotal()));
        values.put("discount", money(q.getDiscountAmount()));
        values.put("total", money(q.getTotal()));
        values.put("validUntil", q.getValidUntil() == null ? "-" : q.getValidUntil().format(DATE));

        return templates.findByTemplateTypeOrderByNameAsc(TemplateType.WHATSAPP_QUOTE).stream()
                .map(t -> new GeneratedCopy(t.getName(), t.getTemplateType(),
                        fill(t.getBody(), values), values))
                .toList();
    }

    /** Renders any template against a job card, for the preview panel. */
    @Transactional(readOnly = true)
    public GeneratedCopy render(Long templateId, Long jobCardId) {
        MarketingTemplate t = byId(templateId);
        Map<String, String> values = jobCardId == null
                ? businessPlaceholders()
                : jobPlaceholders(jobCards.findById(jobCardId)
                        .orElseThrow(() -> ApiException.notFound("Job card", jobCardId)));
        return new GeneratedCopy(t.getName(), t.getTemplateType(), fill(t.getBody(), values), values);
    }

    // ------------------------------------------------------------------- gallery

    /** Before-and-after pairs from delivered jobs, newest first. */
    @Transactional(readOnly = true)
    public List<GalleryItem> gallery() {
        List<GalleryItem> out = new ArrayList<>();
        List<JobPhoto> recentAfter = photos.findTop60ByPhotoTypeOrderByIdDesc(PhotoType.AFTER);
        List<Long> jobIds = recentAfter.stream().map(JobPhoto::getJobCardId).distinct().toList();

        for (Long jobId : jobIds) {
            JobCard job = jobCards.findById(jobId).orElse(null);
            if (job == null) {
                continue;
            }
            Vehicle v = vehicles.byId(job.getVehicleId());
            String services = jobLines.findByJobCardIdOrderByIdAsc(jobId).stream()
                    .map(JobCardServiceLine::getDescription)
                    .reduce((a, b) -> a + ", " + b).orElse("");
            out.add(new GalleryItem(jobId, job.getJobNumber(),
                    (nz(v.getBrand()) + " " + nz(v.getModel())).trim() + " - " + v.getRegistrationNo(),
                    services,
                    job.getDeliveredAt() == null ? null : job.getDeliveredAt().toLocalDate(),
                    photos.findByJobCardIdAndPhotoTypeOrderByIdAsc(jobId, PhotoType.BEFORE),
                    photos.findByJobCardIdAndPhotoTypeOrderByIdAsc(jobId, PhotoType.AFTER)));
        }
        return out;
    }

    // ------------------------------------------------------------------ calendar

    @Transactional(readOnly = true)
    public List<ContentCalendarEntry> calendarBetween(LocalDate from, LocalDate to) {
        return calendar.findByScheduledDateBetweenOrderByScheduledDateAsc(from, to);
    }

    @Transactional(readOnly = true)
    public List<ContentCalendarEntry> calendarAll() {
        return calendar.findAllByOrderByScheduledDateDesc();
    }

    @Transactional
    public ContentCalendarEntry schedule(CalendarForm form) {
        if (form.scheduledDate() == null) {
            throw ApiException.badRequest("Please pick a date for this post.");
        }
        if (form.title() == null || form.title().isBlank()) {
            throw ApiException.badRequest("Please give the post a title.");
        }
        ContentCalendarEntry e = new ContentCalendarEntry();
        e.setScheduledDate(form.scheduledDate());
        e.setChannel(form.channel() == null || form.channel().isBlank()
                ? "Instagram" : form.channel().trim());
        e.setTitle(form.title().trim());
        e.setContent(form.content());
        e.setJobCardId(form.jobCardId());
        e.setPosted(false);
        e.setCreatedAt(LocalDateTime.now());
        return calendar.save(e);
    }

    @Transactional
    public ContentCalendarEntry markPosted(Long id, boolean posted) {
        ContentCalendarEntry e = calendar.findById(id)
                .orElseThrow(() -> ApiException.notFound("Calendar entry", id));
        e.setPosted(posted);
        return calendar.save(e);
    }

    @Transactional
    public void deleteCalendarEntry(Long id) {
        calendar.deleteById(id);
    }

    @Transactional(readOnly = true)
    public List<String> channels() {
        return List.of("Instagram", "Facebook", "WhatsApp Status", "YouTube", "Google Business");
    }

    // ------------------------------------------------------------------ internals

    private Map<String, String> jobPlaceholders(JobCard job) {
        Customer customer = customers.byId(job.getCustomerId());
        Vehicle vehicle = vehicles.byId(job.getVehicleId());
        List<JobCardServiceLine> lines = jobLines.findByJobCardIdOrderByIdAsc(job.getId());

        String serviceList = lines.stream()
                .map(JobCardServiceLine::getDescription)
                .reduce((a, b) -> a + ", " + b)
                .orElse(nz(job.getDescription()));

        long turnaround = 0;
        if (job.getCreatedAt() != null && job.getDeliveredAt() != null) {
            turnaround = java.time.temporal.ChronoUnit.DAYS.between(
                    job.getCreatedAt().toLocalDate(), job.getDeliveredAt().toLocalDate());
        }

        Invoice invoice = invoices.findByJobCardId(job.getId()).stream().findFirst().orElse(null);

        Map<String, String> values = new LinkedHashMap<>(businessPlaceholders());
        values.put("customerName", customer.getName());
        values.put("customerPhone", customer.getPhone());
        values.put("vehicleBrand", nz(vehicle.getBrand()));
        values.put("vehicleModel", nz(vehicle.getModel()));
        values.put("vehicleColor", nz(vehicle.getColor()));
        values.put("vehicleBrandTag", hashtagify(vehicle.getBrand()));
        values.put("registrationNo", vehicle.getRegistrationNo());
        values.put("vehicleInfo", (nz(vehicle.getBrand()) + " " + nz(vehicle.getModel())).trim());
        values.put("jobNumber", job.getJobNumber());
        values.put("serviceList", serviceList);
        values.put("serviceInterest", serviceList);
        values.put("turnaroundDays", String.valueOf(Math.max(turnaround, 1)));
        values.put("deliveredOn", job.getDeliveredAt() == null ? "-"
                : job.getDeliveredAt().toLocalDate().format(DATE));
        values.put("invoiceNumber", invoice == null ? "-" : invoice.getInvoiceNumber());
        values.put("balanceDue", invoice == null ? money(java.math.BigDecimal.ZERO)
                : money(invoice.getBalanceDue()));
        values.put("total", invoice == null ? money(job.getEstimatedPrice())
                : money(invoice.getTotal()));
        return values;
    }

    private Map<String, String> businessPlaceholders() {
        Map<String, String> values = new LinkedHashMap<>();
        values.put("businessName", settings.businessName());
        values.put("businessPhone", settings.get("business.phone", ""));
        values.put("businessAddress", settings.get("business.address", ""));
        return values;
    }

    /**
     * Substitutes {{key}} tokens. Anything the caller did not supply is removed
     * rather than left as a literal {{token}} in a message to a customer.
     */
    static String fill(String template, Map<String, String> values) {
        if (template == null) {
            return "";
        }
        StringBuilder out = new StringBuilder();
        int i = 0;
        while (i < template.length()) {
            int open = template.indexOf("{{", i);
            if (open < 0) {
                out.append(template, i, template.length());
                break;
            }
            int close = template.indexOf("}}", open + 2);
            if (close < 0) {
                out.append(template, i, template.length());
                break;
            }
            out.append(template, i, open);
            String key = template.substring(open + 2, close).trim();
            out.append(values.getOrDefault(key, ""));
            i = close + 2;
        }
        // Tidy up the blank lines left where an unknown token used to be.
        return out.toString().replaceAll("[ \\t]+\\n", "\n").replaceAll("\\n{3,}", "\n\n").trim();
    }

    /** "Maruti Suzuki" -> "marutisuzuki", ready to append to a hashtag. */
    static String hashtagify(String brand) {
        return brand == null ? "cars" : brand.toLowerCase().replaceAll("[^a-z0-9]", "");
    }

    private String money(java.math.BigDecimal v) {
        return settings.currencySymbol() + " " + Money.formatIndian(v);
    }

    private static String nz(String s) {
        return s == null ? "" : s;
    }
}
