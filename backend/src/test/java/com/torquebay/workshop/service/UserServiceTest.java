package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Role;
import com.torquebay.workshop.domain.User;
import com.torquebay.workshop.repo.UserRepository;
import com.torquebay.workshop.web.ApiException;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.api.extension.ExtendWith;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;
import org.mockito.InjectMocks;
import org.mockito.Mock;
import org.mockito.junit.jupiter.MockitoExtension;
import org.mockito.junit.jupiter.MockitoSettings;
import org.mockito.quality.Strictness;
import org.springframework.security.crypto.bcrypt.BCryptPasswordEncoder;
import org.springframework.security.crypto.password.PasswordEncoder;

import java.time.LocalDateTime;
import java.util.List;
import java.util.Optional;

import static org.junit.jupiter.api.Assertions.assertEquals;
import static org.junit.jupiter.api.Assertions.assertFalse;
import static org.junit.jupiter.api.Assertions.assertNotEquals;
import static org.junit.jupiter.api.Assertions.assertThrows;
import static org.junit.jupiter.api.Assertions.assertTrue;
import static org.mockito.ArgumentMatchers.any;
import static org.mockito.ArgumentMatchers.anyString;
import static org.mockito.Mockito.never;
import static org.mockito.Mockito.verify;
import static org.mockito.Mockito.when;

@ExtendWith(MockitoExtension.class)
@MockitoSettings(strictness = Strictness.LENIENT)
@DisplayName("User accounts and password policy")
class UserServiceTest {

    @Mock
    private UserRepository repo;
    @Mock
    private AuditService audit;
    @Mock
    private CurrentUser currentUser;

    private UserService service;
    private PasswordEncoder encoder;

    @BeforeEach
    void setUp() {
        encoder = new BCryptPasswordEncoder(4);   // low cost keeps the test fast
        service = new UserService(repo, encoder, audit, currentUser);
    }

    @ParameterizedTest
    @DisplayName("weak passwords are rejected")
    @ValueSource(strings = {"short1", "alllettersonly", "1234567890", "Password1",
                            "mypassword1", "admin123", "abcd12345678"})
    void weakPasswordsRejected(String weak) {
        assertThrows(ApiException.class, () -> service.validatePassword(weak),
                "expected '" + weak + "' to be rejected");
    }

    @ParameterizedTest
    @DisplayName("reasonable passwords are accepted")
    @ValueSource(strings = {"Garage@2026", "Workshop21", "kl14ab1234X", "Str8Line!"})
    void strongPasswordsAccepted(String strong) {
        service.validatePassword(strong);   // must not throw
    }

    @Test
    @DisplayName("passwords are stored only as BCrypt hashes")
    void passwordIsHashed() {
        when(repo.count()).thenReturn(0L);
        when(repo.existsByUsernameIgnoreCase(anyString())).thenReturn(false);
        when(repo.save(any(User.class))).thenAnswer(i -> {
            User u = i.getArgument(0);
            u.setId(1L);
            return u;
        });

        User created = service.createFirstAdmin("owner", "Workshop Owner", "Garage@2026");

        assertNotEquals("Garage@2026", created.getPasswordHash());
        assertTrue(created.getPasswordHash().startsWith("$2"), created.getPasswordHash());
        assertTrue(encoder.matches("Garage@2026", created.getPasswordHash()));
        assertEquals(Role.ADMIN, created.getRole());
        assertTrue(created.isActive());
    }

    @Test
    @DisplayName("the first-admin endpoint refuses once any user exists")
    void firstAdminOnlyOnce() {
        when(repo.count()).thenReturn(1L);
        ApiException e = assertThrows(ApiException.class,
                () -> service.createFirstAdmin("owner2", "Second", "Garage@2026"));
        assertTrue(e.getMessage().contains("already been completed"), e.getMessage());
        verify(repo, never()).save(any(User.class));
    }

    @Test
    @DisplayName("usernames are normalised and validated")
    void usernameRules() {
        when(repo.count()).thenReturn(0L);
        when(repo.existsByUsernameIgnoreCase(anyString())).thenReturn(false);
        when(repo.save(any(User.class))).thenAnswer(i -> i.getArgument(0));

        User u = service.createFirstAdmin("  OWNER  ", "Owner", "Garage@2026");
        assertEquals("owner", u.getUsername());

        assertThrows(ApiException.class,
                () -> service.create("ab", "Too Short", "Garage@2026", Role.STAFF, false));
        assertThrows(ApiException.class,
                () -> service.create("has space", "Bad", "Garage@2026", Role.STAFF, false));
        assertThrows(ApiException.class,
                () -> service.create("has@symbol", "Bad", "Garage@2026", Role.STAFF, false));
    }

    @Test
    @DisplayName("a taken username is refused")
    void duplicateUsername() {
        when(repo.count()).thenReturn(1L);
        when(repo.existsByUsernameIgnoreCase("taken")).thenReturn(true);
        assertThrows(ApiException.class,
                () -> service.create("taken", "Someone", "Garage@2026", Role.STAFF, false));
    }

    @Test
    @DisplayName("the last active administrator cannot be demoted or deactivated")
    void lastAdminIsProtected() {
        User admin = user(1L, "owner", Role.ADMIN, true);
        User staff = user(2L, "sujith", Role.STAFF, true);
        when(repo.findById(1L)).thenReturn(Optional.of(admin));
        when(repo.findAll()).thenReturn(List.of(admin, staff));

        assertThrows(ApiException.class, () -> service.update(1L, null, Role.MANAGER, null));
        assertThrows(ApiException.class, () -> service.update(1L, null, null, false));
        assertThrows(ApiException.class, () -> service.delete(1L));
    }

    @Test
    @DisplayName("an administrator can be demoted once another one exists")
    void secondAdminAllowsDemotion() {
        User admin = user(1L, "owner", Role.ADMIN, true);
        User admin2 = user(2L, "backup", Role.ADMIN, true);
        when(repo.findById(1L)).thenReturn(Optional.of(admin));
        when(repo.findAll()).thenReturn(List.of(admin, admin2));
        when(repo.save(any(User.class))).thenAnswer(i -> i.getArgument(0));

        User updated = service.update(1L, null, Role.MANAGER, null);
        assertEquals(Role.MANAGER, updated.getRole());
    }

    @Test
    @DisplayName("changing your own password requires the current one")
    void changeOwnPassword() {
        User u = user(7L, "sujith", Role.STAFF, true);
        u.setPasswordHash(encoder.encode("Workshop21"));
        when(currentUser.userId()).thenReturn(Optional.of(7L));
        when(repo.findById(7L)).thenReturn(Optional.of(u));
        when(repo.save(any(User.class))).thenAnswer(i -> i.getArgument(0));

        ApiException wrong = assertThrows(ApiException.class,
                () -> service.changeOwnPassword("not-it-1", "Newpass@99"));
        assertEquals("WRONG_PASSWORD", wrong.getCode());

        // Cannot reuse the same password.
        assertThrows(ApiException.class,
                () -> service.changeOwnPassword("Workshop21", "Workshop21"));

        service.changeOwnPassword("Workshop21", "Newpass@99");
        assertTrue(encoder.matches("Newpass@99", u.getPasswordHash()));
        assertFalse(u.isMustChangePassword());
    }

    private static User user(Long id, String username, Role role, boolean active) {
        User u = new User();
        u.setId(id);
        u.setUsername(username);
        u.setFullName(username);
        u.setRole(role);
        u.setActive(active);
        u.setPasswordHash("$2a$04$placeholderplaceholderplaceholderplaceholderplaceholder");
        u.setCreatedAt(LocalDateTime.now());
        return u;
    }
}
