package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.MarketingTemplate;
import com.torquebay.workshop.domain.TemplateType;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface MarketingTemplateRepository extends JpaRepository<MarketingTemplate, Long> {

    List<MarketingTemplate> findAllByOrderByTemplateTypeAscNameAsc();
    List<MarketingTemplate> findByTemplateTypeOrderByNameAsc(TemplateType templateType);
}
