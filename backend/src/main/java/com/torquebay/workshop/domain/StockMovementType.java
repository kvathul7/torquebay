package com.torquebay.workshop.domain;

/**
 * Every change to on-hand stock is one of these, and each writes an audit row.
 */
public enum StockMovementType {
    OPENING,
    PURCHASE,
    CONSUMPTION,
    RETURN,
    DAMAGE,
    ADJUSTMENT
}
