package com.torquebay.workshop.security;

import com.fasterxml.jackson.databind.ObjectMapper;
import lombok.RequiredArgsConstructor;
import org.springframework.context.annotation.Bean;
import org.springframework.context.annotation.Configuration;
import org.springframework.http.HttpStatus;
import org.springframework.http.MediaType;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.dao.DaoAuthenticationProvider;
import org.springframework.security.authentication.ProviderManager;
import org.springframework.security.access.hierarchicalroles.RoleHierarchy;
import org.springframework.security.access.hierarchicalroles.RoleHierarchyImpl;
import org.springframework.security.config.annotation.method.configuration.EnableMethodSecurity;
import org.springframework.security.config.annotation.web.builders.HttpSecurity;
import org.springframework.security.config.annotation.web.configurers.AbstractHttpConfigurer;
import org.springframework.security.config.http.SessionCreationPolicy;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.security.web.SecurityFilterChain;
import org.springframework.security.web.authentication.logout.HttpStatusReturningLogoutSuccessHandler;

import java.util.Map;

/**
 * Security for a single-machine desktop application.
 *
 * Threat model note: the server binds to 127.0.0.1 only and is started as a
 * child process of Electron, so it is not reachable from the network. CSRF
 * protection is therefore disabled - there is no browser origin other than the
 * application's own window that can reach the port, and the app uses no
 * cookie-authenticated cross-site navigation. Authentication is a normal
 * server-side HTTP session; passwords are only ever stored as BCrypt hashes.
 */
@Configuration
@EnableMethodSecurity
@RequiredArgsConstructor
public class SecurityConfig {

    private final AppUserDetailsService userDetailsService;
    private final ObjectMapper objectMapper;

    @Bean
    public PasswordEncoder passwordEncoder() {
        // Cost 10 keeps login responsive on the low-power laptops this ships to.
        return new BCryptPasswordEncoder(10);
    }

    @Bean
    public AuthenticationManager authenticationManager(PasswordEncoder encoder) {
        DaoAuthenticationProvider provider = new DaoAuthenticationProvider(userDetailsService);
        provider.setPasswordEncoder(encoder);
        return new ProviderManager(provider);
    }

    /** ADMIN inherits MANAGER, MANAGER inherits STAFF. */
    @Bean
    public RoleHierarchy roleHierarchy() {
        return RoleHierarchyImpl.withDefaultRolePrefix()
                .role("ADMIN").implies("MANAGER")
                .role("MANAGER").implies("STAFF")
                .build();
    }

    @Bean
    public SecurityFilterChain filterChain(HttpSecurity http) throws Exception {
        http
            .csrf(AbstractHttpConfigurer::disable)
            .cors(AbstractHttpConfigurer::disable)
            .httpBasic(AbstractHttpConfigurer::disable)
            .formLogin(AbstractHttpConfigurer::disable)
            .sessionManagement(s -> s.sessionCreationPolicy(SessionCreationPolicy.IF_REQUIRED))
            .authorizeHttpRequests(reg -> reg
                    // --- public: liveness probe used by the Electron launcher
                    .requestMatchers("/api/health", "/api/health/**").permitAll()
                    // --- public: first-run wizard (its own guard refuses once a user exists)
                    .requestMatchers("/api/setup/**").permitAll()
                    // --- public: login itself
                    .requestMatchers("/api/auth/login", "/api/auth/session").permitAll()
                    // --- the packaged React UI and its assets
                    .requestMatchers("/", "/index.html", "/assets/**", "/favicon.ico",
                                     "/logo.svg", "/splash.html", "/app-icon.png").permitAll()
                    // --- everything else in the API needs a session
                    .requestMatchers("/api/**").authenticated()
                    // --- any other path is an SPA deep link, served by SpaForwardController
                    .anyRequest().permitAll())
            .exceptionHandling(ex -> ex
                    .authenticationEntryPoint((req, res, authEx) -> {
                        res.setStatus(HttpStatus.UNAUTHORIZED.value());
                        res.setContentType(MediaType.APPLICATION_JSON_VALUE);
                        objectMapper.writeValue(res.getOutputStream(),
                                Map.of("error", "UNAUTHENTICATED", "message", "Please sign in."));
                    })
                    .accessDeniedHandler((req, res, denied) -> {
                        res.setStatus(HttpStatus.FORBIDDEN.value());
                        res.setContentType(MediaType.APPLICATION_JSON_VALUE);
                        objectMapper.writeValue(res.getOutputStream(),
                                Map.of("error", "FORBIDDEN",
                                       "message", "Your role does not permit this action."));
                    }))
            .logout(l -> l
                    .logoutUrl("/api/auth/logout")
                    .invalidateHttpSession(true)
                    .deleteCookies("TORQUEBAY_SESSION")
                    .logoutSuccessHandler(new HttpStatusReturningLogoutSuccessHandler(HttpStatus.NO_CONTENT)));

        return http.build();
    }
}
