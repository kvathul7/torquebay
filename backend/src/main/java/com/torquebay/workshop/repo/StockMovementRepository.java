package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.StockMovement;
import java.math.BigDecimal;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface StockMovementRepository extends JpaRepository<StockMovement, Long> {

    List<StockMovement> findByProductIdOrderByIdDesc(Long productId);
    List<StockMovement> findByJobCardIdOrderByIdAsc(Long jobCardId);
    List<StockMovement> findTop100ByOrderByIdDesc();
    List<StockMovement> findByCreatedAtBetweenOrderByIdAsc(LocalDateTime from, LocalDateTime to);

    /** Cost of parts consumed on a job - the parts half of job profitability. */
    @Query("""
            select coalesce(sum(m.quantity * m.unitCost), 0) from StockMovement m
            where m.jobCardId = :jobCardId
              and m.movementType = com.torquebay.workshop.domain.StockMovementType.CONSUMPTION
            """)
    BigDecimal consumedCostForJob(@Param("jobCardId") Long jobCardId);
}
