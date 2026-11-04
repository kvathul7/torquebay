package com.torquebay.workshop.config;

import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.context.annotation.Configuration;
import org.springframework.web.servlet.config.annotation.ResourceHandlerRegistry;
import org.springframework.web.servlet.config.annotation.ViewControllerRegistry;
import org.springframework.web.servlet.config.annotation.WebMvcConfigurer;

import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.Paths;

/**
 * Serves the built React application from the same origin as the API.
 *
 * Doing it this way - rather than loading the UI from file:// inside Electron -
 * means the renderer and the API share an origin, so the session cookie simply
 * works and there is no CORS surface at all.
 *
 * The UI is read from {@code app.ui-dir} when that points at a real folder
 * (handy during development and for shipping the UI as an unpacked resource),
 * otherwise from {@code classpath:/static/} inside the JAR.
 */
@Slf4j
@Configuration
@RequiredArgsConstructor
public class WebConfig implements WebMvcConfigurer {

    private final AppProperties props;

    @Override
    public void addResourceHandlers(ResourceHandlerRegistry registry) {
        String uiDir = props.getUiDir();
        if (uiDir != null && !uiDir.isBlank()) {
            Path dir = Paths.get(uiDir).toAbsolutePath().normalize();
            if (Files.isDirectory(dir)) {
                log.info("Serving the user interface from {}", dir);
                registry.addResourceHandler("/**")
                        .addResourceLocations(dir.toUri().toString())
                        .setCachePeriod(0);
                return;
            }
            log.warn("app.ui-dir={} is not a directory - falling back to the bundled UI", dir);
        }
        registry.addResourceHandler("/**")
                .addResourceLocations("classpath:/static/")
                .setCachePeriod(0);
    }

    /**
     * React Router uses history-mode URLs such as /job-cards/14. A hard reload on
     * one of those must return index.html rather than a 404, so each top-level
     * route is forwarded explicitly. Explicit beats a catch-all here: a mistyped
     * API path still returns a JSON 404 instead of silently serving HTML.
     */
    @Override
    public void addViewControllers(ViewControllerRegistry registry) {
        String[] routes = {
                "login", "setup", "dashboard", "customers", "vehicles", "job-cards",
                "bookings", "quotations", "invoices", "payments", "inventory",
                "suppliers", "purchases", "employees", "attendance", "expenses",
                "services", "reports", "marketing", "settings", "users", "audit", "backup"
        };
        for (String r : routes) {
            registry.addViewController("/" + r).setViewName("forward:/index.html");
            registry.addViewController("/" + r + "/**").setViewName("forward:/index.html");
        }
    }
}
