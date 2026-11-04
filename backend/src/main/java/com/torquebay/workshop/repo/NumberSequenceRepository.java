package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.NumberSequence;
import jakarta.persistence.LockModeType;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Lock;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface NumberSequenceRepository extends JpaRepository<NumberSequence, Long> {

    /** Pessimistic lock so two concurrent document saves can never claim the same number. */
    @Lock(LockModeType.PESSIMISTIC_WRITE)
    @Query("select s from NumberSequence s where s.seqKey = :key")
    Optional<NumberSequence> findAndLock(@Param("key") String key);
}
