package com.torquebay.workshop.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.EnumType;
import jakarta.persistence.Enumerated;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;

/**
 * One unit of work on one vehicle, from booking through delivery.
 */
@Entity
@Table(name = "job_cards")
@Getter
@Setter
@NoArgsConstructor
public class JobCard {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String jobNumber;

    private Long customerId;

    private Long vehicleId;

    private Long bookingId;

    private String description;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private JobStatus status;

    private BigDecimal estimatedPrice = BigDecimal.ZERO;

    private LocalDate promisedDate;

    private LocalDateTime receivedAt;

    private LocalDateTime deliveredAt;

    private int progressPercent;

    private boolean customerApproved;

    private String customerApprovalNote;

    private LocalDateTime approvedAt;

    private Integer odometerReading;

    private String createdBy;

    private LocalDateTime createdAt;

    private LocalDateTime updatedAt;

}
