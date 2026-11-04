package com.torquebay.workshop.web;

import com.torquebay.workshop.domain.Booking;
import com.torquebay.workshop.domain.BookingStatus;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.service.BookingService;
import lombok.RequiredArgsConstructor;
import org.springframework.format.annotation.DateTimeFormat;
import org.springframework.security.access.prepost.PreAuthorize;
import org.springframework.web.bind.annotation.DeleteMapping;
import org.springframework.web.bind.annotation.GetMapping;
import org.springframework.web.bind.annotation.PathVariable;
import org.springframework.web.bind.annotation.PostMapping;
import org.springframework.web.bind.annotation.PutMapping;
import org.springframework.web.bind.annotation.RequestBody;
import org.springframework.web.bind.annotation.RequestMapping;
import org.springframework.web.bind.annotation.RequestParam;
import org.springframework.web.bind.annotation.RestController;

import java.time.LocalDate;
import java.util.List;
import java.util.Map;

@RestController
@RequestMapping("/api/bookings")
@RequiredArgsConstructor
public class BookingController {

    private final BookingService bookings;

    public record StatusChange(BookingStatus status, String note) {}

    public record FollowUpRequest(
            @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate followUpDate, String note) {}

    @GetMapping
    public List<Booking> list(@RequestParam(required = false) BookingStatus status,
                              @RequestParam(required = false)
                              @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date) {
        return date != null ? bookings.onDate(date) : bookings.list(status);
    }

    @GetMapping("/{id}")
    public Booking one(@PathVariable Long id) {
        return bookings.byId(id);
    }

    /** Slot availability for one day, so the UI can stop double booking. */
    @GetMapping("/schedule")
    public BookingService.DaySchedule schedule(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate date) {
        return bookings.schedule(date);
    }

    @GetMapping("/calendar")
    public List<Booking> calendar(
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate from,
            @RequestParam @DateTimeFormat(iso = DateTimeFormat.ISO.DATE) LocalDate to) {
        return bookings.between(from, to);
    }

    @GetMapping("/follow-ups")
    public List<Booking> followUps() {
        return bookings.followUpsDue();
    }

    @GetMapping("/slots")
    public List<String> slots() {
        return bookings.slots();
    }

    @PostMapping
    @PreAuthorize("hasRole('MANAGER')")
    public Booking create(@RequestBody BookingService.BookingForm form) {
        return bookings.create(form);
    }

    @PutMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public Booking update(@PathVariable Long id, @RequestBody BookingService.BookingForm form) {
        return bookings.update(id, form);
    }

    @PostMapping("/{id}/status")
    @PreAuthorize("hasRole('MANAGER')")
    public Booking changeStatus(@PathVariable Long id, @RequestBody StatusChange body) {
        return bookings.changeStatus(id, body.status(), body.note());
    }

    @PostMapping("/{id}/follow-up")
    @PreAuthorize("hasRole('MANAGER')")
    public Booking followUp(@PathVariable Long id, @RequestBody FollowUpRequest body) {
        return bookings.setFollowUp(id, body.followUpDate(), body.note());
    }

    /** Creates or reuses the customer and vehicle, then opens a job card. */
    @PostMapping("/{id}/convert")
    @PreAuthorize("hasRole('MANAGER')")
    public JobCard convert(@PathVariable Long id, @RequestBody BookingService.ConvertForm form) {
        return bookings.convertToJobCard(id, form);
    }

    @DeleteMapping("/{id}")
    @PreAuthorize("hasRole('MANAGER')")
    public Map<String, Object> delete(@PathVariable Long id) {
        bookings.delete(id);
        return Map.of("deleted", true);
    }
}
