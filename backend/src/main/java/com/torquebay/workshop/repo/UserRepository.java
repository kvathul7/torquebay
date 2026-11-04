package com.torquebay.workshop.repo;

import com.torquebay.workshop.domain.User;
import java.util.List;
import java.util.Optional;
import org.springframework.data.jpa.repository.JpaRepository;
import org.springframework.stereotype.Repository;

@Repository
public interface UserRepository extends JpaRepository<User, Long> {

    Optional<User> findByUsername(String username);
    boolean existsByUsernameIgnoreCase(String username);
    List<User> findAllByOrderByUsernameAsc();
}
