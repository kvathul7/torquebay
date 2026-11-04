"""
Generates the JPA entity classes for the TorqueBay backend.

Entities are deliberately FLAT: foreign keys are plain Long columns rather than
@ManyToOne object graphs. In a single-user desktop app that removes every
lazy-initialisation and Jackson-proxy failure mode, and service classes
assemble response DTOs explicitly instead.
"""
import os
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "backend/src/main/java/com/torquebay/workshop/domain"

ENUMS = {
    "Role", "JobStatus", "QuotationStatus", "InvoiceStatus", "PaymentMode",
    "LineItemType", "StockMovementType", "BookingStatus", "AttendanceStatus",
    "LeaveStatus", "PhotoType", "ExpenseCategory", "TemplateType",
}

# className: (tableName, docstring, "Type name, Type name, ...")
SPEC = {
"Setting": ("settings", "A single key/value application setting.",
    "String settingKey, String settingValue"),

"NumberSequence": ("number_sequences",
    "Allocator for human readable document numbers (JC0001, SLG0042 ...). "
    "Rows are locked pessimistically so two concurrent saves can never reuse a number.",
    "String seqKey, String prefix, Long nextValue, Integer padWidth"),

"User": ("users", "An application login. Passwords are stored as BCrypt hashes only.",
    "String username, String passwordHash, String fullName, Role role, boolean active, "
    "boolean mustChangePassword, LocalDateTime createdAt, LocalDateTime lastLoginAt"),

"Customer": ("customers", "A workshop customer.",
    "String name, String phone, String altPhone, String email, String address, String city, "
    "String enquirySource, String notes, LocalDateTime createdAt, LocalDateTime updatedAt"),

"Vehicle": ("vehicles", "A vehicle belonging to a customer. Registration number is unique.",
    "Long customerId, String registrationNo, String brand, String model, String color, "
    "Integer yearOfManufacture, String vin, String notes, LocalDateTime createdAt"),

"ServiceCatalogItem": ("services",
    "A sellable workshop service with a configurable default price. "
    "Named ServiceCatalogItem so it does not collide with Spring's @Service.",
    "String name, String category, String description, BigDecimal defaultPrice, "
    "String unit, boolean active"),

"Employee": ("employees", "A member of workshop staff.",
    "String employeeCode, String name, String phone, String designation, LocalDate joinDate, "
    "BigDecimal monthlySalary, BigDecimal commissionPercent, String address, String notes, "
    "boolean active, LocalDateTime createdAt"),

"Supplier": ("suppliers", "A parts or material supplier.",
    "String name, String contactPerson, String phone, String email, String address, "
    "String gstNo, String notes, boolean active, LocalDateTime createdAt"),

"Product": ("products", "An inventory item. stockQuantity is the authoritative on-hand figure.",
    "String sku, String name, String category, String unit, BigDecimal purchasePrice, "
    "BigDecimal sellingPrice, BigDecimal stockQuantity, BigDecimal reorderLevel, "
    "Long supplierId, String hsnCode, boolean active, LocalDateTime createdAt"),

"Booking": ("bookings", "A customer enquiry or workshop appointment.",
    "Long customerId, String customerName, String phone, String vehicleInfo, "
    "String serviceInterest, String enquirySource, LocalDate preferredDate, String preferredSlot, "
    "BookingStatus status, String notes, LocalDate followUpDate, Long convertedJobCardId, "
    "LocalDateTime createdAt, LocalDateTime updatedAt"),

"JobCard": ("job_cards", "One unit of work on one vehicle, from booking through delivery.",
    "String jobNumber, Long customerId, Long vehicleId, Long bookingId, String description, "
    "JobStatus status, BigDecimal estimatedPrice, LocalDate promisedDate, LocalDateTime receivedAt, "
    "LocalDateTime deliveredAt, int progressPercent, boolean customerApproved, "
    "String customerApprovalNote, LocalDateTime approvedAt, Integer odometerReading, "
    "String createdBy, LocalDateTime createdAt, LocalDateTime updatedAt"),

"JobCardServiceLine": ("job_card_services", "A service requested on a job card.",
    "Long jobCardId, Long serviceId, String description, BigDecimal quantity, "
    "BigDecimal unitPrice, BigDecimal lineTotal, boolean completed"),

"JobCardEmployee": ("job_card_employees", "An employee assigned to a job card, with their commission.",
    "Long jobCardId, Long employeeId, String roleInJob, BigDecimal commissionAmount"),

"JobPhoto": ("job_photos", "A before/after/progress photograph or document attached to a job card.",
    "Long jobCardId, PhotoType photoType, String fileName, String originalName, "
    "String contentType, long sizeBytes, String caption, LocalDateTime createdAt"),

"Quotation": ("quotations", "A priced proposal sent to a customer before work begins.",
    "String quotationNumber, Long customerId, Long vehicleId, Long jobCardId, "
    "QuotationStatus status, LocalDate quoteDate, LocalDate validUntil, BigDecimal subtotal, "
    "BigDecimal discountAmount, BigDecimal taxPercent, BigDecimal taxAmount, BigDecimal total, "
    "String notes, String terms, String createdBy, LocalDateTime createdAt, LocalDateTime updatedAt"),

"QuotationItem": ("quotation_items", "A single priced line on a quotation.",
    "Long quotationId, LineItemType itemType, Long productId, Long serviceId, String description, "
    "BigDecimal quantity, BigDecimal unitPrice, BigDecimal lineTotal, int sortOrder"),

"Invoice": ("invoices", "A tax invoice. amountPaid and balanceDue are maintained by PaymentService.",
    "String invoiceNumber, Long customerId, Long vehicleId, Long jobCardId, Long quotationId, "
    "InvoiceStatus status, LocalDate invoiceDate, LocalDate dueDate, BigDecimal subtotal, "
    "BigDecimal discountAmount, BigDecimal taxPercent, BigDecimal taxAmount, BigDecimal total, "
    "BigDecimal amountPaid, BigDecimal balanceDue, BigDecimal costOfParts, String notes, "
    "String createdBy, LocalDateTime createdAt, LocalDateTime updatedAt"),

"InvoiceItem": ("invoice_items", "A single priced line on an invoice.",
    "Long invoiceId, LineItemType itemType, Long productId, Long serviceId, String description, "
    "BigDecimal quantity, BigDecimal unitPrice, BigDecimal lineTotal, int sortOrder"),

"Payment": ("payments",
    "Money received from a customer. May be an advance (no invoice yet) or settle an invoice.",
    "String receiptNumber, Long invoiceId, Long customerId, Long jobCardId, BigDecimal amount, "
    "PaymentMode paymentMode, LocalDate paymentDate, String referenceNo, boolean advance, "
    "String notes, String createdBy, LocalDateTime createdAt"),

"Purchase": ("purchases", "Stock bought from a supplier. Receiving a purchase increases inventory.",
    "String purchaseNumber, Long supplierId, LocalDate purchaseDate, String supplierBillNo, "
    "BigDecimal subtotal, BigDecimal taxAmount, BigDecimal total, BigDecimal amountPaid, "
    "BigDecimal balanceDue, String notes, String createdBy, LocalDateTime createdAt"),

"PurchaseItem": ("purchase_items", "A line on a supplier purchase.",
    "Long purchaseId, Long productId, String description, BigDecimal quantity, "
    "BigDecimal unitPrice, BigDecimal lineTotal"),

"SupplierPayment": ("supplier_payments", "Money paid out to a supplier.",
    "Long supplierId, Long purchaseId, BigDecimal amount, PaymentMode paymentMode, "
    "LocalDate paymentDate, String referenceNo, String notes, LocalDateTime createdAt"),

"StockMovement": ("stock_movements",
    "Immutable audit row for every change to on-hand stock. balanceAfter makes the "
    "inventory ledger reconstructable without replaying products.stockQuantity.",
    "Long productId, StockMovementType movementType, BigDecimal quantity, BigDecimal unitCost, "
    "BigDecimal balanceAfter, Long jobCardId, Long purchaseId, String notes, String createdBy, "
    "LocalDateTime createdAt"),

"Expense": ("expenses", "A business expense.",
    "ExpenseCategory category, LocalDate expenseDate, BigDecimal amount, String description, "
    "String paidTo, PaymentMode paymentMode, String referenceNo, Long employeeId, "
    "String createdBy, LocalDateTime createdAt"),

"Attendance": ("attendance", "One employee's attendance on one date. Unique per (employee, date).",
    "Long employeeId, LocalDate attendanceDate, AttendanceStatus status, String checkIn, "
    "String checkOut, String notes"),

"LeaveRequest": ("leave_requests", "A leave application and its approval decision.",
    "Long employeeId, LocalDate fromDate, LocalDate toDate, String reason, LeaveStatus status, "
    "String decidedBy, LocalDateTime decidedAt, LocalDateTime createdAt"),

"SalaryAdvance": ("salary_advances", "Cash advanced to an employee, deducted from the next salary run.",
    "Long employeeId, BigDecimal amount, LocalDate advanceDate, boolean settled, String notes, "
    "LocalDateTime createdAt"),

"Incentive": ("incentives", "A discretionary incentive paid to an employee.",
    "Long employeeId, BigDecimal amount, LocalDate incentiveDate, String reason, LocalDateTime createdAt"),

"MarketingTemplate": ("marketing_templates",
    "A local text template with {{placeholders}}. No external AI service is required.",
    "String name, TemplateType templateType, String body, boolean builtIn, LocalDateTime createdAt"),

"ContentCalendarEntry": ("content_calendar", "A planned social media post.",
    "LocalDate scheduledDate, String channel, String title, String content, Long jobCardId, "
    "boolean posted, LocalDateTime createdAt"),

"AuditLog": ("audit_logs", "Append-only record of security and financial actions.",
    "String username, String action, String entityType, String entityId, String details, "
    "LocalDateTime createdAt"),
}

DEFAULTS = {"BigDecimal": " = BigDecimal.ZERO"}


def cap(s):
    return s[0].upper() + s[1:]


def render(cls, table, doc, spec):
    fields = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        ftype, fname = part.split()
        fields.append((ftype, fname))

    used = {t for t, _ in fields}
    imports = ["jakarta.persistence.Column", "jakarta.persistence.Entity",
               "jakarta.persistence.GeneratedValue", "jakarta.persistence.GenerationType",
               "jakarta.persistence.Id", "jakarta.persistence.Table"]
    if used & ENUMS:
        imports += ["jakarta.persistence.EnumType", "jakarta.persistence.Enumerated"]
    imports.sort()

    java_imports = ["lombok.Getter", "lombok.NoArgsConstructor", "lombok.Setter"]
    if "BigDecimal" in used:
        java_imports.append("java.math.BigDecimal")
    if "LocalDate" in used:
        java_imports.append("java.time.LocalDate")
    if "LocalDateTime" in used:
        java_imports.append("java.time.LocalDateTime")

    out = ["package com.torquebay.workshop.domain;", ""]
    for i in imports:
        out.append("import %s;" % i)
    out.append("")
    for i in java_imports:
        out.append("import %s;" % i)
    out.append("")
    out.append("/**")
    for line in doc.split("\n"):
        out.append(" * " + line)
    out.append(" */")
    out.append("@Entity")
    out.append('@Table(name = "%s")' % table)
    out.append("@Getter")
    out.append("@Setter")
    out.append("@NoArgsConstructor")
    out.append("public class %s {" % cls)
    out.append("")
    out.append("    @Id")
    out.append("    @GeneratedValue(strategy = GenerationType.IDENTITY)")
    out.append("    private Long id;")
    out.append("")
    for ftype, fname in fields:
        if ftype in ENUMS:
            out.append("    @Enumerated(EnumType.STRING)")
            out.append('    @Column(nullable = false)')
        out.append("    private %s %s%s;" % (ftype, fname, DEFAULTS.get(ftype, "")))
        out.append("")
    out.append("}")
    return "\n".join(out) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for cls, (table, doc, spec) in SPEC.items():
        (OUT / (cls + ".java")).write_text(render(cls, table, doc, spec), encoding="utf-8")
    print("generated %d entities into %s" % (len(SPEC), OUT))


if __name__ == "__main__":
    main()
