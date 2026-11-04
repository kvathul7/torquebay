package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Expense;
import com.torquebay.workshop.service.ExpenseService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/expenses")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class ExpenseController {

    private final ExpenseService expenses;

    @GetMapping
    public List<Expense> list(
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam(required = false) @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return (from != null && to != null) ? expenses.between(from, to) : expenses.list();
    }

    @GetMapping("/{id}")
    public Expense one(@PathVariable Long id) {
        return expenses.byId(id);
    }

    @PostMapping
    public Expense create(@RequestBody ExpenseService.ExpenseForm form) {
        return expenses.create(form);
    }

    @PutMapping("/{id}")
    public Expense update(@PathVariable Long id, @RequestBody ExpenseService.ExpenseForm form) {
        return expenses.update(id, form);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable Long id) {
        expenses.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/monthly")
    public ExpenseService.MonthlyExpenseReport monthly(@RequestParam int year,
                                                       @RequestParam int month) {
        return expenses.monthlyReport(year, month);
    }

    @GetMapping("/categories")
    public List<ExpenseService.CategoryTotal> categories() {
        return expenses.categories();
    }
}
