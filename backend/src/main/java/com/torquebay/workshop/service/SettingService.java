package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Setting;
import com.torquebay.workshop.repo.SettingRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.Month;
import java.util.LinkedHashMap;
import java.util.Map;

/** Typed access to the settings table, with sensible fallbacks. */
@Service
@RequiredArgsConstructor
public class SettingService {

    private final SettingRepository repo;
    private final AuditService audit;

    @Transactional(readOnly = true)
    public Map<String, String> all() {
        Map<String, String> out = new LinkedHashMap<>();
        repo.findAll().stream()
                .sorted((a, b) -> a.getSettingKey().compareTo(b.getSettingKey()))
                .forEach(s -> out.put(s.getSettingKey(), s.getSettingValue()));
        return out;
    }

    @Transactional(readOnly = true)
    public String get(String key, String fallback) {
        return repo.findBySettingKey(key)
                .map(Setting::getSettingValue)
                .filter(v -> v != null && !v.isBlank())
                .orElse(fallback);
    }

    @Transactional(readOnly = true)
    public String getRaw(String key) {
        return repo.findBySettingKey(key).map(Setting::getSettingValue).orElse("");
    }

    @Transactional(readOnly = true)
    public boolean getBoolean(String key, boolean fallback) {
        String v = get(key, null);
        return v == null ? fallback : Boolean.parseBoolean(v.trim());
    }

    @Transactional(readOnly = true)
    public int getInt(String key, int fallback) {
        try {
            return Integer.parseInt(get(key, String.valueOf(fallback)).trim());
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    @Transactional(readOnly = true)
    public BigDecimal getDecimal(String key, BigDecimal fallback) {
        try {
            return new BigDecimal(get(key, fallback.toPlainString()).trim());
        } catch (NumberFormatException e) {
            return fallback;
        }
    }

    @Transactional
    public void put(String key, String value) {
        Setting s = repo.findBySettingKey(key).orElseGet(() -> {
            Setting fresh = new Setting();
            fresh.setSettingKey(key);
            return fresh;
        });
        s.setSettingValue(value);
        repo.save(s);
    }

    @Transactional
    public Map<String, String> putAll(Map<String, String> values) {
        values.forEach(this::put);
        audit.record("SETTINGS_UPDATED", "Setting", null,
                "Changed keys: " + String.join(", ", values.keySet()));
        return all();
    }

    // ---------------------------------------------------------------- helpers

    public String businessName() {
        return get("business.name", "Your Workshop");
    }

    public String currencySymbol() {
        return get("locale.currencySymbol", "Rs.");
    }

    public boolean taxEnabled() {
        return getBoolean("tax.enabled", false);
    }

    public BigDecimal defaultTaxPercent() {
        return taxEnabled() ? getDecimal("tax.defaultPercent", new BigDecimal("18")) : BigDecimal.ZERO;
    }

    /** Financial year start month, 1-12, defaulting to April as used in India. */
    public int financialYearStartMonth() {
        int m = getInt("finance.yearStartMonth", 4);
        return (m < 1 || m > 12) ? 4 : m;
    }

    /** First day of the financial year that contains {@code on}. */
    public LocalDate financialYearStart(LocalDate on) {
        int startMonth = financialYearStartMonth();
        int year = on.getMonthValue() >= startMonth ? on.getYear() : on.getYear() - 1;
        return LocalDate.of(year, Month.of(startMonth), 1);
    }

    public LocalDate financialYearEnd(LocalDate on) {
        return financialYearStart(on).plusYears(1).minusDays(1);
    }

    public boolean setupCompleted() {
        return getBoolean("setup.completed", false);
    }
}
