package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Role;
import com.torquebay.workshop.domain.User;
import com.torquebay.workshop.service.UserService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import lombok.RequiredArgsConstructor;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/users")
@PreAuthorize("hasRole('ADMIN')")
@RequiredArgsConstructor
public class UserController {

    private final UserService users;

    public record CreateRequest(@NotBlank String username, @NotBlank String fullName,
                                @NotBlank String password, Role role,
                                Boolean mustChangePassword) {}

    public record UpdateRequest(String fullName, Role role, Boolean active) {}

    public record ResetRequest(@NotBlank String password, Boolean mustChange) {}

    /** Password hashes are never serialised - only these fields leave the server. */
    @GetMapping
    public List<Map<String, Object>> list() {
        return users.list().stream().map(UserController::describe).toList();
    }

    @GetMapping("/{id}")
    public Map<String, Object> one(@PathVariable Long id) {
        return describe(users.byId(id));
    }

    @PostMapping
    public Map<String, Object> create(@Valid @RequestBody CreateRequest body) {
        return describe(users.create(body.username(), body.fullName(), body.password(),
                body.role() == null ? Role.STAFF : body.role(),
                body.mustChangePassword() != null && body.mustChangePassword()));
    }

    @PutMapping("/{id}")
    public Map<String, Object> update(@PathVariable Long id, @RequestBody UpdateRequest body) {
        return describe(users.update(id, body.fullName(), body.role(), body.active()));
    }

    @PostMapping("/{id}/reset-password")
    public Map<String, Object> reset(@PathVariable Long id, @Valid @RequestBody ResetRequest body) {
        users.resetPassword(id, body.password(), body.mustChange() == null || body.mustChange());
        return Map.of("reset", true);
    }

    @DeleteMapping("/{id}")
    public Map<String, Object> delete(@PathVariable Long id) {
        users.delete(id);
        return Map.of("deleted", true);
    }

    @GetMapping("/roles")
    public List<Map<String, String>> roles() {
        return List.of(
                Map.of("value", "ADMIN", "label", "Administrator",
                       "description", "Full access including money, staff, settings and backups."),
                Map.of("value", "MANAGER", "label", "Manager",
                       "description", "Customers, vehicles, jobs, quotations, invoices, "
                                      + "inventory and reports."),
                Map.of("value", "STAFF", "label", "Staff",
                       "description", "Only their assigned work and the job updates it needs."));
    }

    private static Map<String, Object> describe(User u) {
        Map<String, Object> m = new LinkedHashMap<>();
        m.put("id", u.getId());
        m.put("username", u.getUsername());
        m.put("fullName", u.getFullName());
        m.put("role", u.getRole().name());
        m.put("active", u.isActive());
        m.put("mustChangePassword", u.isMustChangePassword());
        m.put("createdAt", u.getCreatedAt());
        m.put("lastLoginAt", u.getLastLoginAt());
        return m;
    }
}
