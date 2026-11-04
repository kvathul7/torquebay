package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Vehicle;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface VehicleRepository extends JpaRepository<Vehicle, Long> {

    List<Vehicle> findByCustomerIdOrderByIdDesc(Long customerId);
    Optional<Vehicle> findByRegistrationNoIgnoreCase(String registrationNo);
    boolean existsByRegistrationNoIgnoreCase(String registrationNo);

    @Query("""
            select v from Vehicle v
            where lower(v.registrationNo) like lower(concat('%', :q, '%'))
               or lower(coalesce(v.brand, '')) like lower(concat('%', :q, '%'))
               or lower(coalesce(v.model, '')) like lower(concat('%', :q, '%'))
            order by v.id desc
            """)
    List<Vehicle> search(@Param("q") String q);
}
