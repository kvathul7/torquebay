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
 * A tax invoice. amountPaid and balanceDue are maintained by PaymentService.
 */
@Entity
@Table(name = "invoices")
@Getter
@Setter
@NoArgsConstructor
public class Invoice {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String invoiceNumber;

    private Long customerId;

    private Long vehicleId;

    private Long jobCardId;

    private Long quotationId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private InvoiceStatus status;

    private LocalDate invoiceDate;

    private LocalDate dueDate;

    private BigDecimal subtotal = BigDecimal.ZERO;

    private BigDecimal discountAmount = BigDecimal.ZERO;

    private BigDecimal taxPercent = BigDecimal.ZERO;

    private BigDecimal taxAmount = BigDecimal.ZERO;

    private BigDecimal total = BigDecimal.ZERO;

    private BigDecimal amountPaid = BigDecimal.ZERO;

    private BigDecimal balanceDue = BigDecimal.ZERO;

    private BigDecimal costOfParts = BigDecimal.ZERO;

    /**
     * True when this invoice issued its own PART lines out of stock. Cancelling
     * such an invoice returns exactly those quantities; an invoice raised against
     * a job card whose parts were already issued on the floor leaves this false
     * so the stock is not credited back twice.
     */
    private boolean stockDeducted;

    private String notes;

    private String createdBy;

    private LocalDateTime createdAt;

    private LocalDateTime updatedAt;

}
