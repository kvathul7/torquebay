package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.PurchaseItem;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface PurchaseItemRepository extends JpaRepository<PurchaseItem, Long> {

    List<PurchaseItem> findByPurchaseIdOrderByIdAsc(Long purchaseId);
    void deleteByPurchaseId(Long purchaseId);
}
