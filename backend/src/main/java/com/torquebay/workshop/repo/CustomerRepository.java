package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Customer;
import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface CustomerRepository extends JpaRepository<Customer, Long> {

    Optional<Customer> findFirstByPhone(String phone);
    List<Customer> findAllByOrderByNameAsc();

    @Query("""
            select c from Customer c
            where lower(c.name) like lower(concat('%', :q, '%'))
               or c.phone like concat('%', :q, '%')
               or lower(coalesce(c.email, '')) like lower(concat('%', :q, '%'))
            order by c.name asc
            """)
    List<Customer> search(@Param("q") String q);

    long countByCreatedAtBetween(LocalDateTime from, LocalDateTime to);
}
