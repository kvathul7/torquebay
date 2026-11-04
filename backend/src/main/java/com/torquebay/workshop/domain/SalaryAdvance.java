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
import java.time.LocalDate;
import java.time.LocalDateTime;

/**
 * Cash advanced to an employee, deducted from the next salary run.
 */
@Entity
@Table(name = "salary_advances")
@Getter
@Setter
@NoArgsConstructor
public class SalaryAdvance {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private Long employeeId;

    private BigDecimal amount = BigDecimal.ZERO;

    private LocalDate advanceDate;

    private boolean settled;

    private String notes;

    private LocalDateTime createdAt;

}
