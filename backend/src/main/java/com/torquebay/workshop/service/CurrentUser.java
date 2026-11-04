package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Role;
import com.torquebay.workshop.security.AppUserPrincipal;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.stereotype.Component;

import java.util.Optional;

/** Convenience access to the signed-in user for auditing and row-level filtering. */
@Component
public class CurrentUser {

    public Optional<AppUserPrincipal> principal() {
        Authentication auth = SecurityContextHolder.getContext().getAuthentication();
        if (auth == null || !auth.isAuthenticated() || !(auth.getPrincipal() instanceof AppUserPrincipal p)) {
            return Optional.empty();
        }
        return Optional.of(p);
    }

    public String username() {
        return principal().map(AppUserPrincipal::getUsername).orElse("system");
    }

    public Optional<Long> userId() {
        return principal().map(AppUserPrincipal::getUserId);
    }

    public Role role() {
        return principal().map(AppUserPrincipal::getRole).orElse(Role.STAFF);
    }

    /**
     * True only for a real signed-in STAFF user.
     *
     * Deliberately false when there is no principal at all: that happens for
     * scheduled jobs and tests calling the service layer directly, and those
     * must not be silently scoped to "jobs assigned to nobody". Every HTTP path
     * into these services already requires authentication, so an unauthenticated
     * caller here is internal by construction.
     */
    public boolean isStaffOnly() {
        return principal().map(p -> p.getRole() == Role.STAFF).orElse(false);
    }

    public boolean isAdmin() {
        return role() == Role.ADMIN;
    }
}
