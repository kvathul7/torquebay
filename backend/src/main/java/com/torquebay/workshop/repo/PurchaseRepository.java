package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Purchase;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface PurchaseRepository extends JpaRepository<Purchase, Long> {

    Optional<Purchase> findByPurchaseNumber(String purchaseNumber);
    List<Purchase> findAllByOrderByIdDesc();
    List<Purchase> findBySupplierIdOrderByIdDesc(Long supplierId);
    List<Purchase> findByPurchaseDateBetweenOrderByPurchaseDateAsc(LocalDate from, LocalDate to);

    @Query("select coalesce(sum(p.balanceDue), 0) from Purchase p where p.supplierId = :supplierId")
    BigDecimal outstandingForSupplier(@Param("supplierId") Long supplierId);

    @Query("select coalesce(sum(p.balanceDue), 0) from Purchase p")
    BigDecimal totalSupplierOutstanding();
}
