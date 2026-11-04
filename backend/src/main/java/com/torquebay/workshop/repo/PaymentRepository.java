package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Payment;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface PaymentRepository extends JpaRepository<Payment, Long> {

    Optional<Payment> findByReceiptNumber(String receiptNumber);
    List<Payment> findByInvoiceIdOrderByIdAsc(Long invoiceId);
    List<Payment> findByCustomerIdOrderByIdDesc(Long customerId);
    List<Payment> findByJobCardIdOrderByIdAsc(Long jobCardId);
    List<Payment> findByPaymentDateBetweenOrderByPaymentDateAsc(LocalDate from, LocalDate to);
    List<Payment> findTop50ByOrderByIdDesc();

    @Query("select coalesce(sum(p.amount), 0) from Payment p where p.paymentDate between :from and :to")
    BigDecimal collectedBetween(@Param("from") LocalDate from, @Param("to") LocalDate to);

    @Query("select coalesce(sum(p.amount), 0) from Payment p where p.invoiceId = :invoiceId")
    BigDecimal totalForInvoice(@Param("invoiceId") Long invoiceId);

    @Query("""
            select coalesce(sum(p.amount), 0) from Payment p
            where p.customerId = :customerId and p.advance = true and p.invoiceId is null
            """)
    BigDecimal unappliedAdvanceForCustomer(@Param("customerId") Long customerId);

    @Query("select p.paymentMode, coalesce(sum(p.amount), 0) from Payment p where p.paymentDate between :from and :to group by p.paymentMode")
    List<Object[]> breakdownByMode(@Param("from") LocalDate from, @Param("to") LocalDate to);
}
