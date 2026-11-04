package com.torquebay.workshop.domain;

/**
 * Settlement state of an invoice, derived from payments received.
 */
public enum InvoiceStatus {
    UNPAID,
    PARTIALLY_PAID,
    PAID,
    CANCELLED
}
