package com.torquebay.workshop;

import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceStatus;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobStatus;
import com.torquebay.workshop.domain.LineItemType;
import com.torquebay.workshop.domain.PaymentMode;
import com.torquebay.workshop.domain.Product;
import com.torquebay.workshop.domain.StockMovementType;
import com.torquebay.workshop.repo.ProductRepository;
import com.torquebay.workshop.service.CustomerService;
import com.torquebay.workshop.service.InventoryService;
import com.torquebay.workshop.service.InvoiceService;
import com.torquebay.workshop.service.JobCardService;
import com.torquebay.workshop.service.Money;
import com.torquebay.workshop.service.PaymentService;
import com.torquebay.workshop.service.VehicleService;
import com.torquebay.workshop.web.ApiException;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.test.context.ActiveProfiles;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import java.util.concurrent.atomic.AtomicInteger;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotNull;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;

/**
 * Exercises the money-and-stock path against a real database: job card to
 * invoice to payments, and the reversals. These are the operations where a
 * mistake costs the business real money, so they are tested end to end rather
 * than with mocks.
 */
@SpringBootTest
@ActiveProfiles("test")
@DisplayName("Invoicing, payments and stock (integration)")
class InvoiceWorkflowIntegrationTest {

    /** Unique suffix per test, so the shared in-memory schema has no clashes. */
    private static final AtomicInteger SEQ = new AtomicInteger(1000);

    @Autowired private CustomerService customers;
    @Autowired private VehicleService vehicles;
    @Autowired private InventoryService inventory;
    @Autowired private JobCardService jobCards;
    @Autowired private InvoiceService invoices;
    @Autowired private PaymentService payments;
    @Autowired private ProductRepository productRepo;

    private record Fixture(Long customerId, Long vehicleId, Long productId, Long jobCardId) {}

    private Fixture fixture(BigDecimal openingStock) {
        int n = SEQ.incrementAndGet();
        var customer = customers.create(new CustomerService.CustomerForm(
                "Test Customer " + n, "90000" + n, null, null, null, "",
                "Walk-in", null));
        var vehicle = vehicles.create(new VehicleService.VehicleForm(
                customer.getId(), "KL14ZZ" + n, "Hyundai", "i20", "White", 2022, null, null));
        var product = inventory.create(new InventoryService.ProductForm(
                "SKU-" + n, "Matte Film " + n, "Vinyl Film", "METRE",
                new BigDecimal("450"), new BigDecimal("850"), new BigDecimal("5"),
                null, null, true, openingStock));
        var job = jobCards.create(new JobCardService.JobCardForm(
                customer.getId(), vehicle.getId(), null, "Roof wrap",
                LocalDate.now().plusDays(7), 31000, null,
                List.of(new JobCardService.ServiceLineForm(
                        null, "Roof wrap labour", BigDecimal.ONE, new BigDecimal("4500"))),
                List.of()));
        return new Fixture(customer.getId(), vehicle.getId(), product.getId(), job.getId());
    }

    @Test
    @DisplayName("invoicing deducts stock, records the parts cost and leaves the full balance due")
    void invoiceDeductsStock() {
        Fixture f = fixture(new BigDecimal("30"));

        Invoice inv = invoices.create(new InvoiceService.InvoiceForm(
                f.customerId(), f.vehicleId(), f.jobCardId(), null,
                LocalDate.now(), null, BigDecimal.ZERO, BigDecimal.ZERO,
                null, true,
                List.of(new InvoiceService.ItemForm(null, f.productId(), null, null,
                                new BigDecimal("6"), null),
                        new InvoiceService.ItemForm(LineItemType.LABOUR, null, null,
                                "Fitting labour", new BigDecimal("1"), new BigDecimal("4500")))));

        // 6 x 850 selling = 5100, plus 4500 labour = 9600
        assertEquals(new BigDecimal("9600.00"), inv.getSubtotal());
        assertEquals(new BigDecimal("9600.00"), inv.getTotal());
        assertEquals(new BigDecimal("9600.00"), inv.getBalanceDue());
        assertEquals(InvoiceStatus.UNPAID, inv.getStatus());
        // 6 x 450 purchase price
        assertEquals(new BigDecimal("2700.00"), inv.getCostOfParts());
        assertTrue(inv.isStockDeducted());

        Product after = productRepo.findById(f.productId()).orElseThrow();
        assertEquals(0, Money.qty(new BigDecimal("24")).compareTo(after.getStockQuantity()),
                "30 - 6 should leave 24 on hand, found " + after.getStockQuantity());
    }

    @Test
    @DisplayName("an invoice short of stock fails whole: no number burned, no partial lines")
    void insufficientStockRollsBackEverything() {
        Fixture f = fixture(new BigDecimal("3"));
        Product before = productRepo.findById(f.productId()).orElseThrow();

        ApiException e = assertThrows(ApiException.class, () -> invoices.create(
                new InvoiceService.InvoiceForm(
                        f.customerId(), f.vehicleId(), f.jobCardId(), null,
                        LocalDate.now(), null, BigDecimal.ZERO, BigDecimal.ZERO,
                        null, true,
                        List.of(new InvoiceService.ItemForm(null, f.productId(), null, null,
                                new BigDecimal("10"), null)))));

        assertEquals("INSUFFICIENT_STOCK", e.getCode());
        assertTrue(e.getMessage().contains("Not enough stock"), e.getMessage());

        Product after = productRepo.findById(f.productId()).orElseThrow();
        assertEquals(0, before.getStockQuantity().compareTo(after.getStockQuantity()),
                "stock must be untouched after a failed invoice");
        assertTrue(invoices.list(null, null).stream()
                        .noneMatch(s -> f.jobCardId().equals(s.invoice().getJobCardId())),
                "no invoice row should survive the failure");
    }

    @Test
    @DisplayName("advance, partial and final payments drive the balance and status")
    void paymentLifecycle() {
        Fixture f = fixture(new BigDecimal("30"));

        // Advance taken before any invoice exists.
        var advance = payments.record(new PaymentService.PaymentForm(
                null, f.customerId(), f.jobCardId(), new BigDecimal("2000"),
                PaymentMode.CASH, LocalDate.now(), null, "Advance"));
        assertTrue(advance.payment().isAdvance());
        assertEquals(0, new BigDecimal("2000.00").compareTo(
                payments.unappliedAdvance(f.customerId())));

        Invoice inv = invoices.create(new InvoiceService.InvoiceForm(
                f.customerId(), f.vehicleId(), f.jobCardId(), null,
                LocalDate.now(), null, BigDecimal.ZERO, BigDecimal.ZERO, null, false,
                List.of(new InvoiceService.ItemForm(LineItemType.SERVICE, null, null,
                        "Roof wrap", BigDecimal.ONE, new BigDecimal("10000")))));

        // The advance is applied on creation: 10000 - 2000 = 8000 left.
        assertEquals(new BigDecimal("2000.00"), inv.getAmountPaid());
        assertEquals(new BigDecimal("8000.00"), inv.getBalanceDue());
        assertEquals(InvoiceStatus.PARTIALLY_PAID, inv.getStatus());

        // Overpayment is refused with the real remaining figure in the message.
        ApiException over = assertThrows(ApiException.class, () -> payments.record(
                new PaymentService.PaymentForm(inv.getId(), null, null,
                        new BigDecimal("8000.01"), PaymentMode.UPI, LocalDate.now(), null, null)));
        assertTrue(over.getMessage().contains("8,000.00"), over.getMessage());

        payments.record(new PaymentService.PaymentForm(inv.getId(), null, null,
                new BigDecimal("3000"), PaymentMode.UPI, LocalDate.now(), "UPI-1", null));
        Invoice mid = invoices.byId(inv.getId());
        assertEquals(new BigDecimal("5000.00"), mid.getBalanceDue());
        assertEquals(InvoiceStatus.PARTIALLY_PAID, mid.getStatus());
        assertFalse(invoices.detail(inv.getId()).editable(),
                "lines must lock once money has been taken");

        payments.record(new PaymentService.PaymentForm(inv.getId(), null, null,
                new BigDecimal("5000"), PaymentMode.CARD, LocalDate.now(), null, null));
        Invoice done = invoices.byId(inv.getId());
        assertEquals(new BigDecimal("0.00"), done.getBalanceDue());
        assertEquals(InvoiceStatus.PAID, done.getStatus());

        // A paid invoice takes no more money.
        assertThrows(ApiException.class, () -> payments.record(
                new PaymentService.PaymentForm(inv.getId(), null, null, BigDecimal.ONE,
                        PaymentMode.CASH, LocalDate.now(), null, null)));
    }

    @Test
    @DisplayName("cancelling an invoice returns its stock and releases its payments as credit")
    void cancellationReverses() {
        Fixture f = fixture(new BigDecimal("30"));

        Invoice inv = invoices.create(new InvoiceService.InvoiceForm(
                f.customerId(), f.vehicleId(), f.jobCardId(), null,
                LocalDate.now(), null, BigDecimal.ZERO, BigDecimal.ZERO, null, true,
                List.of(new InvoiceService.ItemForm(null, f.productId(), null, null,
                        new BigDecimal("6"), null))));

        payments.record(new PaymentService.PaymentForm(inv.getId(), null, null,
                new BigDecimal("1000"), PaymentMode.CASH, LocalDate.now(), null, null));

        Product issued = productRepo.findById(f.productId()).orElseThrow();
        assertEquals(0, new BigDecimal("24.000").compareTo(issued.getStockQuantity()));

        Invoice cancelled = invoices.cancel(inv.getId(), "Customer changed their mind");
        assertEquals(InvoiceStatus.CANCELLED, cancelled.getStatus());
        assertEquals(new BigDecimal("0.00"), cancelled.getBalanceDue());

        Product returned = productRepo.findById(f.productId()).orElseThrow();
        assertEquals(0, new BigDecimal("30.000").compareTo(returned.getStockQuantity()),
                "cancelling must credit the stock back, found " + returned.getStockQuantity());

        // The money was really received, so it survives as unapplied credit.
        assertEquals(0, new BigDecimal("1000.00").compareTo(
                payments.unappliedAdvance(f.customerId())));
    }

    @Test
    @DisplayName("a job card already invoiced cannot be invoiced again")
    void oneInvoicePerJobCard() {
        Fixture f = fixture(new BigDecimal("30"));
        var line = List.of(new InvoiceService.ItemForm(LineItemType.SERVICE, null, null,
                "Wrap", BigDecimal.ONE, new BigDecimal("5000")));

        invoices.create(new InvoiceService.InvoiceForm(
                f.customerId(), f.vehicleId(), f.jobCardId(), null, LocalDate.now(), null,
                BigDecimal.ZERO, BigDecimal.ZERO, null, false, line));

        ApiException e = assertThrows(ApiException.class, () -> invoices.create(
                new InvoiceService.InvoiceForm(
                        f.customerId(), f.vehicleId(), f.jobCardId(), null, LocalDate.now(), null,
                        BigDecimal.ZERO, BigDecimal.ZERO, null, false, line)));
        assertTrue(e.getMessage().contains("already been invoiced"), e.getMessage());
    }

    @Test
    @DisplayName("stock issued on the floor is not deducted again at invoicing")
    void noDoubleDeductionForJobCardParts() {
        Fixture f = fixture(new BigDecimal("30"));

        // Parts issued to the job on the workshop floor.
        jobCards.changeStatus(f.jobCardId(), JobStatus.VEHICLE_RECEIVED, null);
        jobCards.changeStatus(f.jobCardId(), JobStatus.IN_PROGRESS, null);
        jobCards.consumePart(f.jobCardId(), new JobCardService.PartConsumptionForm(
                f.productId(), new BigDecimal("6"), "Issued on the floor"));
        assertEquals(0, new BigDecimal("24.000").compareTo(
                productRepo.findById(f.productId()).orElseThrow().getStockQuantity()));

        // deductStock left null: the service must notice the parts already went out.
        Invoice inv = invoices.create(new InvoiceService.InvoiceForm(
                f.customerId(), f.vehicleId(), f.jobCardId(), null, LocalDate.now(), null,
                BigDecimal.ZERO, BigDecimal.ZERO, null, null,
                List.of(new InvoiceService.ItemForm(null, f.productId(), null, null,
                        new BigDecimal("6"), null))));

        assertFalse(inv.isStockDeducted(), "the invoice must not re-issue parts already consumed");
        assertEquals(0, new BigDecimal("24.000").compareTo(
                productRepo.findById(f.productId()).orElseThrow().getStockQuantity()),
                "stock must still be 24, not 18");
        // The cost is still attributed to the invoice for profitability.
        assertEquals(new BigDecimal("2700.00"), inv.getCostOfParts());
    }

    @Test
    @DisplayName("the stock ledger records a running balance for every movement")
    void ledgerTracksBalance() {
        Fixture f = fixture(new BigDecimal("10"));

        inventory.move(f.productId(), StockMovementType.PURCHASE, new BigDecimal("5"),
                new BigDecimal("460"), null, null, "Top up");
        inventory.move(f.productId(), StockMovementType.DAMAGE, new BigDecimal("2"),
                null, null, null, "Creased film");
        inventory.move(f.productId(), StockMovementType.ADJUSTMENT, new BigDecimal("20"),
                null, null, null, "Physical count");

        var ledger = inventory.detail(f.productId()).ledger();
        assertEquals(0, new BigDecimal("20.000").compareTo(ledger.get(0).getBalanceAfter()),
                "an adjustment sets the absolute balance");
        assertEquals(0, new BigDecimal("13.000").compareTo(ledger.get(1).getBalanceAfter()));
        assertEquals(0, new BigDecimal("15.000").compareTo(ledger.get(2).getBalanceAfter()));
        assertEquals(0, new BigDecimal("10.000").compareTo(ledger.get(3).getBalanceAfter()));
        assertNotNull(ledger.get(3).getCreatedAt());
    }

    @Test
    @DisplayName("a job card cannot skip the workshop status sequence")
    void statusSequenceEnforced() {
        Fixture f = fixture(new BigDecimal("10"));
        JobCard job = jobCards.byId(f.jobCardId());
        assertEquals(JobStatus.BOOKED, job.getStatus());

        assertThrows(ApiException.class,
                () -> jobCards.changeStatus(f.jobCardId(), JobStatus.DELIVERED, null));
        assertThrows(ApiException.class,
                () -> jobCards.changeStatus(f.jobCardId(), JobStatus.QUALITY_CHECK, null));

        jobCards.changeStatus(f.jobCardId(), JobStatus.VEHICLE_RECEIVED, null);
        jobCards.changeStatus(f.jobCardId(), JobStatus.IN_PROGRESS, null);
        jobCards.changeStatus(f.jobCardId(), JobStatus.QUALITY_CHECK, null);

        // Ready for delivery is gated on recorded customer approval.
        assertThrows(ApiException.class,
                () -> jobCards.changeStatus(f.jobCardId(), JobStatus.READY_FOR_DELIVERY, null));
        jobCards.recordApproval(f.jobCardId(), true, "Approved on WhatsApp");
        JobCard ready = jobCards.changeStatus(f.jobCardId(), JobStatus.READY_FOR_DELIVERY, null);
        assertEquals(JobStatus.READY_FOR_DELIVERY, ready.getStatus());

        JobCard delivered = jobCards.changeStatus(f.jobCardId(), JobStatus.DELIVERED, null);
        assertEquals(100, delivered.getProgressPercent());
        assertNotNull(delivered.getDeliveredAt());

        // DELIVERED is terminal.
        assertThrows(ApiException.class,
                () -> jobCards.changeStatus(f.jobCardId(), JobStatus.IN_PROGRESS, null));
    }
}
