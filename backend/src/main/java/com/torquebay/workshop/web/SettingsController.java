package com.torquebay.workshop.web;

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
