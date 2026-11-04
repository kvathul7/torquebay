package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.InvoiceItem;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface InvoiceItemRepository extends JpaRepository<InvoiceItem, Long> {

    List<InvoiceItem> findByInvoiceIdOrderBySortOrderAscIdAsc(Long invoiceId);
    void deleteByInvoiceId(Long invoiceId);
}
