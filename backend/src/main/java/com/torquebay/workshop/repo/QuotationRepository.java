package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Quotation;
import com.torquebay.workshop.domain.QuotationStatus;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface QuotationRepository extends JpaRepository<Quotation, Long> {

    Optional<Quotation> findByQuotationNumber(String quotationNumber);
    List<Quotation> findAllByOrderByIdDesc();
    List<Quotation> findByCustomerIdOrderByIdDesc(Long customerId);
    List<Quotation> findByStatusOrderByIdDesc(QuotationStatus status);
    List<Quotation> findByStatusAndValidUntilLessThan(QuotationStatus status, LocalDate date);
}
