package com.torquebay.workshop.service;

import java.math.BigDecimal;
import java.math.RoundingMode;

/**
 * Every rupee figure in the application passes through here.
 *
 * Rules: two decimal places, HALF_UP (the convention Indian invoices are
 * rounded with), and never a null. Quantities keep three decimals so fractional
 * metres of vinyl and litres of fluid are representable.
 */
public final class Money {

    public static final int MONEY_SCALE = 2;
    public static final int QTY_SCALE = 3;

    private Money() {
    }

    public static BigDecimal of(BigDecimal value) {
        return value == null ? BigDecimal.ZERO.setScale(MONEY_SCALE, RoundingMode.HALF_UP)
                             : value.setScale(MONEY_SCALE, RoundingMode.HALF_UP);
    }

    /** Scales a quantity to three decimals. A missing quantity is zero, never one. */
    public static BigDecimal qty(BigDecimal value) {
        return value == null ? BigDecimal.ZERO.setScale(QTY_SCALE, RoundingMode.HALF_UP)
                             : value.setScale(QTY_SCALE, RoundingMode.HALF_UP);
    }

    /**
     * Quantity for a document line, where a blank field means "one of these".
     * Kept separate from {@link #qty} so stock movements can never read a
     * missing quantity as a silent one-unit deduction.
     */
    public static BigDecimal qtyOrOne(BigDecimal value) {
        return (value == null || value.compareTo(BigDecimal.ZERO) == 0)
                ? BigDecimal.ONE.setScale(QTY_SCALE, RoundingMode.HALF_UP)
                : value.setScale(QTY_SCALE, RoundingMode.HALF_UP);
    }

    public static BigDecimal nz(BigDecimal value) {
        return value == null ? BigDecimal.ZERO : value;
    }

    public static BigDecimal add(BigDecimal a, BigDecimal b) {
        return of(nz(a).add(nz(b)));
    }

    public static BigDecimal subtract(BigDecimal a, BigDecimal b) {
        return of(nz(a).subtract(nz(b)));
    }

    /** quantity x unit price, rounded to paise. A blank quantity counts as one. */
    public static BigDecimal lineTotal(BigDecimal quantity, BigDecimal unitPrice) {
        return of(qtyOrOne(quantity).multiply(nz(unitPrice)));
    }

    /** percent of base, e.g. percentOf(1000, 18) = 180.00 */
    public static BigDecimal percentOf(BigDecimal base, BigDecimal percent) {
        return of(nz(base).multiply(nz(percent)).divide(new BigDecimal("100"), 6, RoundingMode.HALF_UP));
    }

    public static boolean isPositive(BigDecimal value) {
        return nz(value).compareTo(BigDecimal.ZERO) > 0;
    }

    public static boolean isNegative(BigDecimal value) {
        return nz(value).compareTo(BigDecimal.ZERO) < 0;
    }

    public static boolean isZero(BigDecimal value) {
        return nz(value).compareTo(BigDecimal.ZERO) == 0;
    }

    public static BigDecimal max(BigDecimal a, BigDecimal b) {
        return nz(a).compareTo(nz(b)) >= 0 ? of(a) : of(b);
    }

    /** Formats for display inside generated PDFs: 1,23,456.00 (Indian grouping). */
    public static String formatIndian(BigDecimal value) {
        BigDecimal v = of(value);
        boolean negative = v.signum() < 0;
        v = v.abs();
        String plain = v.toPlainString();
        String intPart = plain.substring(0, plain.indexOf('.'));
        String decPart = plain.substring(plain.indexOf('.') + 1);

        StringBuilder grouped = new StringBuilder();
        if (intPart.length() <= 3) {
            grouped.append(intPart);
        } else {
            String last3 = intPart.substring(intPart.length() - 3);
            String rest = intPart.substring(0, intPart.length() - 3);
            StringBuilder restGrouped = new StringBuilder();
            while (rest.length() > 2) {
                restGrouped.insert(0, "," + rest.substring(rest.length() - 2));
                rest = rest.substring(0, rest.length() - 2);
            }
            if (!rest.isEmpty()) {
                restGrouped.insert(0, rest);
            } else if (restGrouped.charAt(0) == ',') {
                restGrouped.deleteCharAt(0);
            }
            grouped.append(restGrouped).append(",").append(last3);
        }
        return (negative ? "-" : "") + grouped + "." + decPart;
    }
}
