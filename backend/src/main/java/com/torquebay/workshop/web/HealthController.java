package com.torquebay.workshop.web;

import com.torquebay.workshop.config.StoragePaths;
import com.torquebay.workshop.repo.UserRepository;
import lombok.RequiredArgsConstructor;
import org.springframework.beans.factory.annotation.Value;
import org.springframework.jdbc.core.JdbcTemplate;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * Liveness probe polled by the Electron launcher while the splash screen is up.
 * It is deliberately unauthenticated and deliberately cheap, but it does touch
 * the database so Electron never opens the window onto a half-started backend.
 */
@RestController
@RequestMapping("/api/health")
@RequiredArgsConstructor
public class HealthController {

    private final JdbcTemplate jdbc;
    private final UserRepository users;
    private final StoragePaths paths;

    @Value("${spring.application.name:torquebay}")
    private String appName;

    @GetMapping
    public Map<String, Object> health() {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("status", "UP");
        out.put("application", appName);
        out.put("version", "1.0.0");
        Integer one = jdbc.queryForObject("SELECT 1", Integer.class);
        out.put("database", (one != null && one == 1) ? "UP" : "DOWN");
        out.put("setupRequired", users.count() == 0);
        out.put("dataDirectory", paths.root().toString());
        return out;
    }
}
