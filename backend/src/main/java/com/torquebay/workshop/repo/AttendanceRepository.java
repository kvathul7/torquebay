package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Attendance;
import com.torquebay.workshop.domain.AttendanceStatus;
import java.time.LocalDate;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface AttendanceRepository extends JpaRepository<Attendance, Long> {

    Optional<Attendance> findByEmployeeIdAndAttendanceDate(Long employeeId, LocalDate date);
    List<Attendance> findByAttendanceDateOrderByEmployeeIdAsc(LocalDate date);
    List<Attendance> findByEmployeeIdAndAttendanceDateBetweenOrderByAttendanceDateAsc(
            Long employeeId, LocalDate from, LocalDate to);
    long countByEmployeeIdAndAttendanceDateBetweenAndStatus(
            Long employeeId, LocalDate from, LocalDate to, AttendanceStatus status);
}
