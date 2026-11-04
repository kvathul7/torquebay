package com.torquebay.workshop;

import com.torquebay.workshop.repo.MarketingTemplateRepository;
import com.torquebay.workshop.repo.NumberSequenceRepository;
import com.torquebay.workshop.repo.ServiceCatalogItemRepository;
import com.torquebay.workshop.repo.SettingRepository;
import com.torquebay.workshop.repo.UserRepository;
import com.torquebay.workshop.service.DocumentNumberService;
import com.torquebay.workshop.service.SettingService;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.test.context.ActiveProfiles;

import java.time.LocalDate;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

@SpringBootTest
@ActiveProfiles("test")
@DisplayName("Application startup and seeded data")
class ApplicationContextTest {

    @Autowired private JdbcTemplate jdbc;
    @Autowired private SettingRepository settingRepo;
    @Autowired private SettingService settings;
    @Autowired private ServiceCatalogItemRepository catalogue;
    @Autowired private MarketingTemplateRepository templates;
    @Autowired private NumberSequenceRepository sequences;
    @Autowired private UserRepository users;
    @Autowired private DocumentNumberService numbers;

    @Test
    @DisplayName("the context starts and Flyway builds the whole schema")
    void schemaIsMigrated() {
        Long tables = jdbc.queryForObject(
                "SELECT COUNT(*) FROM INFORMATION_SCHEMA.TABLES WHERE TABLE_SCHEMA = 'PUBLIC'",
                Long.class);
        assertTrue(tables != null && tables >= 30,
                "expected the full schema, found " + tables + " tables");

        // Spot-check that the tables the business depends on are really there.
        for (String table : new String[]{"customers", "vehicles", "job_cards", "invoices",
                                         "invoice_items", "payments", "products",
                                         "stock_movements", "quotations", "expenses",
                                         "attendance", "audit_logs", "settings"}) {
            Long count = jdbc.queryForObject("SELECT COUNT(*) FROM " + table, Long.class);
            assertTrue(count != null, table + " should be queryable");
        }
    }

    @Test
    @DisplayName("the installation ships with no user accounts at all")
    void noDefaultUser() {
        // The product must have no known password out of the box; the first
        // administrator is created by the first-run wizard.
        assertEquals(0, users.count(),
                "a packaged build must contain no seeded user accounts");
    }

    @Test
    @DisplayName("reference data is seeded")
    void referenceDataSeeded() {
        assertTrue(settingRepo.count() >= 20, "settings seeded: " + settingRepo.count());
        assertTrue(catalogue.count() >= 25, "service catalogue seeded: " + catalogue.count());
        assertTrue(templates.count() >= 5, "marketing templates seeded: " + templates.count());
        assertEquals(6, sequences.count(), "one sequence per document type");
    }

    @Test
    @DisplayName("business defaults match a Kerala workshop")
    void businessDefaults() {
        // A product sold to many workshops ships with no business identity at
        // all; the first-run wizard supplies it.
        assertEquals("", settings.getRaw("business.name"),
                "a packaged build must not carry any workshop's name");
        assertEquals("", settings.getRaw("business.address"));
        assertEquals("DD-MM-YYYY", settings.get("locale.dateFormat", ""));
        assertEquals(4, settings.financialYearStartMonth());
        assertFalse(settings.taxEnabled(), "tax is off until the owner turns it on");
        assertFalse(settings.setupCompleted(), "a fresh install has not been set up");
    }

    @Test
    @DisplayName("the financial year runs April to March")
    void financialYear() {
        assertEquals(LocalDate.of(2026, 4, 1),
                settings.financialYearStart(LocalDate.of(2026, 11, 3)));
        assertEquals(LocalDate.of(2027, 3, 31),
                settings.financialYearEnd(LocalDate.of(2026, 11, 3)));
        // January falls in the financial year that began the previous April.
        assertEquals(LocalDate.of(2025, 4, 1),
                settings.financialYearStart(LocalDate.of(2026, 1, 15)));
    }

    @Test
    @DisplayName("document numbers preview without being consumed")
    void numberPreviewDoesNotConsume() {
        String first = numbers.preview(DocumentNumberService.INVOICE);
        String second = numbers.preview(DocumentNumberService.INVOICE);
        assertEquals(first, second, "a preview must not burn a number");
        assertTrue(first.startsWith("INV"), first);
    }
}
