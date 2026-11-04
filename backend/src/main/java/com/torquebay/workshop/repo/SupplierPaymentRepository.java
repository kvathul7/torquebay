package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.SupplierPayment;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface SupplierPaymentRepository extends JpaRepository<SupplierPayment, Long> {

    List<SupplierPayment> findBySupplierIdOrderByIdDesc(Long supplierId);
    List<SupplierPayment> findByPurchaseIdOrderByIdAsc(Long purchaseId);
}
