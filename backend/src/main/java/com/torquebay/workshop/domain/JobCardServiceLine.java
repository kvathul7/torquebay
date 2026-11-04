package com.torquebay.workshop.domain;

import jakarta.persistence.Column;
import jakarta.persistence.Entity;
import jakarta.persistence.GeneratedValue;
import jakarta.persistence.GenerationType;
import jakarta.persistence.Id;
import jakarta.persistence.Table;

import lombok.Getter;
import lombok.NoArgsConstructor;
import lombok.Setter;
import java.math.BigDecimal;

/**
 * A service requested on a job card.
 */
@Entity
@Table(name = "job_card_services")
@Getter
@Setter
@NoArgsConstructor
public class JobCardServiceLine {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private Long jobCardId;

    private Long serviceId;

    private String description;

    private BigDecimal quantity = BigDecimal.ZERO;

    private BigDecimal unitPrice = BigDecimal.ZERO;

    private BigDecimal lineTotal = BigDecimal.ZERO;

    private boolean completed;

}
