package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Employee;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface EmployeeRepository extends JpaRepository<Employee, Long> {

    List<Employee> findByActiveTrueOrderByNameAsc();
    List<Employee> findAllByOrderByNameAsc();
    Optional<Employee> findByEmployeeCode(String employeeCode);
}
