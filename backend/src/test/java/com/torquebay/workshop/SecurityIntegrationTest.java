package com.torquebay.workshop;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.springframework.beans.factory.annotation.Autowired;
import org.springframework.boot.test.autoconfigure.web.servlet.AutoConfigureMockMvc;
import org.springframework.boot.test.context.SpringBootTest;
import org.springframework.security.test.context.support.WithMockUser;
import org.springframework.test.context.ActiveProfiles;
import org.springframework.test.web.servlet.MockMvc;

import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.get;
import static org.springframework.test.web.servlet.request.MockMvcRequestBuilders.post;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.jsonPath;
import static org.springframework.test.web.servlet.result.MockMvcResultMatchers.status;

/**
 * Verifies that the role rules are enforced by the server, not just hidden in
 * the user interface.
 */
@SpringBootTest
@AutoConfigureMockMvc
@ActiveProfiles("test")
@DisplayName("Endpoint authorisation")
class SecurityIntegrationTest {

    @Autowired
    private MockMvc mvc;

    @Test
    @DisplayName("the health probe is public so the launcher can poll it")
    void healthIsPublic() throws Exception {
        mvc.perform(get("/api/health"))
                .andExpect(status().isOk())
                .andExpect(jsonPath("$.status").value("UP"));
    }

    @Test
    @DisplayName("the first-run wizard is reachable without a login")
    void setupStatusIsPublic() throws Exception {
        mvc.perform(get("/api/setup/status")).andExpect(status().isOk());
    }

    @Test
    @DisplayName("business endpoints reject anonymous callers with 401")
    void anonymousIsRejected() throws Exception {
        for (String path : new String[]{"/api/customers", "/api/job-cards", "/api/invoices",
                                        "/api/dashboard", "/api/reports", "/api/settings",
                                        "/api/users", "/api/audit", "/api/backup"}) {
            mvc.perform(get(path))
                    .andExpect(status().isUnauthorized());
        }
    }

    @Test
    @WithMockUser(username = "sujith", roles = {"STAFF"})
    @DisplayName("STAFF is confined to its own work")
    void staffIsConfined() throws Exception {
        // Allowed: look customers up, see their jobs, read the dashboard.
        mvc.perform(get("/api/customers")).andExpect(status().isOk());
        mvc.perform(get("/api/job-cards")).andExpect(status().isOk());
        mvc.perform(get("/api/dashboard")).andExpect(status().isOk());
        mvc.perform(get("/api/services")).andExpect(status().isOk());

        // Refused: money, staff records, settings, backups, the audit trail.
        mvc.perform(get("/api/invoices")).andExpect(status().isForbidden());
        mvc.perform(get("/api/quotations")).andExpect(status().isForbidden());
        mvc.perform(get("/api/payments")).andExpect(status().isForbidden());
        mvc.perform(get("/api/expenses")).andExpect(status().isForbidden());
        mvc.perform(get("/api/reports")).andExpect(status().isForbidden());
        mvc.perform(get("/api/users")).andExpect(status().isForbidden());
        mvc.perform(get("/api/audit")).andExpect(status().isForbidden());
        mvc.perform(get("/api/backup")).andExpect(status().isForbidden());
        mvc.perform(get("/api/employees")).andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "manager1", roles = {"MANAGER"})
    @DisplayName("MANAGER runs the shop floor and the billing, but not the business")
    void managerScope() throws Exception {
        mvc.perform(get("/api/invoices")).andExpect(status().isOk());
        mvc.perform(get("/api/quotations")).andExpect(status().isOk());
        mvc.perform(get("/api/payments")).andExpect(status().isOk());
        mvc.perform(get("/api/reports")).andExpect(status().isOk());
        mvc.perform(get("/api/suppliers")).andExpect(status().isOk());
        mvc.perform(get("/api/inventory/products")).andExpect(status().isOk());
        mvc.perform(get("/api/employees")).andExpect(status().isOk());
        mvc.perform(get("/api/marketing/templates")).andExpect(status().isOk());

        mvc.perform(get("/api/users")).andExpect(status().isForbidden());
        mvc.perform(get("/api/audit")).andExpect(status().isForbidden());
        mvc.perform(get("/api/expenses")).andExpect(status().isForbidden());
        mvc.perform(get("/api/backup")).andExpect(status().isForbidden());
        mvc.perform(post("/api/backup").contentType("application/json").content("{}"))
                .andExpect(status().isForbidden());
    }

    @Test
    @WithMockUser(username = "owner", roles = {"ADMIN"})
    @DisplayName("ADMIN reaches everything, including money and settings")
    void adminScope() throws Exception {
        mvc.perform(get("/api/invoices")).andExpect(status().isOk());
        mvc.perform(get("/api/users")).andExpect(status().isOk());
        mvc.perform(get("/api/audit")).andExpect(status().isOk());
        mvc.perform(get("/api/expenses")).andExpect(status().isOk());
        mvc.perform(get("/api/backup")).andExpect(status().isOk());
        mvc.perform(get("/api/settings")).andExpect(status().isOk());
        mvc.perform(get("/api/employees")).andExpect(status().isOk());
    }

    @Test
    @WithMockUser(username = "sujith", roles = {"STAFF"})
    @DisplayName("settings are readable by any signed-in user so the UI can render")
    void settingsReadableByAll() throws Exception {
        mvc.perform(get("/api/settings")).andExpect(status().isOk());
        mvc.perform(get("/api/settings/summary")).andExpect(status().isOk());
        // but not writable
        mvc.perform(org.springframework.test.web.servlet.request.MockMvcRequestBuilders
                        .put("/api/settings")
                        .contentType("application/json")
                        .content("{\"business.name\":\"Hacked\"}"))
                .andExpect(status().isForbidden());
    }

    @Test
    @DisplayName("a wrong password returns 401 with a non-specific message")
    void loginFailureIsVague() throws Exception {
        mvc.perform(post("/api/auth/login")
                        .contentType("application/json")
                        .content("{\"username\":\"nobody\",\"password\":\"whatever1\"}"))
                .andExpect(status().isUnauthorized())
                .andExpect(jsonPath("$.error").value("BAD_CREDENTIALS"))
                // Must not reveal whether the username exists.
                .andExpect(jsonPath("$.message").value("Incorrect username or password."));
    }
}
