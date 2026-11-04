package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Role;
import com.torquebay.workshop.security.AppUserPrincipal;
import com.torquebay.workshop.service.AuditService;
import com.torquebay.workshop.service.CurrentUser;
import com.torquebay.workshop.service.UserService;
import jakarta.servlet.http.HttpServletRequest;
import jakarta.servlet.http.HttpSession;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import lombok.RequiredArgsConstructor;
import lombok.extern.slf4j.Slf4j;
import org.springframework.http.HttpStatus;
import org.springframework.security.authentication.AuthenticationManager;
import org.springframework.security.authentication.BadCredentialsException;
import org.springframework.security.authentication.DisabledException;
import org.springframework.security.authentication.UsernamePasswordAuthenticationToken;
import org.springframework.security.core.Authentication;
import org.springframework.security.core.context.SecurityContext;
import org.springframework.security.core.context.SecurityContextHolder;
import org.springframework.security.web.context.HttpSessionSecurityContextRepository;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

@Slf4j
@RestController
@RequestMapping("/api/auth")
@RequiredArgsConstructor
public class AuthController {

    private final AuthenticationManager authManager;
    private final UserService userService;
    private final AuditService audit;
    private final CurrentUser currentUser;

    public record LoginRequest(@NotBlank String username, @NotBlank String password) {}

    public record ChangePasswordRequest(@NotBlank String currentPassword,
                                        @NotBlank String newPassword) {}

    @PostMapping("/login")
    public Map<String, Object> login(@Valid @RequestBody LoginRequest req, HttpServletRequest http) {
        String username = req.username().trim().toLowerCase();
        try {
            Authentication auth = authManager.authenticate(
                    new UsernamePasswordAuthenticationToken(username, req.password()));

            // Session fixation guard: discard any pre-login session, then start a new
            // one. A plain changeSessionId() is not enough because the login request
            // normally arrives with no session at all.
            HttpSession existing = http.getSession(false);
            if (existing != null) {
                existing.invalidate();
            }
            SecurityContext context = SecurityContextHolder.createEmptyContext();
            context.setAuthentication(auth);
            SecurityContextHolder.setContext(context);
            http.getSession(true).setAttribute(
                    HttpSessionSecurityContextRepository.SPRING_SECURITY_CONTEXT_KEY, context);

            userService.markLogin(username);
            audit.recordAs(username, "LOGIN_SUCCESS", "User", null, "Signed in.");
            return describe((AppUserPrincipal) auth.getPrincipal());

        } catch (DisabledException e) {
            audit.recordAs(username, "LOGIN_BLOCKED", "User", null, "Account is deactivated.");
            throw new ApiException(HttpStatus.FORBIDDEN, "ACCOUNT_DISABLED",
                    "This account has been deactivated. Ask an administrator to re-enable it.");
        } catch (BadCredentialsException | org.springframework.security.core.userdetails.UsernameNotFoundException e) {
            audit.recordAs(username, "LOGIN_FAILED", "User", null, "Incorrect username or password.");
            throw new ApiException(HttpStatus.UNAUTHORIZED, "BAD_CREDENTIALS",
                    "Incorrect username or password.");
        }
    }

    /** Lets the UI restore an existing session on window reload. */
    @GetMapping("/session")
    public Map<String, Object> session() {
        return currentUser.principal()
                .map(this::describe)
                .orElseGet(() -> Map.of("authenticated", false));
    }

    @PostMapping("/change-password")
    public Map<String, Object> changePassword(@Valid @RequestBody ChangePasswordRequest req) {
        userService.changeOwnPassword(req.currentPassword(), req.newPassword());
        return Map.of("changed", true);
    }

    private Map<String, Object> describe(AppUserPrincipal p) {
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("authenticated", true);
        out.put("userId", p.getUserId());
        out.put("username", p.getUsername());
        out.put("fullName", p.getFullName());
        out.put("role", p.getRole().name());
        out.put("mustChangePassword", p.isMustChangePassword());
        out.put("permissions", permissionsFor(p.getRole()));
        return out;
    }

    /**
     * Coarse capability flags the React app uses to hide what a role cannot do.
     * These mirror the server-side @PreAuthorize rules - the UI is a convenience,
     * the controller annotations are the actual enforcement.
     */
    private Map<String, Boolean> permissionsFor(Role role) {
        boolean admin = role == Role.ADMIN;
        boolean manager = role == Role.ADMIN || role == Role.MANAGER;
        Map<String, Boolean> p = new LinkedHashMap<>();
        p.put("viewDashboard", true);
        p.put("manageCustomers", manager);
        p.put("viewCustomers", true);
        p.put("manageJobCards", manager);
        p.put("updateAssignedJobs", true);
        p.put("manageQuotations", manager);
        p.put("manageInvoices", manager);
        p.put("recordPayments", manager);
        p.put("manageInventory", manager);
        p.put("consumeStock", true);
        p.put("manageSuppliers", manager);
        p.put("viewReports", manager);
        p.put("manageEmployees", admin);
        p.put("manageExpenses", admin);
        p.put("manageUsers", admin);
        p.put("manageSettings", admin);
        p.put("manageBackups", admin);
        p.put("viewAudit", admin);
        p.put("deleteFinancialRecords", admin);
        return p;
    }
}
