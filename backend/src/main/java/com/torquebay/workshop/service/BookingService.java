package com.torquebay.workshop.service;

import com.torquebay.workshop.domain.Booking;
import com.torquebay.workshop.domain.BookingStatus;
import com.torquebay.workshop.domain.Customer;
import com.torquebay.workshop.domain.JobCard;
import com.torquebay.workshop.domain.Vehicle;
import com.torquebay.workshop.repo.BookingRepository;
import com.torquebay.workshop.web.ApiException;
import lombok.RequiredArgsConstructor;
import org.springframework.stereotype.Service;
import org.springframework.transaction.annotation.Transactional;

import java.time.LocalDate;
import java.time.LocalDateTime;
import java.util.List;

/**
 * Enquiries and appointments.
 *
 * A booking is the cheapest possible record of interest - a name, a phone
 * number and what they want - so a phone call never has to become a full
 * customer record before it is captured. Converting one creates (or reuses) the
 * customer and vehicle and opens a job card.
 */
@Service
@RequiredArgsConstructor
public class BookingService {

    /** Slots the workshop runs. Two bookings per slot is the practical ceiling. */
    private static final List<String> SLOTS =
            List.of("09:30-11:00", "11:00-12:30", "12:30-14:00",
                    "14:00-15:30", "15:30-17:00", "17:00-18:30", "18:30-19:30");
    private static final int CAPACITY_PER_SLOT = 2;

    private static final List<BookingStatus> CLOSED =
            List.of(BookingStatus.CANCELLED, BookingStatus.CONVERTED, BookingStatus.NO_SHOW);

    private final BookingRepository repo;
    private final CustomerService customers;
    private final VehicleService vehicles;
    private final JobCardService jobCards;
    private final AuditService audit;

    public record BookingForm(Long customerId, String customerName, String phone,
                              String vehicleInfo, String serviceInterest, String enquirySource,
                              LocalDate preferredDate, String preferredSlot,
                              String notes, LocalDate followUpDate) {}

    public record ConvertForm(String registrationNo, String brand, String model, String color,
                              Integer yearOfManufacture, LocalDate promisedDate,
                              String description) {}

    public record DaySchedule(LocalDate date, List<SlotAvailability> slots, int totalBookings) {}

    public record SlotAvailability(String slot, long booked, int capacity, boolean available) {}

    // ------------------------------------------------------------------- reading

    @Transactional(readOnly = true)
    public List<Booking> list(BookingStatus status) {
        return status == null ? repo.findAllByOrderByIdDesc()
                              : repo.findByStatusOrderByPreferredDateAsc(status);
    }

    @Transactional(readOnly = true)
    public Booking byId(Long id) {
        return repo.findById(id).orElseThrow(() -> ApiException.notFound("Booking", id));
    }

    @Transactional(readOnly = true)
    public List<Booking> onDate(LocalDate date) {
        return repo.findByPreferredDateOrderByPreferredSlotAsc(date);
    }

    @Transactional(readOnly = true)
    public List<Booking> between(LocalDate from, LocalDate to) {
        return repo.findByPreferredDateBetweenOrderByPreferredDateAsc(from, to);
    }

    /** Follow-ups due today or overdue, for the dashboard reminder list. */
    @Transactional(readOnly = true)
    public List<Booking> followUpsDue() {
        return repo.findByFollowUpDateLessThanEqualAndStatusNotInOrderByFollowUpDateAsc(
                LocalDate.now(), CLOSED);
    }

    @Transactional(readOnly = true)
    public DaySchedule schedule(LocalDate date) {
        List<SlotAvailability> slots = SLOTS.stream().map(slot -> {
            long booked = repo.countByPreferredDateAndPreferredSlotAndStatusNotIn(date, slot, CLOSED);
            return new SlotAvailability(slot, booked, CAPACITY_PER_SLOT, booked < CAPACITY_PER_SLOT);
        }).toList();
        return new DaySchedule(date, slots, (int) repo.countByPreferredDate(date));
    }

    @Transactional(readOnly = true)
    public List<String> slots() {
        return SLOTS;
    }

    // ------------------------------------------------------------------- writing

    @Transactional
    public Booking create(BookingForm form) {
        String phone = CustomerService.normalisePhone(form.phone());
        if (phone.length() < 7) {
            throw ApiException.badRequest("Please enter a valid phone number.");
        }
        String name = form.customerName();
        if (form.customerId() != null) {
            Customer c = customers.byId(form.customerId());
            if (name == null || name.isBlank()) {
                name = c.getName();
            }
        }
        if (name == null || name.isBlank()) {
            throw ApiException.badRequest("Please enter the caller's name.");
        }
        assertSlotFree(form.preferredDate(), form.preferredSlot(), null);

        Booking b = new Booking();
        b.setCustomerId(form.customerId());
        b.setCustomerName(name.trim());
        b.setPhone(phone);
        b.setVehicleInfo(blankToNull(form.vehicleInfo()));
        b.setServiceInterest(blankToNull(form.serviceInterest()));
        b.setEnquirySource(blankToNull(form.enquirySource()));
        b.setPreferredDate(form.preferredDate());
        b.setPreferredSlot(blankToNull(form.preferredSlot()));
        b.setStatus(form.preferredDate() == null ? BookingStatus.NEW : BookingStatus.SCHEDULED);
        b.setNotes(blankToNull(form.notes()));
        b.setFollowUpDate(form.followUpDate());
        b.setCreatedAt(LocalDateTime.now());
        Booking saved = repo.save(b);

        audit.record("BOOKING_CREATED", "Booking", saved.getId(),
                saved.getCustomerName() + " / " + saved.getPhone()
                        + (saved.getPreferredDate() == null ? " (no date yet)"
                           : " on " + saved.getPreferredDate() + " " + nz(saved.getPreferredSlot())));
        return saved;
    }

    @Transactional
    public Booking update(Long id, BookingForm form) {
        Booking b = byId(id);
        if (b.getStatus() == BookingStatus.CONVERTED) {
            throw ApiException.conflict("This enquiry has become a job card and can no longer be edited.");
        }
        assertSlotFree(form.preferredDate(), form.preferredSlot(), id);

        if (form.customerName() != null && !form.customerName().isBlank()) {
            b.setCustomerName(form.customerName().trim());
        }
        if (form.phone() != null && !form.phone().isBlank()) {
            b.setPhone(CustomerService.normalisePhone(form.phone()));
        }
        b.setVehicleInfo(blankToNull(form.vehicleInfo()));
        b.setServiceInterest(blankToNull(form.serviceInterest()));
        b.setEnquirySource(blankToNull(form.enquirySource()));
        b.setPreferredDate(form.preferredDate());
        b.setPreferredSlot(blankToNull(form.preferredSlot()));
        b.setNotes(blankToNull(form.notes()));
        b.setFollowUpDate(form.followUpDate());
        if (form.customerId() != null) {
            b.setCustomerId(form.customerId());
        }
        b.setUpdatedAt(LocalDateTime.now());
        Booking saved = repo.save(b);
        audit.record("BOOKING_UPDATED", "Booking", id, saved.getCustomerName());
        return saved;
    }

    @Transactional
    public Booking changeStatus(Long id, BookingStatus status, String note) {
        Booking b = byId(id);
        if (b.getStatus() == BookingStatus.CONVERTED) {
            throw ApiException.conflict("This enquiry has already become a job card.");
        }
        if (status == BookingStatus.CONVERTED) {
            throw ApiException.badRequest("Use 'Convert to job card' rather than setting this status.");
        }
        b.setStatus(status);
        b.setUpdatedAt(LocalDateTime.now());
        Booking saved = repo.save(b);
        audit.record("BOOKING_" + status.name(), "Booking", id,
                b.getCustomerName() + (note == null || note.isBlank() ? "" : ": " + note));
        return saved;
    }

    @Transactional
    public Booking setFollowUp(Long id, LocalDate date, String note) {
        Booking b = byId(id);
        b.setFollowUpDate(date);
        if (note != null && !note.isBlank()) {
            b.setNotes((b.getNotes() == null ? "" : b.getNotes() + "\n") + note.trim());
        }
        b.setUpdatedAt(LocalDateTime.now());
        return repo.save(b);
    }

    /**
     * Turns an enquiry into real work: finds or creates the customer by phone,
     * finds or creates the vehicle by registration, then opens a job card.
     */
    @Transactional
    public JobCard convertToJobCard(Long id, ConvertForm form) {
        Booking b = byId(id);
        if (b.getStatus() == BookingStatus.CONVERTED) {
            throw ApiException.conflict("This enquiry has already been converted"
                    + (b.getConvertedJobCardId() == null ? "."
                       : " to job card " + b.getConvertedJobCardId() + "."));
        }
        String reg = VehicleService.normaliseRegistration(form.registrationNo());
        if (reg.length() < 4) {
            throw ApiException.badRequest("Please enter the vehicle registration number.");
        }

        Customer customer = b.getCustomerId() != null
                ? customers.byId(b.getCustomerId())
                : customers.findOrCreateByPhone(b.getCustomerName(), b.getPhone(), b.getEnquirySource());

        Vehicle vehicle = vehicles.list(reg).stream()
                .filter(v -> v.getRegistrationNo().equals(reg))
                .findFirst()
                .orElseGet(() -> vehicles.create(new VehicleService.VehicleForm(
                        customer.getId(), reg, form.brand(), form.model(), form.color(),
                        form.yearOfManufacture(), null, "Created from enquiry " + b.getId())));

        if (!vehicle.getCustomerId().equals(customer.getId())) {
            throw ApiException.conflict("Registration " + reg
                    + " is already on file against a different customer. "
                    + "Open that customer's record instead.");
        }

        String description = form.description() == null || form.description().isBlank()
                ? b.getServiceInterest()
                : form.description();

        JobCard job = jobCards.create(new JobCardService.JobCardForm(
                customer.getId(), vehicle.getId(), b.getId(), description,
                form.promisedDate(), null, null, List.of(), List.of()));

        b.setCustomerId(customer.getId());
        b.setStatus(BookingStatus.CONVERTED);
        b.setConvertedJobCardId(job.getId());
        b.setUpdatedAt(LocalDateTime.now());
        repo.save(b);

        audit.record("BOOKING_CONVERTED", "Booking", id,
                "Enquiry from " + b.getCustomerName() + " became job card " + job.getJobNumber());
        return job;
    }

    @Transactional
    public void delete(Long id) {
        Booking b = byId(id);
        if (b.getStatus() == BookingStatus.CONVERTED) {
            throw ApiException.conflict(
                    "This enquiry became a job card and must be kept for your records.");
        }
        repo.delete(b);
        audit.record("BOOKING_DELETED", "Booking", id, b.getCustomerName());
    }

    // ------------------------------------------------------------------ internals

    /** Stops the same slot being promised to more cars than the bay can hold. */
    private void assertSlotFree(LocalDate date, String slot, Long excludingId) {
        if (date == null || slot == null || slot.isBlank()) {
            return;
        }
        long booked = repo.countByPreferredDateAndPreferredSlotAndStatusNotIn(date, slot.trim(), CLOSED);
        if (excludingId != null) {
            Booking current = repo.findById(excludingId).orElse(null);
            if (current != null && date.equals(current.getPreferredDate())
                    && slot.trim().equals(current.getPreferredSlot())
                    && !CLOSED.contains(current.getStatus())) {
                booked--;   // editing its own booking must not count against it
            }
        }
        if (booked >= CAPACITY_PER_SLOT) {
            throw ApiException.conflict("The " + slot + " slot on " + date
                    + " already has " + booked + " vehicles booked. Please pick another slot.");
        }
    }

    private static String nz(String s) {
        return s == null ? "" : s;
    }

    private static String blankToNull(String s) {
        return (s == null || s.isBlank()) ? null : s.trim();
    }
}
