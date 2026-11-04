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
 * An employee assigned to a job card, with their commission.
 */
@Entity
@Table(name = "job_card_employees")
@Getter
@Setter
@NoArgsConstructor
public class JobCardEmployee {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private Long jobCardId;

    private Long employeeId;

    private String roleInJob;

    private BigDecimal commissionAmount = BigDecimal.ZERO;

}
