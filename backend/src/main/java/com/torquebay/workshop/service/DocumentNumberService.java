package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.NumberSequence;
import com.torquebay.workshop.repo.NumberSequenceRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

/**
 * Hands out gap-free sequential document numbers (JC0001, INV0042, RCPT0007 ...).
 *
 * The sequence row is read with a pessimistic write lock inside the caller's
 * transaction, so an invoice that rolls back also rolls back its number and no
 * two documents can ever share one.
 */
@Service
@RequiredArgsConstructor
public class DocumentNumberService {

    public static final String JOB_CARD  = "JOB_CARD";
    public static final String QUOTATION = "QUOTATION";
    public static final String INVOICE   = "INVOICE";
    public static final String RECEIPT   = "RECEIPT";
    public static final String PURCHASE  = "PURCHASE";
    public static final String EMPLOYEE  = "EMPLOYEE";

    private final NumberSequenceRepository repo;
    private final SettingService settings;

    @Transactional(propagation = Propagation.MANDATORY)
    public String next(String key) {
        NumberSequence seq = repo.findAndLock(key).orElseGet(() -> {
            NumberSequence fresh = new NumberSequence();
            fresh.setSeqKey(key);
            fresh.setPrefix(key.substring(0, Math.min(3, key.length())));
            fresh.setNextValue(1L);
            fresh.setPadWidth(4);
            return repo.save(fresh);
        });

        long value = seq.getNextValue();
        seq.setNextValue(value + 1);
        repo.save(seq);

        String prefix = INVOICE.equals(key)
                ? settings.get("invoice.prefix", seq.getPrefix())
                : seq.getPrefix();

        return prefix + pad(value, seq.getPadWidth());
    }

    /** Peek at the next number without consuming it (used by the settings screen). */
    @Transactional(readOnly = true)
    public String preview(String key) {
        return repo.findAndLock(key)
                .map(s -> (INVOICE.equals(key) ? settings.get("invoice.prefix", s.getPrefix()) : s.getPrefix())
                        + pad(s.getNextValue(), s.getPadWidth()))
                .orElse(key + "0001");
    }

    /** Lets the owner align numbering with their old paper books. */
    @Transactional
    public void setNextValue(String key, long nextValue, String prefix, int padWidth) {
        if (nextValue < 1) {
            throw new IllegalArgumentException("The next number must be 1 or greater.");
        }
        NumberSequence seq = repo.findAndLock(key).orElseGet(() -> {
            NumberSequence fresh = new NumberSequence();
            fresh.setSeqKey(key);
            return fresh;
        });
        seq.setNextValue(nextValue);
        if (prefix != null && !prefix.isBlank()) {
            seq.setPrefix(prefix.trim());
        }
        if (padWidth >= 1 && padWidth <= 10) {
            seq.setPadWidth(padWidth);
        } else if (seq.getPadWidth() == null) {
            seq.setPadWidth(4);
        }
        repo.save(seq);
    }

    private static String pad(long value, Integer width) {
        int w = (width == null || width < 1) ? 4 : width;
        return String.format("%0" + w + "d", value);
    }
}
