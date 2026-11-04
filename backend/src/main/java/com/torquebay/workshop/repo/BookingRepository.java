package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Booking;
import com.torquebay.workshop.domain.BookingStatus;
import java.time.LocalDate;
import java.util.Collection;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface BookingRepository extends JpaRepository<Booking, Long> {

    List<Booking> findAllByOrderByIdDesc();
    List<Booking> findByPreferredDateOrderByPreferredSlotAsc(LocalDate date);
    List<Booking> findByStatusOrderByPreferredDateAsc(BookingStatus status);
    List<Booking> findByPreferredDateBetweenOrderByPreferredDateAsc(LocalDate from, LocalDate to);
    List<Booking> findByFollowUpDateLessThanEqualAndStatusNotInOrderByFollowUpDateAsc(
            LocalDate upto, Collection<BookingStatus> excluded);
    long countByPreferredDateAndPreferredSlotAndStatusNotIn(
            LocalDate date, String slot, Collection<BookingStatus> excluded);
    long countByPreferredDate(LocalDate date);
}
