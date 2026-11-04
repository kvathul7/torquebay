package com.torquebay.workshop.web;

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
