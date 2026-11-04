package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.LeaveRequest;
import com.torquebay.workshop.domain.LeaveStatus;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface LeaveRequestRepository extends JpaRepository<LeaveRequest, Long> {

    List<LeaveRequest> findAllByOrderByIdDesc();
    List<LeaveRequest> findByEmployeeIdOrderByIdDesc(Long employeeId);
    List<LeaveRequest> findByStatusOrderByIdDesc(LeaveStatus status);
}
