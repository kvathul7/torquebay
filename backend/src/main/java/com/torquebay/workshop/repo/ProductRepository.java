package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.Product;
import java.math.BigDecimal;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.data.jpa.repository.Query;
import org.springframework.data.repository.query.Param;
import org.springframework.stereotype.Repository;

@Repository
public interface ProductRepository extends JpaRepository<Product, Long> {

    Optional<Product> findBySkuIgnoreCase(String sku);
    boolean existsBySkuIgnoreCase(String sku);
    List<Product> findAllByOrderByNameAsc();
    List<Product> findBySupplierId(Long supplierId);

    @Query("""
            select p from Product p
            where p.active = true
              and lower(concat(p.name, ' ', p.sku, ' ', coalesce(p.category, ''))) like lower(concat('%', :q, '%'))
            order by p.name asc
            """)
    List<Product> search(@Param("q") String q);

    /** Items at or below their reorder level - drives the dashboard low stock alert. */
    @Query("select p from Product p where p.active = true and p.stockQuantity <= p.reorderLevel order by p.name asc")
    List<Product> findLowStock();

    @Query("select coalesce(sum(p.stockQuantity * p.purchasePrice), 0) from Product p where p.active = true")
    BigDecimal inventoryValuationAtCost();

    @Query("select coalesce(sum(p.stockQuantity * p.sellingPrice), 0) from Product p where p.active = true")
    BigDecimal inventoryValuationAtSelling();
}
