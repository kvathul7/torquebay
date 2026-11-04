package com.torquebay.workshop.domain;

/**
 * Lifecycle of an enquiry or appointment.
 */
public enum BookingStatus {
    NEW,
    CONTACTED,
    SCHEDULED,
    CONVERTED,
    CANCELLED,
    NO_SHOW
}
