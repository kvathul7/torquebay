package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.User;
import com.torquebay.workshop.service.SettingService;
import com.torquebay.workshop.service.UserService;
import jakarta.validation.Valid;
import jakarta.validation.constraints.NotBlank;
import jakarta.validation.constraints.Size;
import lombok.RequiredArgsConstructor;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RestController;

import java.util.LinkedHashMap;
import java.util.Map;

/**
 * First-run setup wizard.
 *
 * The product ships with NO user accounts at all, so there is no default
 * password to look up. Until an administrator is created here the only reachable
 * endpoints are the health probe, the login endpoint (which cannot succeed) and
 * this wizard. Once a user exists, every method below refuses.
 */
@RestController
@RequestMapping("/api/setup")
@RequiredArgsConstructor
public class SetupController {

    private final UserService users;
    private final SettingService settings;

    public record FirstAdminRequest(
            @NotBlank @Size(min = 3, max = 60) String username,
            @NotBlank @Size(max = 120) String fullName,
            @NotBlank @Size(min = 8, max = 100) String password,
            String businessName,
            String businessPhone,
            String businessEmail,
            String businessAddress,
            String invoicePrefix,
            Boolean taxEnabled,
            String taxPercent
    ) {}

    @GetMapping("/status")
    public Map<String, Object> status() {
        boolean required = !users.anyUserExists();
        Map<String, Object> out = new LinkedHashMap<>();
        out.put("setupRequired", required);
        out.put("setupCompleted", settings.setupCompleted());
        // Deliberately the raw stored values, which are empty on a fresh
        // install. Returning the display fallback here would make the wizard
        // look pre-filled with a workshop name the buyer never entered.
        out.put("suggestedBusinessName", settings.getRaw("business.name"));
        out.put("suggestedAddress", settings.getRaw("business.address"));
        return out;
    }

    @PostMapping("/admin")
    public Map<String, Object> createAdmin(@Valid @RequestBody FirstAdminRequest req) {
        User admin = users.createFirstAdmin(req.username(), req.fullName(), req.password());

        Map<String, String> toSave = new LinkedHashMap<>();
        if (notBlank(req.businessName()))    toSave.put("business.name", req.businessName().trim());
        if (notBlank(req.businessPhone()))   toSave.put("business.phone", req.businessPhone().trim());
        if (notBlank(req.businessEmail()))   toSave.put("business.email", req.businessEmail().trim());
        if (notBlank(req.businessAddress())) toSave.put("business.address", req.businessAddress().trim());
        if (notBlank(req.invoicePrefix()))   toSave.put("invoice.prefix", req.invoicePrefix().trim());
        if (req.taxEnabled() != null)        toSave.put("tax.enabled", String.valueOf(req.taxEnabled()));
        if (notBlank(req.taxPercent()))      toSave.put("tax.defaultPercent", req.taxPercent().trim());
        toSave.put("setup.completed", "true");
        settings.putAll(toSave);

        Map<String, Object> out = new LinkedHashMap<>();
        out.put("created", true);
        out.put("username", admin.getUsername());
        out.put("message", "Administrator created. You can now sign in.");
        return out;
    }

    private static boolean notBlank(String s) {
        return s != null && !s.isBlank();
    }
}
