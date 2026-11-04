package com.torquebay.workshop.pdf;

import com.lowagie.text.Font;
import com.lowagie.text.FontFactory;

import java.awt.Color;

/**
 * Shared look for every generated document.
 *
 * A note on the rupee sign: PDF base-14 fonts are Latin-1 only, and the glyph
 * for the Indian rupee sign is not in that set. Embedding a Unicode font would
 * mean shipping a font file with its own redistribution terms, so printed
 * documents use the configured text symbol ("Rs." by default) while the
 * on-screen interface uses the real symbol. Change it in Settings if your
 * stationery uses something else.
 */
public final class PdfTheme {

    public static final Color ORANGE      = new Color(0xFF, 0x6B, 0x1A);
    public static final Color CHARCOAL    = new Color(0x1E, 0x21, 0x26);
    public static final Color SLATE       = new Color(0x55, 0x5C, 0x66);
    public static final Color LIGHT_RULE  = new Color(0xDD, 0xE1, 0xE6);
    public static final Color TABLE_HEAD  = new Color(0x2B, 0x30, 0x38);
    public static final Color ZEBRA       = new Color(0xF6, 0xF7, 0xF9);

    private PdfTheme() {
    }

    public static Font title() {
        return FontFactory.getFont(FontFactory.HELVETICA_BOLD, 20, Font.NORMAL, CHARCOAL);
    }

    public static Font docType() {
        return FontFactory.getFont(FontFactory.HELVETICA_BOLD, 16, Font.NORMAL, ORANGE);
    }

    public static Font heading() {
        return FontFactory.getFont(FontFactory.HELVETICA_BOLD, 10.5f, Font.NORMAL, CHARCOAL);
    }

    public static Font label() {
        return FontFactory.getFont(FontFactory.HELVETICA, 8.5f, Font.NORMAL, SLATE);
    }

    public static Font body() {
        return FontFactory.getFont(FontFactory.HELVETICA, 9.5f, Font.NORMAL, CHARCOAL);
    }

    public static Font bodyBold() {
        return FontFactory.getFont(FontFactory.HELVETICA_BOLD, 9.5f, Font.NORMAL, CHARCOAL);
    }

    public static Font tableHead() {
        return FontFactory.getFont(FontFactory.HELVETICA_BOLD, 9, Font.NORMAL, Color.WHITE);
    }

    public static Font small() {
        return FontFactory.getFont(FontFactory.HELVETICA, 7.5f, Font.NORMAL, SLATE);
    }

    public static Font totalFont() {
        return FontFactory.getFont(FontFactory.HELVETICA_BOLD, 12, Font.NORMAL, CHARCOAL);
    }
}
