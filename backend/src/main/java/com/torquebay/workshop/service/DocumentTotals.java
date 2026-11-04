package com.torquebay.workshop.service;

import com.torquebay.workshop.web.ApiException;

import java.math.BigDecimal;
import java.util.List;

/**
 * The one place quotation and invoice arithmetic happens.
 *
 * Order of operations, which matters for the paise:
 *   subtotal = sum of line totals
 *   taxable  = subtotal - discount
 *   tax      = taxable x taxPercent / 100
 *   total    = taxable + tax
 *
 * Discount is applied before tax, which is how Indian GST invoices are drawn up.
 */
public record DocumentTotals(
        BigDecimal subtotal,
        BigDecimal discountAmount,
        BigDecimal taxPercent,
        BigDecimal taxAmount,
        BigDecimal total
) {

    public static DocumentTotals compute(List<BigDecimal> lineTotals,
                                         BigDecimal discountAmount,
                                         BigDecimal taxPercent) {
        BigDecimal subtotal = Money.of(lineTotals.stream()
                .map(Money::nz)
                .reduce(BigDecimal.ZERO, BigDecimal::add));

        BigDecimal discount = Money.of(discountAmount);
        if (Money.isNegative(discount)) {
            throw ApiException.badRequest("A discount cannot be negative.");
        }
        if (discount.compareTo(subtotal) > 0) {
            throw ApiException.badRequest("The discount of " + Money.formatIndian(discount)
                    + " is more than the subtotal of " + Money.formatIndian(subtotal) + ".");
        }

        BigDecimal percent = Money.nz(taxPercent);
        if (Money.isNegative(percent) || percent.compareTo(new BigDecimal("100")) > 0) {
            throw ApiException.badRequest("The tax percentage must be between 0 and 100.");
        }

        BigDecimal taxable = Money.subtract(subtotal, discount);
        BigDecimal tax = Money.percentOf(taxable, percent);
        BigDecimal total = Money.add(taxable, tax);

        return new DocumentTotals(subtotal, discount, percent, tax, total);
    }
}
