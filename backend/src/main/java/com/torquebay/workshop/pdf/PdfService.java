package com.torquebay.workshop.pdf;

import com.lowagie.text.Document;
import com.lowagie.text.DocumentException;
import com.lowagie.text.Element;
import com.lowagie.text.Image;
import com.lowagie.text.PageSize;
import com.lowagie.text.Paragraph;
import com.lowagie.text.Phrase;
import com.lowagie.text.Rectangle;
import com.lowagie.text.pdf.PdfPCell;
import com.lowagie.text.pdf.PdfPTable;
import com.lowagie.text.pdf.PdfWriter;
import com.torquebay.workshop.config.StoragePaths;
import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceItem;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobCardServiceLine;
import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.Quotation;
import com.torquebay.workshop.domain.QuotationItem;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.service.Money;
import com.torquebay.workshop.service.SettingService;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;

import java.awt.Color;
import java.io.ByteArrayOutputStream;
import java.io.IOException;
import java.math.BigDecimal;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.List;

/**
 * Builds the printable documents: invoices, receipts, quotations, job cards and
 * tabular reports. Everything is generated in memory and either streamed to the
 * browser or written into {@code <data-dir>/pdf/}.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class PdfService {

    private static final DateTimeFormatter DATE = DateTimeFormatter.ofPattern("dd-MM-yyyy");
    private static final DateTimeFormatter DATETIME = DateTimeFormatter.ofPattern("dd-MM-yyyy HH:mm");

    private final SettingService settings;
    private final StoragePaths paths;

    public record InvoiceDocument(Invoice invoice, Customer customer, Vehicle vehicle,
                                  JobCard jobCard, List<InvoiceItem> items, List<Payment> payments) {}

    public record QuotationDocument(Quotation quotation, Customer customer, Vehicle vehicle,
                                    List<QuotationItem> items) {}

    public record JobCardDocument(JobCard jobCard, Customer customer, Vehicle vehicle,
                                  List<JobCardServiceLine> services, List<String> assignedTo) {}

    public record ReportTable(String title, String subtitle,
                              List<String> headers, List<List<String>> rows,
                              List<Integer> rightAlignedColumns, List<String> footerNotes) {}

    // ---------------------------------------------------------------- invoice

    public byte[] invoice(InvoiceDocument doc) {
        return render(PageSize.A4, (document, writer) -> {
            Invoice inv = doc.invoice();
            businessHeader(document, "TAX INVOICE");

            document.add(twoColumnMeta(
                    new String[][]{
                            {"Invoice number", inv.getInvoiceNumber()},
                            {"Invoice date", fmt(inv.getInvoiceDate())},
                            {"Due date", inv.getDueDate() == null ? "On delivery" : fmt(inv.getDueDate())},
                            {"Job card", doc.jobCard() == null ? "-" : doc.jobCard().getJobNumber()},
                    },
                    partyBlock("BILL TO", doc.customer(), doc.vehicle())));

            document.add(spacer(10));
            document.add(itemTable(
                    doc.items().stream().map(i -> new Line(
                            i.getDescription(),
                            i.getItemType() == null ? "" : pretty(i.getItemType().name()),
                            i.getQuantity(), i.getUnitPrice(), i.getLineTotal())).toList()));

            document.add(spacer(6));
            document.add(totalsBlock(
                    inv.getSubtotal(), inv.getDiscountAmount(),
                    inv.getTaxPercent(), inv.getTaxAmount(), inv.getTotal(),
                    inv.getAmountPaid(), inv.getBalanceDue()));

            if (!doc.payments().isEmpty()) {
                document.add(spacer(12));
                document.add(new Paragraph("PAYMENT HISTORY", PdfTheme.heading()));
                document.add(spacer(4));
                PdfPTable pay = new PdfPTable(new float[]{2.2f, 2.4f, 2.2f, 2.6f, 2f});
                pay.setWidthPercentage(100);
                headerRow(pay, "Receipt", "Date", "Mode", "Reference", "Amount");
                boolean zebra = false;
                for (Payment p : doc.payments()) {
                    Color bg = zebra ? PdfTheme.ZEBRA : Color.WHITE;
                    zebra = !zebra;
                    bodyCell(pay, p.getReceiptNumber(), Element.ALIGN_LEFT, bg);
                    bodyCell(pay, fmt(p.getPaymentDate()), Element.ALIGN_LEFT, bg);
                    bodyCell(pay, p.getPaymentMode() == null ? "" : pretty(p.getPaymentMode().name()),
                            Element.ALIGN_LEFT, bg);
                    bodyCell(pay, p.getReferenceNo() == null ? "-" : p.getReferenceNo(),
                            Element.ALIGN_LEFT, bg);
                    bodyCell(pay, money(p.getAmount()), Element.ALIGN_RIGHT, bg);
                }
                document.add(pay);
            }

            if (inv.getNotes() != null && !inv.getNotes().isBlank()) {
                document.add(spacer(14));
                document.add(new Paragraph("TERMS & NOTES", PdfTheme.heading()));
                document.add(new Paragraph(inv.getNotes(), PdfTheme.label()));
            }
            signatureBlock(document);
        });
    }

    // --------------------------------------------------------------- quotation

    public byte[] quotation(QuotationDocument doc) {
        return render(PageSize.A4, (document, writer) -> {
            Quotation q = doc.quotation();
            businessHeader(document, "QUOTATION");

            document.add(twoColumnMeta(
                    new String[][]{
                            {"Quotation number", q.getQuotationNumber()},
                            {"Date", fmt(q.getQuoteDate())},
                            {"Valid until", q.getValidUntil() == null ? "-" : fmt(q.getValidUntil())},
                            {"Status", pretty(q.getStatus().name())},
                    },
                    partyBlock("PREPARED FOR", doc.customer(), doc.vehicle())));

            document.add(spacer(10));
            document.add(itemTable(
                    doc.items().stream().map(i -> new Line(
                            i.getDescription(),
                            i.getItemType() == null ? "" : pretty(i.getItemType().name()),
                            i.getQuantity(), i.getUnitPrice(), i.getLineTotal())).toList()));

            document.add(spacer(6));
            document.add(totalsBlock(q.getSubtotal(), q.getDiscountAmount(),
                    q.getTaxPercent(), q.getTaxAmount(), q.getTotal(), null, null));

            if (q.getTerms() != null && !q.getTerms().isBlank()) {
                document.add(spacer(14));
                document.add(new Paragraph("TERMS & CONDITIONS", PdfTheme.heading()));
                document.add(new Paragraph(q.getTerms(), PdfTheme.label()));
            }
            if (q.getNotes() != null && !q.getNotes().isBlank()) {
                document.add(spacer(8));
                document.add(new Paragraph("NOTES", PdfTheme.heading()));
                document.add(new Paragraph(q.getNotes(), PdfTheme.label()));
            }

            document.add(spacer(16));
            Paragraph accept = new Paragraph(
                    "To accept this quotation, reply to confirm or sign below. "
                            + "Work begins once the advance is received.", PdfTheme.label());
            document.add(accept);
            signatureBlock(document);
        });
    }

    // ------------------------------------------------------------------ receipt

    /** A5 landscape receipt, the size most counter printers are loaded with. */
    public byte[] receipt(Payment payment, Customer customer, String invoiceNumber,
                          BigDecimal balanceAfter) {
        return render(PageSize.A5.rotate(), (document, writer) -> {
            businessHeader(document, "PAYMENT RECEIPT");

            PdfPTable meta = new PdfPTable(new float[]{1f, 1f});
            meta.setWidthPercentage(100);
            meta.addCell(labelValueCell("Receipt number", payment.getReceiptNumber()));
            meta.addCell(labelValueCell("Date", fmt(payment.getPaymentDate())));
            meta.addCell(labelValueCell("Received from", customer.getName()));
            meta.addCell(labelValueCell("Phone", customer.getPhone()));
            meta.addCell(labelValueCell("Payment mode", pretty(payment.getPaymentMode().name())));
            meta.addCell(labelValueCell("Reference",
                    payment.getReferenceNo() == null ? "-" : payment.getReferenceNo()));
            meta.addCell(labelValueCell("Against invoice",
                    invoiceNumber == null ? "Advance payment" : invoiceNumber));
            meta.addCell(labelValueCell("Balance after",
                    balanceAfter == null ? "-" : money(balanceAfter)));
            document.add(meta);

            document.add(spacer(14));
            PdfPTable amount = new PdfPTable(new float[]{1f});
            amount.setWidthPercentage(100);
            PdfPCell cell = new PdfPCell(new Phrase(
                    "AMOUNT RECEIVED   " + money(payment.getAmount()), PdfTheme.totalFont()));
            cell.setBackgroundColor(new Color(0xFF, 0xF1, 0xE6));
            cell.setBorderColor(PdfTheme.ORANGE);
            cell.setBorderWidth(1.2f);
            cell.setPadding(12);
            cell.setHorizontalAlignment(Element.ALIGN_CENTER);
            amount.addCell(cell);
            document.add(amount);

            document.add(spacer(10));
            document.add(new Paragraph("Rupees " + inWords(payment.getAmount()) + " only.",
                    PdfTheme.body()));

            if (payment.getNotes() != null && !payment.getNotes().isBlank()) {
                document.add(spacer(8));
                document.add(new Paragraph(payment.getNotes(), PdfTheme.label()));
            }
            signatureBlock(document);
        });
    }

    // ----------------------------------------------------------------- job card

    public byte[] jobCard(JobCardDocument doc) {
        return render(PageSize.A4, (document, writer) -> {
            JobCard job = doc.jobCard();
            businessHeader(document, "JOB CARD");

            document.add(twoColumnMeta(
                    new String[][]{
                            {"Job number", job.getJobNumber()},
                            {"Opened", job.getCreatedAt() == null ? "-" : fmtTime(job.getCreatedAt())},
                            {"Promised", job.getPromisedDate() == null ? "-" : fmt(job.getPromisedDate())},
                            {"Status", pretty(job.getStatus().name())},
                            {"Odometer", job.getOdometerReading() == null ? "-"
                                    : job.getOdometerReading() + " km"},
                    },
                    partyBlock("CUSTOMER & VEHICLE", doc.customer(), doc.vehicle())));

            if (job.getDescription() != null && !job.getDescription().isBlank()) {
                document.add(spacer(10));
                document.add(new Paragraph("WORK REQUESTED", PdfTheme.heading()));
                document.add(new Paragraph(job.getDescription(), PdfTheme.body()));
            }

            if (!doc.services().isEmpty()) {
                document.add(spacer(10));
                document.add(itemTable(doc.services().stream().map(s -> new Line(
                        s.getDescription(), "Service",
                        s.getQuantity(), s.getUnitPrice(), s.getLineTotal())).toList()));
                document.add(spacer(6));
                PdfPTable est = new PdfPTable(new float[]{3f, 1.4f});
                est.setWidthPercentage(45);
                est.setHorizontalAlignment(Element.ALIGN_RIGHT);
                totalRow(est, "Estimated total", money(job.getEstimatedPrice()), true);
                document.add(est);
            }

            if (!doc.assignedTo().isEmpty()) {
                document.add(spacer(10));
                document.add(new Paragraph("ASSIGNED TO", PdfTheme.heading()));
                document.add(new Paragraph(String.join(", ", doc.assignedTo()), PdfTheme.body()));
            }

            document.add(spacer(14));
            document.add(new Paragraph("CUSTOMER APPROVAL", PdfTheme.heading()));
            document.add(new Paragraph(job.isCustomerApproved()
                    ? "Approved on " + (job.getApprovedAt() == null ? "-" : fmtTime(job.getApprovedAt()))
                      + (job.getCustomerApprovalNote() == null ? ""
                         : " - " + job.getCustomerApprovalNote())
                    : "Not yet approved. The customer's signature below authorises the work and "
                      + "the estimated charges above.", PdfTheme.body()));

            document.add(spacer(10));
            document.add(new Paragraph(
                    "The workshop is not responsible for articles left in the vehicle. "
                            + "Estimates may change if additional work is found necessary; any such "
                            + "change will be confirmed with the customer before proceeding.",
                    PdfTheme.small()));

            document.add(spacer(26));
            PdfPTable sign = new PdfPTable(new float[]{1f, 1f});
            sign.setWidthPercentage(100);
            sign.addCell(signCell("Customer signature"));
            sign.addCell(signCell("For " + settings.businessName()));
            document.add(sign);
        });
    }

    // ------------------------------------------------------------------- report

    public byte[] report(ReportTable table) {
        boolean wide = table.headers().size() > 6;
        return render(wide ? PageSize.A4.rotate() : PageSize.A4, (document, writer) -> {
            businessHeader(document, table.title().toUpperCase());
            if (table.subtitle() != null && !table.subtitle().isBlank()) {
                document.add(new Paragraph(table.subtitle(), PdfTheme.label()));
            }
            document.add(spacer(10));

            float[] widths = new float[table.headers().size()];
            for (int i = 0; i < widths.length; i++) {
                widths[i] = (i == 0) ? 2.2f : 1.4f;
            }
            PdfPTable t = new PdfPTable(widths);
            t.setWidthPercentage(100);
            t.setHeaderRows(1);
            headerRow(t, table.headers().toArray(new String[0]));

            boolean zebra = false;
            for (List<String> row : table.rows()) {
                Color bg = zebra ? PdfTheme.ZEBRA : Color.WHITE;
                zebra = !zebra;
                for (int i = 0; i < row.size(); i++) {
                    int align = table.rightAlignedColumns() != null
                            && table.rightAlignedColumns().contains(i)
                            ? Element.ALIGN_RIGHT : Element.ALIGN_LEFT;
                    bodyCell(t, row.get(i), align, bg);
                }
            }
            document.add(t);

            if (table.rows().isEmpty()) {
                document.add(spacer(10));
                document.add(new Paragraph("No records for this period.", PdfTheme.label()));
            }
            if (table.footerNotes() != null && !table.footerNotes().isEmpty()) {
                document.add(spacer(12));
                for (String note : table.footerNotes()) {
                    document.add(new Paragraph(note, PdfTheme.body()));
                }
            }
            document.add(spacer(14));
            document.add(new Paragraph("Generated " + LocalDateTime.now().format(DATETIME)
                    + " by " + settings.businessName() + " - TorqueBay", PdfTheme.small()));
        });
    }

    /** Writes a document into the persistent pdf folder and returns its path. */
    public Path save(String fileName, byte[] bytes) {
        Path target = paths.pdf().resolve(sanitise(fileName));
        try {
            Files.write(target, bytes);
        } catch (IOException e) {
            throw new java.io.UncheckedIOException("Could not write " + target, e);
        }
        return target;
    }

    // --------------------------------------------------------------- scaffolding

    private interface Body {
        void write(Document document, PdfWriter writer) throws DocumentException, IOException;
    }

    private byte[] render(Rectangle pageSize, Body body) {
        ByteArrayOutputStream out = new ByteArrayOutputStream();
        Document document = new Document(pageSize, 36, 36, 36, 42);
        try {
            PdfWriter writer = PdfWriter.getInstance(document, out);
            writer.setPageEvent(new FooterEvent(settings.businessName()));
            document.open();
            body.write(document, writer);
            document.close();
        } catch (DocumentException | IOException e) {
            throw new IllegalStateException("Could not generate the PDF: " + e.getMessage(), e);
        }
        return out.toByteArray();
    }

    private void businessHeader(Document document, String docType) throws DocumentException {
        PdfPTable head = new PdfPTable(new float[]{1.6f, 1f});
        head.setWidthPercentage(100);

        PdfPCell left = new PdfPCell();
        left.setBorder(Rectangle.NO_BORDER);
        left.setPadding(0);

        Image logo = loadLogo();
        if (logo != null) {
            logo.scaleToFit(130, 46);
            Paragraph logoPara = new Paragraph();
            logoPara.add(new com.lowagie.text.Chunk(logo, 0, 0));
            left.addElement(logoPara);
        }
        left.addElement(new Paragraph(settings.businessName(), PdfTheme.title()));
        String tagline = settings.get("business.tagline", "");
        if (!tagline.isBlank()) {
            left.addElement(new Paragraph(tagline, PdfTheme.label()));
        }
        left.addElement(new Paragraph(settings.get("business.address", ""), PdfTheme.label()));
        String contact = joinNonBlank(" | ",
                prefix("Phone ", settings.get("business.phone", "")),
                settings.get("business.email", ""),
                prefix("GSTIN ", settings.get("business.gstin", "")));
        if (!contact.isBlank()) {
            left.addElement(new Paragraph(contact, PdfTheme.label()));
        }
        head.addCell(left);

        PdfPCell right = new PdfPCell(new Paragraph(docType, PdfTheme.docType()));
        right.setBorder(Rectangle.NO_BORDER);
        right.setHorizontalAlignment(Element.ALIGN_RIGHT);
        right.setVerticalAlignment(Element.ALIGN_TOP);
        head.addCell(right);
        document.add(head);

        document.add(spacer(6));
        PdfPTable rule = new PdfPTable(1);
        rule.setWidthPercentage(100);
        PdfPCell bar = new PdfPCell();
        bar.setFixedHeight(2.5f);
        bar.setBackgroundColor(PdfTheme.ORANGE);
        bar.setBorder(Rectangle.NO_BORDER);
        rule.addCell(bar);
        document.add(rule);
        document.add(spacer(10));
    }

    private Image loadLogo() {
        String file = settings.getRaw("business.logoFile");
        if (file == null || file.isBlank()) {
            return null;
        }
        try {
            Path p = paths.root().resolve("branding").resolve(file).normalize();
            if (!p.startsWith(paths.root()) || !Files.isReadable(p)) {
                return null;
            }
            return Image.getInstance(Files.readAllBytes(p));
        } catch (Exception e) {
            log.warn("Could not load the business logo {}: {}", file, e.getMessage());
            return null;
        }
    }

    private PdfPTable twoColumnMeta(String[][] metaPairs, PdfPCell partyCell) {
        PdfPTable outer = new PdfPTable(new float[]{1.15f, 1f});
        outer.setWidthPercentage(100);

        PdfPCell metaCell = new PdfPCell();
        metaCell.setBorder(Rectangle.NO_BORDER);
        metaCell.setPadding(0);
        PdfPTable meta = new PdfPTable(new float[]{1f, 1.3f});
        meta.setWidthPercentage(100);
        for (String[] pair : metaPairs) {
            PdfPCell k = new PdfPCell(new Phrase(pair[0], PdfTheme.label()));
            k.setBorder(Rectangle.NO_BORDER);
            k.setPaddingBottom(4);
            PdfPCell v = new PdfPCell(new Phrase(pair[1] == null ? "-" : pair[1], PdfTheme.bodyBold()));
            v.setBorder(Rectangle.NO_BORDER);
            v.setPaddingBottom(4);
            meta.addCell(k);
            meta.addCell(v);
        }
        metaCell.addElement(meta);
        outer.addCell(metaCell);
        outer.addCell(partyCell);
        return outer;
    }

    private PdfPCell partyBlock(String heading, Customer customer, Vehicle vehicle) {
        PdfPCell cell = new PdfPCell();
        cell.setBackgroundColor(PdfTheme.ZEBRA);
        cell.setBorderColor(PdfTheme.LIGHT_RULE);
        cell.setPadding(10);
        cell.addElement(new Paragraph(heading, PdfTheme.heading()));
        cell.addElement(new Paragraph(customer.getName(), PdfTheme.bodyBold()));
        if (customer.getPhone() != null) {
            cell.addElement(new Paragraph(customer.getPhone(), PdfTheme.body()));
        }
        if (customer.getAddress() != null && !customer.getAddress().isBlank()) {
            cell.addElement(new Paragraph(customer.getAddress(), PdfTheme.label()));
        }
        if (customer.getEmail() != null && !customer.getEmail().isBlank()) {
            cell.addElement(new Paragraph(customer.getEmail(), PdfTheme.label()));
        }
        if (vehicle != null) {
            cell.addElement(spacer(5));
            cell.addElement(new Paragraph(vehicle.getRegistrationNo(), PdfTheme.bodyBold()));
            String desc = joinNonBlank(" ", vehicle.getBrand(), vehicle.getModel(),
                    vehicle.getColor() == null ? "" : "(" + vehicle.getColor() + ")");
            if (!desc.isBlank()) {
                cell.addElement(new Paragraph(desc, PdfTheme.label()));
            }
        }
        return cell;
    }

    private record Line(String description, String type, BigDecimal qty,
                        BigDecimal unitPrice, BigDecimal lineTotal) {}

    private PdfPTable itemTable(List<Line> lines) {
        PdfPTable t = new PdfPTable(new float[]{0.5f, 4.2f, 1.1f, 0.9f, 1.3f, 1.4f});
        t.setWidthPercentage(100);
        t.setHeaderRows(1);
        headerRow(t, "#", "Description", "Type", "Qty", "Rate", "Amount");

        int n = 1;
        boolean zebra = false;
        for (Line l : lines) {
            Color bg = zebra ? PdfTheme.ZEBRA : Color.WHITE;
            zebra = !zebra;
            bodyCell(t, String.valueOf(n++), Element.ALIGN_CENTER, bg);
            bodyCell(t, l.description(), Element.ALIGN_LEFT, bg);
            bodyCell(t, l.type(), Element.ALIGN_LEFT, bg);
            bodyCell(t, trimQty(l.qty()), Element.ALIGN_RIGHT, bg);
            bodyCell(t, money(l.unitPrice()), Element.ALIGN_RIGHT, bg);
            bodyCell(t, money(l.lineTotal()), Element.ALIGN_RIGHT, bg);
        }
        if (lines.isEmpty()) {
            PdfPCell empty = new PdfPCell(new Phrase("No line items.", PdfTheme.label()));
            empty.setColspan(6);
            empty.setPadding(10);
            empty.setHorizontalAlignment(Element.ALIGN_CENTER);
            t.addCell(empty);
        }
        return t;
    }

    private PdfPTable totalsBlock(BigDecimal subtotal, BigDecimal discount,
                                  BigDecimal taxPercent, BigDecimal taxAmount, BigDecimal total,
                                  BigDecimal paid, BigDecimal balance) {
        PdfPTable t = new PdfPTable(new float[]{3f, 1.5f});
        t.setWidthPercentage(48);
        t.setHorizontalAlignment(Element.ALIGN_RIGHT);

        totalRow(t, "Subtotal", money(subtotal), false);
        if (Money.isPositive(discount)) {
            totalRow(t, "Discount", "- " + money(discount), false);
        }
        if (Money.isPositive(taxAmount)) {
            String label = settings.get("tax.label", "GST") + " @ "
                    + stripZeros(taxPercent) + "%";
            totalRow(t, label, money(taxAmount), false);
        }
        totalRow(t, "Total", money(total), true);
        if (paid != null) {
            totalRow(t, "Paid", money(paid), false);
            totalRow(t, "Balance due", money(balance), true);
        }
        return t;
    }

    private void totalRow(PdfPTable t, String label, String value, boolean strong) {
        PdfPCell k = new PdfPCell(new Phrase(label, strong ? PdfTheme.bodyBold() : PdfTheme.label()));
        k.setHorizontalAlignment(Element.ALIGN_RIGHT);
        k.setPadding(6);
        PdfPCell v = new PdfPCell(new Phrase(value, strong ? PdfTheme.bodyBold() : PdfTheme.body()));
        v.setHorizontalAlignment(Element.ALIGN_RIGHT);
        v.setPadding(6);
        if (strong) {
            k.setBackgroundColor(new Color(0xFF, 0xF1, 0xE6));
            v.setBackgroundColor(new Color(0xFF, 0xF1, 0xE6));
        }
        k.setBorderColor(PdfTheme.LIGHT_RULE);
        v.setBorderColor(PdfTheme.LIGHT_RULE);
        t.addCell(k);
        t.addCell(v);
    }

    private void headerRow(PdfPTable t, String... headers) {
        for (String h : headers) {
            PdfPCell c = new PdfPCell(new Phrase(h, PdfTheme.tableHead()));
            c.setBackgroundColor(PdfTheme.TABLE_HEAD);
            c.setBorderColor(PdfTheme.TABLE_HEAD);
            c.setPadding(7);
            t.addCell(c);
        }
    }

    private void bodyCell(PdfPTable t, String text, int align, Color background) {
        PdfPCell c = new PdfPCell(new Phrase(text == null ? "" : text, PdfTheme.body()));
        c.setHorizontalAlignment(align);
        c.setBackgroundColor(background);
        c.setBorderColor(PdfTheme.LIGHT_RULE);
        c.setPadding(6);
        t.addCell(c);
    }

    private PdfPCell labelValueCell(String label, String value) {
        PdfPCell c = new PdfPCell();
        c.setBorder(Rectangle.NO_BORDER);
        c.setPaddingBottom(7);
        c.addElement(new Paragraph(label, PdfTheme.label()));
        c.addElement(new Paragraph(value == null ? "-" : value, PdfTheme.bodyBold()));
        return c;
    }

    private PdfPCell signCell(String caption) {
        PdfPCell c = new PdfPCell();
        c.setBorder(Rectangle.NO_BORDER);
        c.setPaddingTop(28);
        Paragraph rule = new Paragraph("______________________________", PdfTheme.label());
        c.addElement(rule);
        c.addElement(new Paragraph(caption, PdfTheme.label()));
        return c;
    }

    private void signatureBlock(Document document) throws DocumentException {
        document.add(spacer(24));
        PdfPTable sign = new PdfPTable(new float[]{1f, 1f});
        sign.setWidthPercentage(100);
        sign.addCell(signCell("Customer signature"));
        sign.addCell(signCell("For " + settings.businessName()));
        document.add(sign);
    }

    private static Paragraph spacer(float height) {
        Paragraph p = new Paragraph(" ");
        p.setLeading(height);
        return p;
    }

    // ------------------------------------------------------------------ helpers

    private String money(BigDecimal value) {
        return settings.currencySymbol() + " " + Money.formatIndian(value);
    }

    private static String trimQty(BigDecimal qty) {
        if (qty == null) return "1";
        return qty.stripTrailingZeros().toPlainString();
    }

    private static String stripZeros(BigDecimal v) {
        return v == null ? "0" : v.stripTrailingZeros().toPlainString();
    }

    private static String fmt(LocalDate d) {
        return d == null ? "-" : d.format(DATE);
    }

    private static String fmtTime(LocalDateTime d) {
        return d == null ? "-" : d.format(DATETIME);
    }

    /** CASH_ON_DELIVERY -> "Cash on delivery". Shared with the report builder. */
    public static String pretty(String enumName) {
        if (enumName == null || enumName.isBlank()) return "";
        String lower = enumName.toLowerCase().replace('_', ' ');
        return Character.toUpperCase(lower.charAt(0)) + lower.substring(1);
    }

    private static String prefix(String p, String value) {
        return (value == null || value.isBlank()) ? "" : p + value;
    }

    private static String joinNonBlank(String sep, String... parts) {
        return java.util.Arrays.stream(parts)
                .filter(s -> s != null && !s.isBlank())
                .reduce((a, b) -> a + sep + b)
                .orElse("");
    }

    private static String sanitise(String fileName) {
        return fileName.replaceAll("[^A-Za-z0-9._-]", "_");
    }

    /** Indian numbering words for the receipt. Handles up to 99,99,99,999. */
    static String inWords(BigDecimal amount) {
        long rupees = Money.of(amount).longValue();
        int paise = Money.of(amount).remainder(BigDecimal.ONE)
                .multiply(new BigDecimal("100")).intValue();
        String words = numberToWords(rupees);
        if (paise > 0) {
            words += " and " + numberToWords(paise) + " paise";
        }
        return words;
    }

    private static final String[] ONES = {
            "", "One", "Two", "Three", "Four", "Five", "Six", "Seven", "Eight", "Nine", "Ten",
            "Eleven", "Twelve", "Thirteen", "Fourteen", "Fifteen", "Sixteen", "Seventeen",
            "Eighteen", "Nineteen"};
    private static final String[] TENS = {
            "", "", "Twenty", "Thirty", "Forty", "Fifty", "Sixty", "Seventy", "Eighty", "Ninety"};

    private static String numberToWords(long n) {
        if (n == 0) return "Zero";
        StringBuilder sb = new StringBuilder();
        if (n >= 10_000_000) {
            sb.append(numberToWords(n / 10_000_000)).append(" Crore ");
            n %= 10_000_000;
        }
        if (n >= 100_000) {
            sb.append(numberToWords(n / 100_000)).append(" Lakh ");
            n %= 100_000;
        }
        if (n >= 1_000) {
            sb.append(numberToWords(n / 1_000)).append(" Thousand ");
            n %= 1_000;
        }
        if (n >= 100) {
            sb.append(ONES[(int) (n / 100)]).append(" Hundred ");
            n %= 100;
        }
        if (n >= 20) {
            sb.append(TENS[(int) (n / 10)]).append(" ");
            n %= 10;
        }
        if (n > 0) {
            sb.append(ONES[(int) n]).append(" ");
        }
        return sb.toString().trim().replaceAll("\\s+", " ");
    }

    /** Page number footer on every page. */
    private static class FooterEvent extends com.lowagie.text.pdf.PdfPageEventHelper {
        private final String businessName;

        FooterEvent(String businessName) {
            this.businessName = businessName;
        }

        @Override
        public void onEndPage(PdfWriter writer, Document document) {
            Rectangle page = document.getPageSize();
            com.lowagie.text.pdf.PdfContentByte cb = writer.getDirectContent();
            Phrase footer = new Phrase(
                    businessName + "  -  page " + writer.getPageNumber(), PdfTheme.small());
            com.lowagie.text.pdf.ColumnText.showTextAligned(cb, Element.ALIGN_CENTER, footer,
                    (page.getLeft() + page.getRight()) / 2, page.getBottom() + 20, 0);
        }
    }
}
