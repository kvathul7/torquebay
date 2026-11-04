package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Expense;
import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceStatus;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobStatus;
import com.torquebay.workshop.domain.Payment;
import com.torquebay.workshop.domain.Product;
import com.torquebay.workshop.domain.Purchase;
import com.torquebay.workshop.pdf.PdfService;
import com.torquebay.workshop.repo.InvoiceRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.JobCardServiceLineRepository;
import com.torquebay.workshop.repo.PaymentRepository;
import com.torquebay.workshop.repo.ProductRepository;
import com.torquebay.workshop.repo.StockMovementRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.YearMonth;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

/**
 * Business reporting.
 *
 * Each report is built once as a {@link Report} - a title, column headers and
 * string rows - and then rendered to the screen, to CSV, or to PDF from that
 * single structure, so the three can never show different numbers.
 */
@Service
@RequiredArgsConstructor
public class ReportService {

    private static final DateTimeFormatter DATE = DateTimeFormatter.ofPattern("dd-MM-yyyy");

    private final InvoiceRepository invoices;
    private final PaymentRepository payments;
    private final JobCardRepository jobCards;
    private final JobCardServiceLineRepository jobLines;
    private final ProductRepository products;
    private final StockMovementRepository stockMovements;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final ExpenseService expenses;
    private final EmployeeService employees;
    private final SupplierService suppliers;
    private final SettingService settings;
    private final PdfService pdf;

    /** A rendered report: headers plus pre-formatted rows, ready for any output. */
    public record Report(String key, String title, String subtitle,
                         List<String> headers, List<List<String>> rows,
                         List<Integer> numericColumns, List<String> totals,
                         Map<String, String> summary) {}

    public record ReportDescriptor(String key, String title, String description,
                                   boolean needsDateRange) {}

    @Transactional(readOnly = true)
    public List<ReportDescriptor> available() {
        return List.of(
                new ReportDescriptor("daily-sales", "Daily Sales",
                        "Invoices raised and money collected, day by day.", true),
                new ReportDescriptor("monthly-sales", "Monthly Sales",
                        "Revenue, collections and expenses per month.", true),
                new ReportDescriptor("annual-sales", "Annual Sales",
                        "Financial year summary, month by month.", false),
                new ReportDescriptor("outstanding", "Outstanding Balances",
                        "Every invoice with money still owed.", false),
                new ReportDescriptor("completed-jobs", "Completed Jobs",
                        "Jobs delivered in the period with turnaround time.", true),
                new ReportDescriptor("popular-services", "Most Popular Services",
                        "Which services are sold most often.", false),
                new ReportDescriptor("employee-performance", "Employee Performance",
                        "Jobs assigned, delivered and commission earned.", true),
                new ReportDescriptor("inventory-valuation", "Inventory Valuation",
                        "Stock on hand at cost and at selling price.", false),
                new ReportDescriptor("low-stock", "Low Stock",
                        "Items at or below their reorder level.", false),
                new ReportDescriptor("job-profitability", "Job Profitability",
                        "Estimated profit per invoiced job.", true),
                new ReportDescriptor("expenses", "Expense Report",
                        "Expenses by category for the period.", true),
                new ReportDescriptor("supplier-dues", "Supplier Dues",
                        "What is still owed to each supplier.", false),
                new ReportDescriptor("payment-modes", "Collections by Payment Mode",
                        "How customers paid during the period.", true));
    }

    @Transactional(readOnly = true)
    public Report build(String key, LocalDate from, LocalDate to) {
        LocalDate f = from == null ? LocalDate.now().withDayOfMonth(1) : from;
        LocalDate t = to == null ? LocalDate.now() : to;
        if (t.isBefore(f)) {
            throw ApiException.badRequest("The end date cannot be before the start date.");
        }
        return switch (key) {
            case "daily-sales"          -> dailySales(f, t);
            case "monthly-sales"        -> monthlySales(f, t);
            case "annual-sales"         -> annualSales(t);
            case "outstanding"          -> outstanding();
            case "completed-jobs"       -> completedJobs(f, t);
            case "popular-services"     -> popularServices();
            case "employee-performance" -> employeePerformance(f, t);
            case "inventory-valuation"  -> inventoryValuation();
            case "low-stock"            -> lowStock();
            case "job-profitability"    -> jobProfitability(f, t);
            case "expenses"             -> expenseReport(f, t);
            case "supplier-dues"        -> supplierDues();
            case "payment-modes"        -> paymentModes(f, t);
            default -> throw ApiException.badRequest("There is no report called \"" + key + "\".");
        };
    }

    // ------------------------------------------------------------------- reports

    private Report dailySales(LocalDate from, LocalDate to) {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal totalRevenue = BigDecimal.ZERO;
        BigDecimal totalCollected = BigDecimal.ZERO;
        BigDecimal totalExpenses = BigDecimal.ZERO;
        long invoiceCount = 0;

        for (LocalDate d = from; !d.isAfter(to); d = d.plusDays(1)) {
            List<Invoice> dayInvoices = invoices.findByInvoiceDateBetweenOrderByInvoiceDateAsc(d, d)
                    .stream().filter(i -> i.getStatus() != InvoiceStatus.CANCELLED).toList();
            BigDecimal revenue = Money.of(invoices.revenueBetween(d, d));
            BigDecimal collected = Money.of(payments.collectedBetween(d, d));
            BigDecimal spent = expenses.totalBetween(d, d);

            if (dayInvoices.isEmpty() && Money.isZero(collected) && Money.isZero(spent)) {
                continue;   // skip days the workshop was closed
            }
            rows.add(List.of(d.format(DATE), String.valueOf(dayInvoices.size()),
                    plain(revenue), plain(collected), plain(spent),
                    plain(Money.subtract(revenue, spent))));
            totalRevenue = Money.add(totalRevenue, revenue);
            totalCollected = Money.add(totalCollected, collected);
            totalExpenses = Money.add(totalExpenses, spent);
            invoiceCount += dayInvoices.size();
        }

        return new Report("daily-sales", "Daily Sales", period(from, to),
                List.of("Date", "Invoices", "Revenue", "Collected", "Expenses", "Net"),
                rows, List.of(1, 2, 3, 4, 5),
                List.of("Total", String.valueOf(invoiceCount), plain(totalRevenue),
                        plain(totalCollected), plain(totalExpenses),
                        plain(Money.subtract(totalRevenue, totalExpenses))),
                summaryOf(
                        "Revenue billed", money(totalRevenue),
                        "Cash collected", money(totalCollected),
                        "Expenses", money(totalExpenses),
                        "Net of expenses", money(Money.subtract(totalRevenue, totalExpenses))));
    }

    private Report monthlySales(LocalDate from, LocalDate to) {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal tRev = BigDecimal.ZERO;
        BigDecimal tColl = BigDecimal.ZERO;
        BigDecimal tExp = BigDecimal.ZERO;
        BigDecimal tParts = BigDecimal.ZERO;

        YearMonth start = YearMonth.from(from);
        YearMonth end = YearMonth.from(to);
        for (YearMonth ym = start; !ym.isAfter(end); ym = ym.plusMonths(1)) {
            LocalDate ms = ym.atDay(1);
            LocalDate me = ym.atEndOfMonth();
            BigDecimal revenue = Money.of(invoices.revenueBetween(ms, me));
            BigDecimal collected = Money.of(payments.collectedBetween(ms, me));
            BigDecimal spent = expenses.totalBetween(ms, me);
            BigDecimal parts = Money.of(invoices.partsCostBetween(ms, me));
            BigDecimal profit = Money.subtract(Money.subtract(revenue, parts), spent);

            rows.add(List.of(ym.toString(), plain(revenue), plain(collected),
                    plain(parts), plain(spent), plain(profit)));
            tRev = Money.add(tRev, revenue);
            tColl = Money.add(tColl, collected);
            tExp = Money.add(tExp, spent);
            tParts = Money.add(tParts, parts);
        }

        BigDecimal totalProfit = Money.subtract(Money.subtract(tRev, tParts), tExp);
        return new Report("monthly-sales", "Monthly Sales", period(from, to),
                List.of("Month", "Revenue", "Collected", "Parts cost", "Expenses", "Est. profit"),
                rows, List.of(1, 2, 3, 4, 5),
                List.of("Total", plain(tRev), plain(tColl), plain(tParts),
                        plain(tExp), plain(totalProfit)),
                summaryOf("Revenue", money(tRev), "Parts cost", money(tParts),
                        "Expenses", money(tExp), "Estimated profit", money(totalProfit)));
    }

    private Report annualSales(LocalDate on) {
        LocalDate fyStart = settings.financialYearStart(on);
        LocalDate fyEnd = settings.financialYearEnd(on);
        Report monthly = monthlySales(fyStart, fyEnd);
        return new Report("annual-sales",
                "Annual Sales (FY " + fyStart.getYear() + "-" + (fyEnd.getYear() % 100) + ")",
                "Financial year " + fyStart.format(DATE) + " to " + fyEnd.format(DATE),
                monthly.headers(), monthly.rows(), monthly.numericColumns(),
                monthly.totals(), monthly.summary());
    }

    private Report outstanding() {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal total = BigDecimal.ZERO;
        for (Invoice inv : invoices.findByStatusInOrderByInvoiceDateAsc(
                List.of(InvoiceStatus.UNPAID, InvoiceStatus.PARTIALLY_PAID))) {
            var customer = customers.byId(inv.getCustomerId());
            long ageDays = java.time.temporal.ChronoUnit.DAYS.between(inv.getInvoiceDate(), LocalDate.now());
            rows.add(List.of(inv.getInvoiceNumber(), inv.getInvoiceDate().format(DATE),
                    customer.getName(), customer.getPhone(),
                    plain(inv.getTotal()), plain(inv.getAmountPaid()),
                    plain(inv.getBalanceDue()), String.valueOf(ageDays)));
            total = Money.add(total, inv.getBalanceDue());
        }
        return new Report("outstanding", "Outstanding Balances",
                "All unpaid and partly paid invoices as at " + LocalDate.now().format(DATE),
                List.of("Invoice", "Date", "Customer", "Phone", "Total", "Paid", "Balance", "Days"),
                rows, List.of(4, 5, 6, 7),
                List.of("Total", "", "", "", "", "", plain(total), ""),
                summaryOf("Invoices outstanding", String.valueOf(rows.size()),
                        "Total receivable", money(total)));
    }

    private Report completedJobs(LocalDate from, LocalDate to) {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal totalValue = BigDecimal.ZERO;
        long totalDays = 0;
        int counted = 0;

        for (JobCard job : jobCards.findByStatusOrderByPromisedDateAsc(JobStatus.DELIVERED)) {
            if (job.getDeliveredAt() == null) {
                continue;
            }
            LocalDate delivered = job.getDeliveredAt().toLocalDate();
            if (delivered.isBefore(from) || delivered.isAfter(to)) {
                continue;
            }
            LocalDate opened = job.getCreatedAt() == null ? delivered : job.getCreatedAt().toLocalDate();
            long turnaround = java.time.temporal.ChronoUnit.DAYS.between(opened, delivered);
            Invoice inv = invoices.findByJobCardId(job.getId()).stream().findFirst().orElse(null);
            BigDecimal value = inv == null ? job.getEstimatedPrice() : inv.getTotal();

            rows.add(List.of(job.getJobNumber(),
                    vehicles.byId(job.getVehicleId()).getRegistrationNo(),
                    customers.byId(job.getCustomerId()).getName(),
                    opened.format(DATE), delivered.format(DATE),
                    String.valueOf(turnaround),
                    inv == null ? "not invoiced" : inv.getInvoiceNumber(),
                    plain(value)));
            totalValue = Money.add(totalValue, value);
            totalDays += turnaround;
            counted++;
        }

        String avg = counted == 0 ? "0" : String.valueOf(Math.round((double) totalDays / counted));
        return new Report("completed-jobs", "Completed Jobs", period(from, to),
                List.of("Job", "Vehicle", "Customer", "Opened", "Delivered",
                        "Days", "Invoice", "Value"),
                rows, List.of(5, 7),
                List.of("Total", "", "", "", "", avg + " avg", "", plain(totalValue)),
                summaryOf("Jobs delivered", String.valueOf(counted),
                        "Average turnaround", avg + " days",
                        "Total value", money(totalValue)));
    }

    private Report popularServices() {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal total = BigDecimal.ZERO;
        long count = 0;
        for (Object[] row : jobLines.popularityByDescription()) {
            String description = (String) row[0];
            long times = (Long) row[1];
            BigDecimal value = Money.of((BigDecimal) row[2]);
            rows.add(List.of(description, String.valueOf(times), plain(value)));
            total = Money.add(total, value);
            count += times;
        }
        return new Report("popular-services", "Most Popular Services",
                "Ranked by how often each appears on a job card",
                List.of("Service", "Times sold", "Value"), rows, List.of(1, 2),
                List.of("Total", String.valueOf(count), plain(total)),
                summaryOf("Distinct services", String.valueOf(rows.size()),
                        "Total line value", money(total)));
    }

    private Report employeePerformance(LocalDate from, LocalDate to) {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal totalCommission = BigDecimal.ZERO;
        long assigned = 0;
        long delivered = 0;
        for (var row : employees.performance(from, to)) {
            rows.add(List.of(row.employeeName(), String.valueOf(row.jobsAssigned()),
                    String.valueOf(row.jobsDelivered()), plain(row.commissionEarned())));
            totalCommission = Money.add(totalCommission, row.commissionEarned());
            assigned += row.jobsAssigned();
            delivered += row.jobsDelivered();
        }
        return new Report("employee-performance", "Employee Performance", period(from, to),
                List.of("Employee", "Jobs assigned", "Jobs delivered", "Commission"),
                rows, List.of(1, 2, 3),
                List.of("Total", String.valueOf(assigned), String.valueOf(delivered),
                        plain(totalCommission)),
                summaryOf("Jobs assigned", String.valueOf(assigned),
                        "Jobs delivered", String.valueOf(delivered),
                        "Commission payable", money(totalCommission)));
    }

    private Report inventoryValuation() {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal atCost = BigDecimal.ZERO;
        BigDecimal atSelling = BigDecimal.ZERO;
        for (Product p : products.findAllByOrderByNameAsc()) {
            if (!p.isActive()) {
                continue;
            }
            BigDecimal cost = Money.lineTotal(p.getStockQuantity(), p.getPurchasePrice());
            BigDecimal sell = Money.lineTotal(p.getStockQuantity(), p.getSellingPrice());
            rows.add(List.of(p.getSku(), p.getName(), p.getCategory() == null ? "" : p.getCategory(),
                    qty(p.getStockQuantity()) + " " + p.getUnit(),
                    plain(p.getPurchasePrice()), plain(cost), plain(sell)));
            atCost = Money.add(atCost, cost);
            atSelling = Money.add(atSelling, sell);
        }
        return new Report("inventory-valuation", "Inventory Valuation",
                "Stock on hand as at " + LocalDate.now().format(DATE),
                List.of("SKU", "Item", "Category", "On hand", "Unit cost",
                        "Value at cost", "Value at selling"),
                rows, List.of(4, 5, 6),
                List.of("Total", "", "", "", "", plain(atCost), plain(atSelling)),
                summaryOf("Items stocked", String.valueOf(rows.size()),
                        "Value at cost", money(atCost),
                        "Value at selling price", money(atSelling),
                        "Potential margin", money(Money.subtract(atSelling, atCost))));
    }

    private Report lowStock() {
        List<List<String>> rows = new ArrayList<>();
        for (Product p : products.findLowStock()) {
            BigDecimal shortfall = Money.qty(
                    Money.nz(p.getReorderLevel()).subtract(Money.nz(p.getStockQuantity())));
            rows.add(List.of(p.getSku(), p.getName(),
                    qty(p.getStockQuantity()) + " " + p.getUnit(),
                    qty(p.getReorderLevel()), qty(shortfall),
                    plain(Money.lineTotal(shortfall, p.getPurchasePrice()))));
        }
        return new Report("low-stock", "Low Stock",
                "Items at or below their reorder level",
                List.of("SKU", "Item", "On hand", "Reorder level", "Shortfall", "Cost to refill"),
                rows, List.of(2, 3, 4, 5), List.of(),
                summaryOf("Items to reorder", String.valueOf(rows.size())));
    }

    private Report jobProfitability(LocalDate from, LocalDate to) {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal totalRevenue = BigDecimal.ZERO;
        BigDecimal totalParts = BigDecimal.ZERO;
        BigDecimal totalCommission = BigDecimal.ZERO;

        for (Invoice inv : invoices.findByInvoiceDateBetweenOrderByInvoiceDateAsc(from, to)) {
            if (inv.getStatus() == InvoiceStatus.CANCELLED) {
                continue;
            }
            BigDecimal netRevenue = Money.subtract(inv.getTotal(), inv.getTaxAmount());
            BigDecimal partsCost = Money.of(inv.getCostOfParts());

            BigDecimal commission = BigDecimal.ZERO;
            String jobNumber = "-";
            if (inv.getJobCardId() != null) {
                JobCard job = jobCards.findById(inv.getJobCardId()).orElse(null);
                if (job != null) {
                    jobNumber = job.getJobNumber();
                }
                // Parts issued on the floor also count against this job.
                partsCost = Money.max(partsCost,
                        Money.of(stockMovements.consumedCostForJob(inv.getJobCardId())));
            }

            BigDecimal profit = Money.subtract(Money.subtract(netRevenue, partsCost), commission);
            String marginPct = Money.isPositive(netRevenue)
                    ? profit.multiply(new BigDecimal("100"))
                            .divide(netRevenue, 1, java.math.RoundingMode.HALF_UP).toPlainString()
                    : "0.0";

            rows.add(List.of(inv.getInvoiceNumber(), jobNumber,
                    customers.byId(inv.getCustomerId()).getName(),
                    plain(netRevenue), plain(partsCost), plain(profit), marginPct));
            totalRevenue = Money.add(totalRevenue, netRevenue);
            totalParts = Money.add(totalParts, partsCost);
            totalCommission = Money.add(totalCommission, commission);
        }

        BigDecimal totalProfit = Money.subtract(Money.subtract(totalRevenue, totalParts), totalCommission);
        String overall = Money.isPositive(totalRevenue)
                ? totalProfit.multiply(new BigDecimal("100"))
                        .divide(totalRevenue, 1, java.math.RoundingMode.HALF_UP).toPlainString()
                : "0.0";

        return new Report("job-profitability", "Job Profitability", period(from, to),
                List.of("Invoice", "Job", "Customer", "Revenue (ex tax)",
                        "Parts cost", "Gross profit", "Margin %"),
                rows, List.of(3, 4, 5, 6),
                List.of("Total", "", "", plain(totalRevenue), plain(totalParts),
                        plain(totalProfit), overall),
                summaryOf("Revenue excluding tax", money(totalRevenue),
                        "Cost of parts", money(totalParts),
                        "Gross profit", money(totalProfit),
                        "Gross margin", overall + "%"));
    }

    private Report expenseReport(LocalDate from, LocalDate to) {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal total = BigDecimal.ZERO;
        for (Expense e : expenses.between(from, to)) {
            rows.add(List.of(e.getExpenseDate().format(DATE),
                    ExpenseService.label(e.getCategory()),
                    e.getDescription() == null ? "" : e.getDescription(),
                    e.getPaidTo() == null ? "" : e.getPaidTo(),
                    e.getPaymentMode() == null ? "" : PdfService.pretty(e.getPaymentMode().name()),
                    plain(e.getAmount())));
            total = Money.add(total, e.getAmount());
        }
        Map<String, String> summary = new LinkedHashMap<>();
        summary.put("Total expenses", money(total));
        for (var cat : expenses.byCategory(from, to)) {
            summary.put(cat.label(), money(cat.total()));
        }
        return new Report("expenses", "Expense Report", period(from, to),
                List.of("Date", "Category", "Description", "Paid to", "Mode", "Amount"),
                rows, List.of(5),
                List.of("Total", "", "", "", "", plain(total)), summary);
    }

    private Report supplierDues() {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal total = BigDecimal.ZERO;
        for (var detail : suppliers.withOutstanding()) {
            rows.add(List.of(detail.supplier().getName(),
                    detail.supplier().getContactPerson() == null ? ""
                            : detail.supplier().getContactPerson(),
                    detail.supplier().getPhone() == null ? "" : detail.supplier().getPhone(),
                    plain(detail.outstanding())));
            total = Money.add(total, detail.outstanding());
        }
        return new Report("supplier-dues", "Supplier Dues",
                "Balances payable as at " + LocalDate.now().format(DATE),
                List.of("Supplier", "Contact", "Phone", "Balance due"),
                rows, List.of(3),
                List.of("Total", "", "", plain(total)),
                summaryOf("Suppliers owed", String.valueOf(rows.size()),
                        "Total payable", money(total)));
    }

    private Report paymentModes(LocalDate from, LocalDate to) {
        List<List<String>> rows = new ArrayList<>();
        BigDecimal total = BigDecimal.ZERO;
        for (Object[] row : payments.breakdownByMode(from, to)) {
            String mode = PdfService.pretty(String.valueOf(row[0]));
            BigDecimal amount = Money.of((BigDecimal) row[1]);
            rows.add(List.of(mode, plain(amount)));
            total = Money.add(total, amount);
        }
        // Add a share column now that the total is known.
        List<List<String>> withShare = new ArrayList<>();
        for (List<String> row : rows) {
            BigDecimal amount = new BigDecimal(row.get(1));
            String share = Money.isPositive(total)
                    ? amount.multiply(new BigDecimal("100"))
                            .divide(total, 1, java.math.RoundingMode.HALF_UP).toPlainString()
                    : "0.0";
            withShare.add(List.of(row.get(0), row.get(1), share));
        }
        return new Report("payment-modes", "Collections by Payment Mode", period(from, to),
                List.of("Mode", "Amount", "Share %"), withShare, List.of(1, 2),
                List.of("Total", plain(total), "100.0"),
                summaryOf("Total collected", money(total)));
    }

    // ------------------------------------------------------------------- exports

    /** RFC 4180 CSV, with a UTF-8 BOM so Excel on Windows opens it correctly. */
    public byte[] toCsv(Report report) {
        StringBuilder sb = new StringBuilder();
        sb.append('\uFEFF');   // BOM, so Excel on Windows reads this as UTF-8
        sb.append(csvRow(List.of(report.title())));
        if (report.subtitle() != null && !report.subtitle().isBlank()) {
            sb.append(csvRow(List.of(report.subtitle())));
        }
        sb.append(csvRow(List.of(settings.businessName())));
        sb.append("\r\n");
        sb.append(csvRow(report.headers()));
        for (List<String> row : report.rows()) {
            sb.append(csvRow(row));
        }
        if (report.totals() != null && !report.totals().isEmpty()) {
            sb.append(csvRow(report.totals()));
        }
        if (report.summary() != null && !report.summary().isEmpty()) {
            sb.append("\r\n");
            sb.append(csvRow(List.of("Summary")));
            report.summary().forEach((k, v) -> sb.append(csvRow(List.of(k, v))));
        }
        return sb.toString().getBytes(java.nio.charset.StandardCharsets.UTF_8);
    }

    public byte[] toPdf(Report report) {
        List<List<String>> rows = new ArrayList<>(report.rows());
        if (report.totals() != null && !report.totals().isEmpty()) {
            rows.add(report.totals());
        }
        List<String> notes = new ArrayList<>();
        if (report.summary() != null) {
            report.summary().forEach((k, v) -> notes.add(k + ": " + v));
        }
        return pdf.report(new PdfService.ReportTable(report.title(), report.subtitle(),
                report.headers(), rows, report.numericColumns(), notes));
    }

    // ------------------------------------------------------------------ helpers

    private static String csvRow(List<String> values) {
        return values.stream().map(ReportService::csvCell)
                .reduce((a, b) -> a + "," + b).orElse("") + "\r\n";
    }

    private static String csvCell(String value) {
        String v = value == null ? "" : value;
        // A leading =, +, - or @ is treated as a formula by spreadsheets; neutralise it.
        if (!v.isEmpty() && "=+-@".indexOf(v.charAt(0)) >= 0) {
            v = "'" + v;
        }
        if (v.contains(",") || v.contains("\"") || v.contains("\n") || v.contains("\r")) {
            return "\"" + v.replace("\"", "\"\"") + "\"";
        }
        return v;
    }

    private String money(BigDecimal v) {
        return settings.currencySymbol() + " " + Money.formatIndian(v);
    }

    /** Unformatted, so CSV columns stay numeric for spreadsheets. */
    private static String plain(BigDecimal v) {
        return Money.of(v).toPlainString();
    }

    private static String qty(BigDecimal v) {
        return v == null ? "0" : v.stripTrailingZeros().toPlainString();
    }

    private static String period(LocalDate from, LocalDate to) {
        return from.format(DATE) + " to " + to.format(DATE);
    }

    private static Map<String, String> summaryOf(String... pairs) {
        Map<String, String> m = new LinkedHashMap<>();
        for (int i = 0; i + 1 < pairs.length; i += 2) {
            m.put(pairs[i], pairs[i + 1]);
        }
        return m;
    }
}
