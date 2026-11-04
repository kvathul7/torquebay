package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.AuditLog;
import com.torquebay.workshop.domain.Booking;
import com.torquebay.workshop.domain.JobStatus;
import com.torquebay.workshop.domain.Product;
import com.torquebay.workshop.repo.AuditLogRepository;
import com.torquebay.workshop.repo.CustomerRepository;
import com.torquebay.workshop.repo.InvoiceRepository;
import com.torquebay.workshop.repo.JobCardRepository;
import com.torquebay.workshop.repo.PaymentRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.LocalTime;
import java.time.YearMonth;
import java.util.ArrayList;
import java.util.List;

/** Everything the home screen shows, assembled in one call. */
@Service
@RequiredArgsConstructor
public class DashboardService {

    private final JobCardRepository jobCards;
    private final InvoiceRepository invoices;
    private final PaymentRepository payments;
    private final CustomerRepository customers;
    private final AuditLogRepository auditLogs;
    private final ExpenseService expenses;
    private final InventoryService inventory;
    private final BookingService bookings;
    private final JobCardService jobCardService;
    private final SupplierService suppliers;

    public record Snapshot(
            LocalDate today,
            Counters counters,
            Money2 money,
            List<Product> lowStock,
            List<Booking> todaysBookings,
            List<Booking> followUpsDue,
            List<JobCardService.JobCardSummary> activeJobs,
            List<JobCardService.JobCardSummary> delayedJobs,
            List<AuditLog> recentActivity,
            List<RevenuePoint> revenueTrend,
            List<StatusCount> jobsByStatus
    ) {}

    public record Counters(
            long bookingsToday, long activeJobs, long completedToday, long completedThisMonth,
            long delayedJobs, long readyForDelivery, long waitingForParts,
            long newCustomersThisMonth, long lowStockItems, long pendingFollowUps
    ) {}

    /** Named Money2 so it does not shadow the {@link Money} helper. */
    public record Money2(
            BigDecimal revenueToday, BigDecimal revenueThisMonth, BigDecimal revenueThisYear,
            BigDecimal collectedToday, BigDecimal collectedThisMonth,
            BigDecimal pendingPayments, BigDecimal expensesThisMonth,
            BigDecimal partsCostThisMonth, BigDecimal estimatedProfitThisMonth,
            BigDecimal supplierOutstanding, BigDecimal inventoryValue
    ) {}

    public record RevenuePoint(String label, LocalDate date,
                               BigDecimal revenue, BigDecimal collected, BigDecimal expenses) {}

    public record StatusCount(String status, String label, long count) {}

    @Transactional(readOnly = true)
    public Snapshot snapshot() {
        LocalDate today = LocalDate.now();
        YearMonth thisMonth = YearMonth.from(today);
        LocalDate monthStart = thisMonth.atDay(1);
        LocalDate monthEnd = thisMonth.atEndOfMonth();
        LocalDateTime dayStart = today.atStartOfDay();
        LocalDateTime dayEnd = today.atTime(LocalTime.MAX);
        LocalDateTime monthStartTs = monthStart.atStartOfDay();
        LocalDateTime monthEndTs = monthEnd.atTime(LocalTime.MAX);

        LocalDate yearStart = LocalDate.of(today.getMonthValue() >= 4 ? today.getYear()
                                                                      : today.getYear() - 1, 4, 1);

        List<JobStatus> active = List.of(JobStatus.VEHICLE_RECEIVED, JobStatus.IN_PROGRESS,
                JobStatus.WAITING_FOR_PARTS, JobStatus.QUALITY_CHECK);

        List<Booking> todaysBookings = bookings.onDate(today);
        List<Booking> followUps = bookings.followUpsDue();
        List<Product> low = inventory.lowStock();

        Counters counters = new Counters(
                todaysBookings.size(),
                jobCards.countByStatusIn(active),
                jobCards.countByDeliveredAtBetween(dayStart, dayEnd),
                jobCards.countByDeliveredAtBetween(monthStartTs, monthEndTs),
                jobCards.findDelayed(today).size(),
                jobCards.countByStatus(JobStatus.READY_FOR_DELIVERY),
                jobCards.countByStatus(JobStatus.WAITING_FOR_PARTS),
                customers.countByCreatedAtBetween(monthStartTs, monthEndTs),
                low.size(),
                followUps.size());

        BigDecimal revenueMonth = Money.of(invoices.revenueBetween(monthStart, monthEnd));
        BigDecimal partsCostMonth = Money.of(invoices.partsCostBetween(monthStart, monthEnd));
        BigDecimal expensesMonth = expenses.totalBetween(monthStart, monthEnd);

        // Rough but honest: billed revenue, less what the parts cost, less overheads.
        BigDecimal profitMonth = Money.subtract(Money.subtract(revenueMonth, partsCostMonth),
                                                expensesMonth);

        Money2 money = new Money2(
                Money.of(invoices.revenueBetween(today, today)),
                revenueMonth,
                Money.of(invoices.revenueBetween(yearStart, today)),
                Money.of(payments.collectedBetween(today, today)),
                Money.of(payments.collectedBetween(monthStart, monthEnd)),
                Money.of(invoices.totalOutstanding()),
                expensesMonth,
                partsCostMonth,
                profitMonth,
                suppliers.totalOutstanding(),
                inventory.valuationAtCost());

        return new Snapshot(today, counters, money, low, todaysBookings, followUps,
                jobCardService.board(), jobCardService.delayed(),
                auditLogs.findTop300ByOrderByIdDesc().stream().limit(25).toList(),
                revenueTrend(14), jobsByStatus());
    }

    /** Daily revenue / collection / expense series for the dashboard chart. */
    @Transactional(readOnly = true)
    public List<RevenuePoint> revenueTrend(int days) {
        List<RevenuePoint> out = new ArrayList<>();
        LocalDate today = LocalDate.now();
        for (int i = days - 1; i >= 0; i--) {
            LocalDate d = today.minusDays(i);
            out.add(new RevenuePoint(
                    String.format("%02d-%02d", d.getDayOfMonth(), d.getMonthValue()),
                    d,
                    Money.of(invoices.revenueBetween(d, d)),
                    Money.of(payments.collectedBetween(d, d)),
                    expenses.totalBetween(d, d)));
        }
        return out;
    }

    @Transactional(readOnly = true)
    public List<StatusCount> jobsByStatus() {
        List<StatusCount> out = new ArrayList<>();
        for (JobStatus s : JobStatus.values()) {
            out.add(new StatusCount(s.name(), JobCardService.pretty(s), jobCards.countByStatus(s)));
        }
        return out;
    }
}
