package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Invoice;
import com.torquebay.workshop.domain.InvoiceStatus;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface InvoiceRepository extends JpaRepository<Invoice, Long> {

    Optional<Invoice> findByInvoiceNumber(String invoiceNumber);
    List<Invoice> findAllByOrderByIdDesc();
    List<Invoice> findByCustomerIdOrderByIdDesc(Long customerId);
    List<Invoice> findByJobCardId(Long jobCardId);
    List<Invoice> findByInvoiceDateBetweenOrderByInvoiceDateAsc(LocalDate from, LocalDate to);
    List<Invoice> findByStatusInOrderByInvoiceDateAsc(Collection<InvoiceStatus> statuses);

    @Query("""
            select coalesce(sum(i.total), 0) from Invoice i
            where i.invoiceDate between :from and :to
              and i.status <> com.torquebay.workshop.domain.InvoiceStatus.CANCELLED
            """)
    BigDecimal revenueBetween(@Param("from") LocalDate from, @Param("to") LocalDate to);

    @Query("""
            select coalesce(sum(i.costOfParts), 0) from Invoice i
            where i.invoiceDate between :from and :to
              and i.status <> com.torquebay.workshop.domain.InvoiceStatus.CANCELLED
            """)
    BigDecimal partsCostBetween(@Param("from") LocalDate from, @Param("to") LocalDate to);

    @Query("""
            select coalesce(sum(i.balanceDue), 0) from Invoice i
            where i.status in (com.torquebay.workshop.domain.InvoiceStatus.UNPAID,
                               com.torquebay.workshop.domain.InvoiceStatus.PARTIALLY_PAID)
            """)
    BigDecimal totalOutstanding();

    @Query("""
            select i from Invoice i
            where lower(i.invoiceNumber) like lower(concat('%', :q, '%'))
            order by i.id desc
            """)
    List<Invoice> search(@Param("q") String q);
}
