package com.torquebay.workshop.service;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.util.LinkedHashMap;
import java.util.Map;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

@DisplayName("Marketing template filling")
class MarketingTemplateTest {

    private static Map<String, String> values() {
        Map<String, String> m = new LinkedHashMap<>();
        m.put("customerName", "Rahul Menon");
        m.put("vehicleBrand", "Hyundai");
        m.put("vehicleModel", "i20");
        m.put("total", "Rs. 48,380.00");
        return m;
    }

    @Test
    @DisplayName("placeholders are substituted")
    void substitutes() {
        String out = MarketingService.fill(
                "Hello {{customerName}}, your {{vehicleBrand}} {{vehicleModel}} is ready. "
                        + "Total {{total}}.", values());
        assertEquals("Hello Rahul Menon, your Hyundai i20 is ready. Total Rs. 48,380.00.", out);
    }

    @Test
    @DisplayName("whitespace inside a placeholder is tolerated")
    void tolerantOfSpaces() {
        assertEquals("Rahul Menon", MarketingService.fill("{{ customerName }}", values()));
    }

    @Test
    @DisplayName("an unknown placeholder is removed, never shown to a customer")
    void unknownPlaceholderRemoved() {
        String out = MarketingService.fill("Hi {{customerName}}, ref {{nosuchkey}} ok", values());
        assertFalse(out.contains("{{"), out);
        assertFalse(out.contains("nosuchkey"), out);
        assertTrue(out.startsWith("Hi Rahul Menon"), out);
    }

    @Test
    @DisplayName("an unterminated placeholder is left alone rather than eating the message")
    void unterminatedPlaceholder() {
        String out = MarketingService.fill("Hi {{customerName}} and {{broken", values());
        assertTrue(out.contains("Rahul Menon"), out);
        assertTrue(out.contains("{{broken"), out);
    }

    @Test
    @DisplayName("blank lines left by removed placeholders are collapsed")
    void collapsesBlankLines() {
        String out = MarketingService.fill(
                "Line one\n{{nothing}}\n\n\n\nLine two", values());
        assertFalse(out.contains("\n\n\n"), out.replace("\n", "|"));
    }

    @Test
    @DisplayName("a null template yields an empty string")
    void nullTemplate() {
        assertEquals("", MarketingService.fill(null, values()));
    }

    @Test
    @DisplayName("brand names become usable hashtags")
    void hashtags() {
        assertEquals("marutisuzuki", MarketingService.hashtagify("Maruti Suzuki"));
        assertEquals("mercedesbenz", MarketingService.hashtagify("Mercedes-Benz"));
        assertEquals("cars", MarketingService.hashtagify(null));
    }
}
