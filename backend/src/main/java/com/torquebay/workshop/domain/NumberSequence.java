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

/**
 * Allocator for human readable document numbers (JC0001, INV0042 ...). Rows are locked pessimistically so two concurrent saves can never reuse a number.
 */
@Entity
@Table(name = "number_sequences")
@Getter
@Setter
@NoArgsConstructor
public class NumberSequence {

    @Id
    @GeneratedValue(strategy = GenerationType.IDENTITY)
    private Long id;

    private String seqKey;

    private String prefix;

    private Long nextValue;

    private Integer padWidth;

}
