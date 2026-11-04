package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.JobPhoto;
import com.torquebay.workshop.domain.PhotoType;
import java.util.List;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface JobPhotoRepository extends JpaRepository<JobPhoto, Long> {

    List<JobPhoto> findByJobCardIdOrderByIdAsc(Long jobCardId);
    List<JobPhoto> findByJobCardIdAndPhotoTypeOrderByIdAsc(Long jobCardId, PhotoType photoType);
    List<JobPhoto> findTop60ByPhotoTypeOrderByIdDesc(PhotoType photoType);
}
