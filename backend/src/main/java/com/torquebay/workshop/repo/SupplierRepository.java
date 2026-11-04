package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Supplier;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface SupplierRepository extends JpaRepository<Supplier, Long> {

    List<Supplier> findByActiveTrueOrderByNameAsc();
    List<Supplier> findAllByOrderByNameAsc();
}
