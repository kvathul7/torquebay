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
 * A member of workshop staff.
 */
@Entity
@Table(name = "employees")
@Getter
@Setter
@NoArgsConstructor
public class Employee {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String employeeCode;

    private String name;

    private String phone;

    private String designation;

    private LocalDate joinDate;

    private BigDecimal monthlySalary = BigDecimal.ZERO;

    private BigDecimal commissionPercent = BigDecimal.ZERO;

    private String address;

    private String notes;

    private boolean active;

    private LocalDateTime createdAt;

}
