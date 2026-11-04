package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.AuditLog;
import java.time.LocalDateTime;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface AuditLogRepository extends JpaRepository<AuditLog, Long> {

    List<AuditLog> findTop300ByOrderByIdDesc();
    List<AuditLog> findByCreatedAtBetweenOrderByIdDesc(LocalDateTime from, LocalDateTime to);
}
