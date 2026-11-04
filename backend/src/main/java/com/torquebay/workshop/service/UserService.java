package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Role;
import com.torquebay.workshop.domain.User;
import com.torquebay.workshop.repo.UserRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.security.crypto.password.PasswordEncoder;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDateTime;
import java.util.List;
import java.util.regex.Pattern;

@Service
@RequiredArgsConstructor
public class UserService {

    /** Minimum strength the first-run wizard and the user editor both enforce. */
    private static final int MIN_PASSWORD_LENGTH = 8;
    private static final Pattern HAS_LETTER = Pattern.compile("[A-Za-z]");
    private static final Pattern HAS_DIGIT = Pattern.compile("\\d");

    private final UserRepository repo;
    private final PasswordEncoder encoder;
    private final AuditService audit;
    private final CurrentUser currentUser;

    @Transactional(readOnly = true)
    public boolean anyUserExists() {
        return repo.count() > 0;
    }

    @Transactional(readOnly = true)
    public List<User> list() {
        return repo.findAllByOrderByUsernameAsc();
    }

    @Transactional(readOnly = true)
    public User byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("User", id));
    }

    /**
     * Creates the very first administrator. Refuses once any user exists so the
     * endpoint cannot be used to mint an admin on an in-service installation.
     */
    @Transactional
    public User createFirstAdmin(String username, String fullName, String rawPassword) {
        if (anyUserExists()) {
            throw ApiException.conflict("Setup has already been completed on this installation.");
        }
        User admin = buildUser(username, fullName, rawPassword, Role.ADMIN, false);
        User saved = repo.save(admin);
        audit.recordAs(saved.getUsername(), "FIRST_ADMIN_CREATED", "User", saved.getId(),
                "First-run setup wizard created the administrator account.");
        return saved;
    }

    @Transactional
    public User create(String username, String fullName, String rawPassword, Role role,
                       boolean mustChangePassword) {
        User saved = repo.save(buildUser(username, fullName, rawPassword, role, mustChangePassword));
        audit.record("USER_CREATED", "User", saved.getId(),
                "Created " + saved.getUsername() + " with role " + role);
        return saved;
    }

    @Transactional
    public User update(Long id, String fullName, Role role, Boolean active) {
        User u = byId(id);
        if (fullName != null && !fullName.isBlank()) {
            u.setFullName(fullName.trim());
        }
        if (role != null && role != u.getRole()) {
            guardLastAdmin(u, role, u.isActive());
            u.setRole(role);
        }
        if (active != null && active != u.isActive()) {
            guardLastAdmin(u, u.getRole(), active);
            u.setActive(active);
        }
        User saved = repo.save(u);
        audit.record("USER_UPDATED", "User", id,
                "role=" + saved.getRole() + " active=" + saved.isActive());
        return saved;
    }

    @Transactional
    public void resetPassword(Long id, String rawPassword, boolean mustChange) {
        validatePassword(rawPassword);
        User u = byId(id);
        u.setPasswordHash(encoder.encode(rawPassword));
        u.setMustChangePassword(mustChange);
        repo.save(u);
        audit.record("PASSWORD_RESET", "User", id, "Password reset for " + u.getUsername());
    }

    /** Self-service change: the old password must be presented. */
    @Transactional
    public void changeOwnPassword(String currentPassword, String newPassword) {
        Long id = currentUser.userId()
                .orElseThrow(() -> ApiException.badRequest("No signed-in user."));
        User u = byId(id);
        if (!encoder.matches(currentPassword, u.getPasswordHash())) {
            throw new ApiException(org.springframework.http.HttpStatus.BAD_REQUEST,
                    "WRONG_PASSWORD", "Your current password is not correct.");
        }
        validatePassword(newPassword);
        if (encoder.matches(newPassword, u.getPasswordHash())) {
            throw ApiException.badRequest("The new password must be different from the current one.");
        }
        u.setPasswordHash(encoder.encode(newPassword));
        u.setMustChangePassword(false);
        repo.save(u);
        audit.record("PASSWORD_CHANGED", "User", id, "User changed their own password.");
    }

    @Transactional
    public void delete(Long id) {
        User u = byId(id);
        guardLastAdmin(u, null, false);
        repo.delete(u);
        audit.record("USER_DELETED", "User", id, "Deleted " + u.getUsername());
    }

    @Transactional
    public void markLogin(String username) {
        repo.findByUsername(username).ifPresent(u -> {
            u.setLastLoginAt(LocalDateTime.now());
            repo.save(u);
        });
    }

    // ------------------------------------------------------------------ internals

    private User buildUser(String username, String fullName, String rawPassword, Role role,
                           boolean mustChangePassword) {
        String uname = username == null ? "" : username.trim().toLowerCase();
        if (uname.length() < 3) {
            throw ApiException.badRequest("The username must be at least 3 characters.");
        }
        if (!uname.matches("[a-z0-9._-]+")) {
            throw ApiException.badRequest(
                    "The username may only contain lowercase letters, digits, dot, underscore and hyphen.");
        }
        if (repo.existsByUsernameIgnoreCase(uname)) {
            throw ApiException.conflict("That username is already taken.");
        }
        if (fullName == null || fullName.isBlank()) {
            throw ApiException.badRequest("Please enter the person's full name.");
        }
        validatePassword(rawPassword);

        User u = new User();
        u.setUsername(uname);
        u.setFullName(fullName.trim());
        u.setPasswordHash(encoder.encode(rawPassword));
        u.setRole(role == null ? Role.STAFF : role);
        u.setActive(true);
        u.setMustChangePassword(mustChangePassword);
        u.setCreatedAt(LocalDateTime.now());
        return u;
    }

    /**
     * No path through the UI may leave the installation without a usable
     * administrator, or the owner would be locked out of their own data.
     */
    private void guardLastAdmin(User target, Role newRole, boolean newActive) {
        boolean wasUsableAdmin = target.getRole() == Role.ADMIN && target.isActive();
        boolean staysUsableAdmin = newRole == Role.ADMIN && newActive;
        if (!wasUsableAdmin || staysUsableAdmin) {
            return;
        }
        long otherAdmins = repo.findAll().stream()
                .filter(u -> !u.getId().equals(target.getId()))
                .filter(u -> u.getRole() == Role.ADMIN && u.isActive())
                .count();
        if (otherAdmins == 0) {
            throw ApiException.conflict(
                    "This is the only active administrator. Create another administrator first.");
        }
    }

    void validatePassword(String raw) {
        if (raw == null || raw.length() < MIN_PASSWORD_LENGTH) {
            throw ApiException.badRequest(
                    "The password must be at least " + MIN_PASSWORD_LENGTH + " characters.");
        }
        if (!HAS_LETTER.matcher(raw).find() || !HAS_DIGIT.matcher(raw).find()) {
            throw ApiException.badRequest("The password must contain both a letter and a number.");
        }
        String lower = raw.toLowerCase();
        if (lower.contains("password") || lower.equals("admin123") || lower.contains("12345678")) {
            throw ApiException.badRequest("That password is too easy to guess. Please choose another.");
        }
    }
}
