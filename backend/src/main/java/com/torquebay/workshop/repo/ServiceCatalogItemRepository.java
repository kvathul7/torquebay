package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.ServiceCatalogItem;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface ServiceCatalogItemRepository extends JpaRepository<ServiceCatalogItem, Long> {

    List<ServiceCatalogItem> findByActiveTrueOrderByCategoryAscNameAsc();
    List<ServiceCatalogItem> findAllByOrderByCategoryAscNameAsc();
    Optional<ServiceCatalogItem> findByNameIgnoreCase(String name);
}
