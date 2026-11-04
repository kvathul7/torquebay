package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.JobCardServiceLine;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.stereotype.Repository;

@Repository
public interface JobCardServiceLineRepository extends JpaRepository<JobCardServiceLine, Long> {

    List<JobCardServiceLine> findByJobCardIdOrderByIdAsc(Long jobCardId);
    void deleteByJobCardId(Long jobCardId);

    @Query("""
            select l.description, count(l), coalesce(sum(l.lineTotal), 0)
            from JobCardServiceLine l
            group by l.description
            order by count(l) desc
            """)
    List<Object[]> popularityByDescription();
}
