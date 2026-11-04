package com.torquebay.workshop.security;

import com.torquebay.workshop.domain.Role;
import lombok.Getter;
import org.springframework.security.core.GrantedAuthority;
import org.springframework.security.core.userdetails.UserDetails;

import java.io.Serializable;
import java.util.Collection;
import java.util.List;

/** The authenticated user, as stored in the HTTP session. */
@Getter
public class AppUserPrincipal implements UserDetails, Serializable {

    private final Long userId;
    private final String username;
    private final transient String password;
    private final String fullName;
    private final Role role;
    private final boolean active;
    private final boolean mustChangePassword;
    private final List<GrantedAuthority> authorities;

    public AppUserPrincipal(Long userId, String username, String password, String fullName,
                            Role role, boolean active, boolean mustChangePassword,
                            List<GrantedAuthority> authorities) {
        this.userId = userId;
        this.username = username;
        this.password = password;
        this.fullName = fullName;
        this.role = role;
        this.active = active;
        this.mustChangePassword = mustChangePassword;
        this.authorities = authorities;
    }

    @Override public Collection<? extends GrantedAuthority> getAuthorities() { return authorities; }
    @Override public String getPassword() { return password; }
    @Override public String getUsername() { return username; }
    @Override public boolean isAccountNonExpired() { return true; }
    @Override public boolean isAccountNonLocked() { return true; }
    @Override public boolean isCredentialsNonExpired() { return true; }
    @Override public boolean isEnabled() { return active; }
}
