package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Incentive;
import java.time.LocalDate;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface IncentiveRepository extends JpaRepository<Incentive, Long> {

    List<Incentive> findByEmployeeIdOrderByIdDesc(Long employeeId);
    List<Incentive> findByEmployeeIdAndIncentiveDateBetween(Long employeeId, LocalDate from, LocalDate to);
}
