package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.JobCardEmployee;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface JobCardEmployeeRepository extends JpaRepository<JobCardEmployee, Long> {

    List<JobCardEmployee> findByJobCardIdOrderByIdAsc(Long jobCardId);
    List<JobCardEmployee> findByEmployeeId(Long employeeId);
    void deleteByJobCardId(Long jobCardId);
    boolean existsByJobCardIdAndEmployeeId(Long jobCardId, Long employeeId);
}
