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
import java.time.LocalDateTime;

/**
 * Immutable audit row for every change to on-hand stock. balanceAfter makes the inventory ledger reconstructable without replaying products.stockQuantity.
 */
@Entity
@Table(name = "stock_movements")
@Getter
@Setter
@NoArgsConstructor
public class StockMovement {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private Long productId;

    @Enumerated(EnumType.STRING)
    @Column(nullable = false)
    private StockMovementType movementType;

    private BigDecimal quantity = BigDecimal.ZERO;

    private BigDecimal unitCost = BigDecimal.ZERO;

    private BigDecimal balanceAfter = BigDecimal.ZERO;

    private Long jobCardId;

    private Long purchaseId;

    private String notes;

    private String createdBy;

    private LocalDateTime createdAt;

}
