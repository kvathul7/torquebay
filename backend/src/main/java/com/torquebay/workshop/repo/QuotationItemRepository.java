package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.QuotationItem;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface QuotationItemRepository extends JpaRepository<QuotationItem, Long> {

    List<QuotationItem> findByQuotationIdOrderBySortOrderAscIdAsc(Long quotationId);
    void deleteByQuotationId(Long quotationId);
}
