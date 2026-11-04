package com.torquebay.workshop;

import com.torquebay.workshop.service.DocumentTotals;
import com.torquebay.workshop.web.ApiException;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;
import java.util.List;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

@DisplayName("Quotation and invoice totals")
class DocumentTotalsTest {

    @Test
    @DisplayName("discount is applied before tax")
    void discountBeforeTax() {
        DocumentTotals t = DocumentTotals.compute(
                List.of(new BigDecimal("35000"), new BigDecimal("5100"), new BigDecimal("1400")),
                new BigDecimal("500"), new BigDecimal("18"));

        assertEquals(new BigDecimal("41500.00"), t.subtotal());
        assertEquals(new BigDecimal("500.00"), t.discountAmount());
        // 18% of (41500 - 500) = 7380, NOT 18% of 41500 = 7470
        assertEquals(new BigDecimal("7380.00"), t.taxAmount());
        assertEquals(new BigDecimal("48380.00"), t.total());
    }

    @Test
    @DisplayName("no tax configured leaves the total at the discounted subtotal")
    void noTax() {
        DocumentTotals t = DocumentTotals.compute(
                List.of(new BigDecimal("1000"), new BigDecimal("250")),
                new BigDecimal("50"), BigDecimal.ZERO);

        assertEquals(new BigDecimal("1250.00"), t.subtotal());
        assertEquals(new BigDecimal("0.00"), t.taxAmount());
        assertEquals(new BigDecimal("1200.00"), t.total());
    }

    @Test
    @DisplayName("an empty document totals zero rather than failing")
    void emptyDocument() {
        DocumentTotals t = DocumentTotals.compute(List.of(), null, null);
        assertEquals(new BigDecimal("0.00"), t.subtotal());
        assertEquals(new BigDecimal("0.00"), t.total());
    }

    @Test
    @DisplayName("a discount larger than the subtotal is refused")
    void discountTooLarge() {
        ApiException e = assertThrows(ApiException.class, () -> DocumentTotals.compute(
                List.of(new BigDecimal("1000")), new BigDecimal("1500"), BigDecimal.ZERO));
        assertTrue(e.getMessage().contains("more than the subtotal"), e.getMessage());
    }

    @Test
    @DisplayName("a negative discount is refused")
    void negativeDiscount() {
        assertThrows(ApiException.class, () -> DocumentTotals.compute(
                List.of(new BigDecimal("1000")), new BigDecimal("-10"), BigDecimal.ZERO));
    }

    @Test
    @DisplayName("a tax rate outside 0-100 is refused")
    void impossibleTaxRate() {
        assertThrows(ApiException.class, () -> DocumentTotals.compute(
                List.of(new BigDecimal("1000")), BigDecimal.ZERO, new BigDecimal("101")));
        assertThrows(ApiException.class, () -> DocumentTotals.compute(
                List.of(new BigDecimal("1000")), BigDecimal.ZERO, new BigDecimal("-1")));
    }

    @Test
    @DisplayName("a discount exactly equal to the subtotal is allowed (full write-off)")
    void fullDiscount() {
        DocumentTotals t = DocumentTotals.compute(
                List.of(new BigDecimal("1000")), new BigDecimal("1000"), new BigDecimal("18"));
        assertEquals(new BigDecimal("0.00"), t.total());
        assertEquals(new BigDecimal("0.00"), t.taxAmount());
    }
}
