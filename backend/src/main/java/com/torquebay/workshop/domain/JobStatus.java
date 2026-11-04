package com.torquebay.workshop.domain;

/**
 * Lifecycle of a job card on the workshop floor.
 */
public enum JobStatus {
    BOOKED,
    VEHICLE_RECEIVED,
    IN_PROGRESS,
    WAITING_FOR_PARTS,
    QUALITY_CHECK,
    READY_FOR_DELIVERY,
    DELIVERED,
    CANCELLED
}
