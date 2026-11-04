package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.ContentCalendarEntry;
import java.time.LocalDate;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface ContentCalendarEntryRepository extends JpaRepository<ContentCalendarEntry, Long> {

    List<ContentCalendarEntry> findByScheduledDateBetweenOrderByScheduledDateAsc(LocalDate from, LocalDate to);
    List<ContentCalendarEntry> findAllByOrderByScheduledDateDesc();
}
