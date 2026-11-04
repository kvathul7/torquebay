package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.AuditLog;
import com.torquebay.workshop.repo.AuditLogRepository;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Propagation;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;

/**
 * Append-only audit trail. Writes run in their own transaction so a rolled-back
 * business operation still leaves a record that it was attempted.
 */
@Slf4j
@Service
@RequiredArgsConstructor
public class AuditService {

    private final AuditLogRepository repo;
    private final CurrentUser currentUser;

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void record(String action, String entityType, Object entityId, String details) {
        try {
            AuditLog row = new AuditLog();
            row.setUsername(currentUser.username());
            row.setAction(action);
            row.setEntityType(entityType);
            row.setEntityId(entityId == null ? null : String.valueOf(entityId));
            row.setDetails(truncate(details, 2000));
            row.setCreatedAt(LocalDateTime.now());
            repo.save(row);
        } catch (RuntimeException e) {
            // Never let auditing break the user's actual work.
            log.warn("Could not write audit row for {} {}: {}", action, entityType, e.getMessage());
        }
    }

    @Transactional(propagation = Propagation.REQUIRES_NEW)
    public void recordAs(String username, String action, String entityType, Object entityId, String details) {
        try {
            AuditLog row = new AuditLog();
            row.setUsername(username);
            row.setAction(action);
            row.setEntityType(entityType);
            row.setEntityId(entityId == null ? null : String.valueOf(entityId));
            row.setDetails(truncate(details, 2000));
            row.setCreatedAt(LocalDateTime.now());
            repo.save(row);
        } catch (RuntimeException e) {
            log.warn("Could not write audit row for {}: {}", action, e.getMessage());
        }
    }

    @Transactional(readOnly = true)
    public List<AuditLog> recent() {
        return repo.findTop300ByOrderByIdDesc();
    }

    @Transactional(readOnly = true)
    public List<AuditLog> between(LocalDateTime from, LocalDateTime to) {
        return repo.findByCreatedAtBetweenOrderByIdDesc(from, to);
    }

    private static String truncate(String s, int max) {
        if (s == null) return null;
        return s.length() <= max ? s : s.substring(0, max - 3) + "...";
    }
}
