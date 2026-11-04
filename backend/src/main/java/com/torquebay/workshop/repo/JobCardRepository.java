package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.JobStatus;
import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.Collection;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface JobCardRepository extends JpaRepository<JobCard, Long> {

    Optional<JobCard> findByJobNumber(String jobNumber);
    List<JobCard> findAllByOrderByIdDesc();
    List<JobCard> findByCustomerIdOrderByIdDesc(Long customerId);
    List<JobCard> findByVehicleIdOrderByIdDesc(Long vehicleId);
    List<JobCard> findByStatusOrderByPromisedDateAsc(JobStatus status);
    List<JobCard> findByStatusInOrderByPromisedDateAsc(Collection<JobStatus> statuses);
    long countByStatus(JobStatus status);
    long countByStatusIn(Collection<JobStatus> statuses);
    long countByCreatedAtBetween(LocalDateTime from, LocalDateTime to);
    long countByDeliveredAtBetween(LocalDateTime from, LocalDateTime to);

    /** Past the promised date and still not delivered or cancelled. */
    @Query("""
            select j from JobCard j
            where j.promisedDate < :today
              and j.status not in (com.torquebay.workshop.domain.JobStatus.DELIVERED,
                                   com.torquebay.workshop.domain.JobStatus.CANCELLED)
            order by j.promisedDate asc
            """)
    List<JobCard> findDelayed(@Param("today") LocalDate today);

    @Query("""
            select j from JobCard j
            where lower(j.jobNumber) like lower(concat('%', :q, '%'))
               or lower(coalesce(j.description, '')) like lower(concat('%', :q, '%'))
            order by j.id desc
            """)
    List<JobCard> search(@Param("q") String q);

    /** Jobs assigned to one employee - the only jobs a STAFF user may see. */
    @Query("""
            select j from JobCard j
            where j.id in (select a.jobCardId from JobCardEmployee a where a.employeeId = :employeeId)
            order by j.id desc
            """)
    List<JobCard> findAssignedTo(@Param("employeeId") Long employeeId);
}
