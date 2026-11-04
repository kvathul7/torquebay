package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.SalaryAdvance;
import java.math.BigDecimal;
import java.time.LocalDate;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface SalaryAdvanceRepository extends JpaRepository<SalaryAdvance, Long> {

    List<SalaryAdvance> findByEmployeeIdOrderByIdDesc(Long employeeId);
    List<SalaryAdvance> findByEmployeeIdAndAdvanceDateBetween(Long employeeId, LocalDate from, LocalDate to);

    @Query("""
            select coalesce(sum(a.amount), 0) from SalaryAdvance a
            where a.employeeId = :employeeId and a.settled = false
            """)
    BigDecimal unsettledFor(@Param("employeeId") Long employeeId);
}
