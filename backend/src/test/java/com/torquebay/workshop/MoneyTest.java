package com.torquebay.workshop;

import com.torquebay.workshop.service.Money;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

import java.math.BigDecimal;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertTrue;

@DisplayName("Money arithmetic")
class MoneyTest {

    @Test
    @DisplayName("rounds to two decimals, half up")
    void roundsHalfUp() {
        assertEquals(new BigDecimal("10.46"), Money.of(new BigDecimal("10.455")));
        assertEquals(new BigDecimal("10.45"), Money.of(new BigDecimal("10.4549")));
        assertEquals(new BigDecimal("0.00"), Money.of(null));
    }

    @Test
    @DisplayName("a missing quantity is zero for stock, one for a document line")
    void quantityDefaults() {
        assertEquals(0, Money.qty(null).compareTo(BigDecimal.ZERO),
                "stock must never read a blank quantity as one unit");
        assertEquals(0, Money.qtyOrOne(null).compareTo(BigDecimal.ONE));
        assertEquals(0, Money.qtyOrOne(BigDecimal.ZERO).compareTo(BigDecimal.ONE));
        assertEquals(0, Money.qtyOrOne(new BigDecimal("2.5")).compareTo(new BigDecimal("2.5")));
    }

    @Test
    @DisplayName("line total multiplies quantity by rate")
    void lineTotal() {
        assertEquals(new BigDecimal("5100.00"),
                Money.lineTotal(new BigDecimal("6"), new BigDecimal("850")));
        assertEquals(new BigDecimal("1912.50"),
                Money.lineTotal(new BigDecimal("2.25"), new BigDecimal("850")));
        // A blank quantity on an invoice line means one of the thing.
        assertEquals(new BigDecimal("850.00"), Money.lineTotal(null, new BigDecimal("850")));
    }

    @Test
    @DisplayName("percentOf computes tax without drift")
    void percentOf() {
        assertEquals(new BigDecimal("7380.00"),
                Money.percentOf(new BigDecimal("41000"), new BigDecimal("18")));
        assertEquals(new BigDecimal("0.00"),
                Money.percentOf(new BigDecimal("41000"), BigDecimal.ZERO));
        assertEquals(new BigDecimal("1.80"),
                Money.percentOf(new BigDecimal("10"), new BigDecimal("18")));
    }

    @ParameterizedTest
    @DisplayName("formats with Indian digit grouping")
    @CsvSource({
            "0,            0.00",
            "7.5,          7.50",
            "999,          999.00",
            "1000,         1&000.00",
            "99999,        99&999.00",
            "100000,       1&00&000.00",
            "4850000,      48&50&000.00",
            "12345678,     1&23&45&678.00",
            "-45200.5,     -45&200.50"
    })
    void indianGrouping(String input, String expectedWithAmp) {
        String expected = expectedWithAmp.replace('&', ',');
        assertEquals(expected, Money.formatIndian(new BigDecimal(input)));
    }

    @Test
    @DisplayName("sign helpers treat null as zero")
    void signHelpers() {
        assertTrue(Money.isZero(null));
        assertFalse(Money.isPositive(null));
        assertFalse(Money.isNegative(null));
        assertTrue(Money.isPositive(new BigDecimal("0.01")));
        assertTrue(Money.isNegative(new BigDecimal("-0.01")));
        assertEquals(new BigDecimal("5.00"),
                Money.max(new BigDecimal("5"), new BigDecimal("3")));
        assertEquals(new BigDecimal("0.00"),
                Money.max(BigDecimal.ZERO, new BigDecimal("-99")));
    }

    @Test
    @DisplayName("add and subtract never return null")
    void addSubtract() {
        assertEquals(new BigDecimal("0.00"), Money.add(null, null));
        assertEquals(new BigDecimal("10.00"), Money.add(new BigDecimal("10"), null));
        assertEquals(new BigDecimal("-10.00"), Money.subtract(null, new BigDecimal("10")));
    }
}
