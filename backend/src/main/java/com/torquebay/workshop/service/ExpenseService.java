package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Expense;
import com.torquebay.workshop.domain.ExpenseCategory;
import com.torquebay.workshop.domain.PaymentMode;
import com.torquebay.workshop.repo.ExpenseRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.math.BigDecimal;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.time.YearMonth;
import java.util.ArrayList;
import java.util.List;

@Service
@RequiredArgsConstructor
public class ExpenseService {

    private final ExpenseRepository repo;
    private final EmployeeService employees;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record ExpenseForm(ExpenseCategory category, LocalDate expenseDate, BigDecimal amount,
                              String description, String paidTo, PaymentMode paymentMode,
                              String referenceNo, Long employeeId) {}

    public record CategoryTotal(ExpenseCategory category, String label, BigDecimal total) {}

    public record MonthlyExpenseReport(int year, int month, BigDecimal total,
                                       List<CategoryTotal> byCategory, List<Expense> expenses) {}

    @Transactional(readOnly = true)
    public List<Expense> list() {
        return repo.findAllByOrderByExpenseDateDescIdDesc();
    }

    @Transactional(readOnly = true)
    public List<Expense> between(LocalDate from, LocalDate to) {
        return repo.findByExpenseDateBetweenOrderByExpenseDateAsc(from, to);
    }

    @Transactional(readOnly = true)
    public Expense byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Expense", id));
    }

    @Transactional
    public Expense create(ExpenseForm form) {
        validate(form);
        Expense e = new Expense();
        apply(e, form);
        e.setCreatedBy(currentUser.username());
        e.setCreatedAt(LocalDateTime.now());
        Expense saved = repo.save(e);
        audit.record("EXPENSE_RECORDED", "Expense", saved.getId(),
                saved.getCategory() + " " + Money.formatIndian(saved.getAmount())
                        + " on " + saved.getExpenseDate());
        return saved;
    }

    @Transactional
    public Expense update(Long id, ExpenseForm form) {
        validate(form);
        Expense e = byId(id);
        BigDecimal before = e.getAmount();
        apply(e, form);
        Expense saved = repo.save(e);
        audit.record("EXPENSE_UPDATED", "Expense", id,
                "Amount " + Money.formatIndian(before) + " -> " + Money.formatIndian(saved.getAmount()));
        return saved;
    }

    @Transactional
    public void delete(Long id) {
        Expense e = byId(id);
        repo.delete(e);
        audit.record("EXPENSE_DELETED", "Expense", id,
                e.getCategory() + " " + Money.formatIndian(e.getAmount()) + " on " + e.getExpenseDate());
    }

    @Transactional(readOnly = true)
    public BigDecimal totalBetween(LocalDate from, LocalDate to) {
        return Money.of(repo.totalBetween(from, to));
    }

    @Transactional(readOnly = true)
    public List<CategoryTotal> byCategory(LocalDate from, LocalDate to) {
        List<CategoryTotal> out = new ArrayList<>();
        for (Object[] row : repo.byCategoryBetween(from, to)) {
            ExpenseCategory cat = (ExpenseCategory) row[0];
            out.add(new CategoryTotal(cat, label(cat), Money.of((BigDecimal) row[1])));
        }
        return out;
    }

    @Transactional(readOnly = true)
    public MonthlyExpenseReport monthlyReport(int year, int month) {
        YearMonth ym = YearMonth.of(year, month);
        LocalDate from = ym.atDay(1);
        LocalDate to = ym.atEndOfMonth();
        return new MonthlyExpenseReport(year, month, totalBetween(from, to),
                byCategory(from, to), between(from, to));
    }

    @Transactional(readOnly = true)
    public List<CategoryTotal> categories() {
        return java.util.Arrays.stream(ExpenseCategory.values())
                .map(c -> new CategoryTotal(c, label(c), BigDecimal.ZERO))
                .toList();
    }

    static String label(ExpenseCategory c) {
        return switch (c) {
            case RENT        -> "Rent";
            case ELECTRICITY -> "Electricity";
            case PURCHASES   -> "Purchases";
            case SALARIES    -> "Salaries";
            case MAINTENANCE -> "Maintenance";
            case MARKETING   -> "Marketing";
            case TRANSPORT   -> "Transport";
            case CONSUMABLES -> "Consumables";
            case OTHER       -> "Other";
        };
    }

    private void validate(ExpenseForm f) {
        if (f.category() == null) {
            throw ApiException.badRequest("Please choose an expense category.");
        }
        if (!Money.isPositive(f.amount())) {
            throw ApiException.badRequest("Please enter an amount greater than zero.");
        }
        LocalDate date = f.expenseDate() == null ? LocalDate.now() : f.expenseDate();
        if (date.isAfter(LocalDate.now())) {
            throw ApiException.badRequest("An expense cannot be dated in the future.");
        }
        if (f.employeeId() != null) {
            employees.byId(f.employeeId());
        }
    }

    private void apply(Expense e, ExpenseForm f) {
        e.setCategory(f.category());
        e.setExpenseDate(f.expenseDate() == null ? LocalDate.now() : f.expenseDate());
        e.setAmount(Money.of(f.amount()));
        e.setDescription(blankToNull(f.description()));
        e.setPaidTo(blankToNull(f.paidTo()));
        e.setPaymentMode(f.paymentMode() == null ? PaymentMode.CASH : f.paymentMode());
        e.setReferenceNo(blankToNull(f.referenceNo()));
        e.setEmployeeId(f.employeeId());
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
