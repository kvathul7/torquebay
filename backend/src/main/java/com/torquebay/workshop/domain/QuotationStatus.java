package com.torquebay.workshop.domain;

/**
 * Lifecycle of a customer quotation.
 */
public enum QuotationStatus {
    DRAFT,
    SENT,
    APPROVED,
    REJECTED,
    CONVERTED,
    EXPIRED
}
