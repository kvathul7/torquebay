package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.InvoiceStatus;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

import java.math.BigDecimal;

import static org.junit.jupiter.api.Assertions.assertEquals;

@DisplayName("Invoice settlement status")
class InvoiceStatusTest {

    @Test
    @DisplayName("nothing paid is UNPAID")
    void unpaid() {
        assertEquals(InvoiceStatus.UNPAID,
                InvoiceService.deriveStatus(new BigDecimal("48380.00"), BigDecimal.ZERO));
        assertEquals(InvoiceStatus.UNPAID,
                InvoiceService.deriveStatus(new BigDecimal("48380.00"), null));
    }

    @Test
    @DisplayName("something but not everything paid is PARTIALLY_PAID")
    void partial() {
        assertEquals(InvoiceStatus.PARTIALLY_PAID,
                InvoiceService.deriveStatus(new BigDecimal("48380.00"), new BigDecimal("20000.00")));
        assertEquals(InvoiceStatus.PARTIALLY_PAID,
                InvoiceService.deriveStatus(new BigDecimal("48380.00"), new BigDecimal("48379.99")));
    }

    @Test
    @DisplayName("paid in full is PAID")
    void paid() {
        assertEquals(InvoiceStatus.PAID,
                InvoiceService.deriveStatus(new BigDecimal("48380.00"), new BigDecimal("48380.00")));
    }

    @Test
    @DisplayName("a rounded-up payment still settles the invoice")
    void overpaidCountsAsPaid() {
        assertEquals(InvoiceStatus.PAID,
                InvoiceService.deriveStatus(new BigDecimal("999.50"), new BigDecimal("1000.00")));
    }

    @Test
    @DisplayName("a zero-value invoice with no payment is UNPAID, not PAID")
    void zeroValueInvoice() {
        // Guards against a 0 >= 0 comparison silently marking an empty invoice paid.
        assertEquals(InvoiceStatus.UNPAID,
                InvoiceService.deriveStatus(BigDecimal.ZERO, BigDecimal.ZERO));
    }
}
