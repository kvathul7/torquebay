"""Generates the Spring Data JPA repository interfaces."""
import pathlib

OUT = pathlib.Path(__file__).resolve().parent.parent / "backend/src/main/java/com/torquebay/workshop/repo"

# entity -> (list of method/annotation lines, list of extra imports)
SPEC = {
"Setting": ([
    "Optional<Setting> findBySettingKey(String settingKey);",
], []),

"NumberSequence": ([
    "/** Pessimistic lock so two concurrent document saves can never claim the same number. */",
    "@Lock(LockModeType.PESSIMISTIC_WRITE)",
    '@Query("select s from NumberSequence s where s.seqKey = :key")',
    "Optional<NumberSequence> findAndLock(@Param(\"key\") String key);",
], ["jakarta.persistence.LockModeType", "org.springframework.data.jpa.repository.Lock"]),

"User": ([
    "Optional<User> findByUsername(String username);",
    "boolean existsByUsernameIgnoreCase(String username);",
    "List<User> findAllByOrderByUsernameAsc();",
], []),

"Customer": ([
    "Optional<Customer> findFirstByPhone(String phone);",
    "List<Customer> findAllByOrderByNameAsc();",
    "",
    '@Query("""',
    "        select c from Customer c",
    "        where lower(c.name) like lower(concat('%', :q, '%'))",
    "           or c.phone like concat('%', :q, '%')",
    "           or lower(coalesce(c.email, '')) like lower(concat('%', :q, '%'))",
    "        order by c.name asc",
    '        """)',
    "List<Customer> search(@Param(\"q\") String q);",
    "",
    "long countByCreatedAtBetween(LocalDateTime from, LocalDateTime to);",
], ["java.time.LocalDateTime"]),

"Vehicle": ([
    "List<Vehicle> findByCustomerIdOrderByIdDesc(Long customerId);",
    "Optional<Vehicle> findByRegistrationNoIgnoreCase(String registrationNo);",
    "boolean existsByRegistrationNoIgnoreCase(String registrationNo);",
    "",
    '@Query("""',
    "        select v from Vehicle v",
    "        where lower(v.registrationNo) like lower(concat('%', :q, '%'))",
    "           or lower(coalesce(v.brand, '')) like lower(concat('%', :q, '%'))",
    "           or lower(coalesce(v.model, '')) like lower(concat('%', :q, '%'))",
    "        order by v.id desc",
    '        """)',
    "List<Vehicle> search(@Param(\"q\") String q);",
], []),

"ServiceCatalogItem": ([
    "List<ServiceCatalogItem> findByActiveTrueOrderByCategoryAscNameAsc();",
    "List<ServiceCatalogItem> findAllByOrderByCategoryAscNameAsc();",
    "Optional<ServiceCatalogItem> findByNameIgnoreCase(String name);",
], []),

"Employee": ([
    "List<Employee> findByActiveTrueOrderByNameAsc();",
    "List<Employee> findAllByOrderByNameAsc();",
    "Optional<Employee> findByEmployeeCode(String employeeCode);",
], []),

"Supplier": ([
    "List<Supplier> findByActiveTrueOrderByNameAsc();",
    "List<Supplier> findAllByOrderByNameAsc();",
], []),

"Product": ([
    "Optional<Product> findBySkuIgnoreCase(String sku);",
    "boolean existsBySkuIgnoreCase(String sku);",
    "List<Product> findAllByOrderByNameAsc();",
    "List<Product> findBySupplierId(Long supplierId);",
    "",
    '@Query("""',
    "        select p from Product p",
    "        where p.active = true",
    "          and lower(concat(p.name, ' ', p.sku, ' ', coalesce(p.category, ''))) like lower(concat('%', :q, '%'))",
    "        order by p.name asc",
    '        """)',
    "List<Product> search(@Param(\"q\") String q);",
    "",
    "/** Items at or below their reorder level - drives the dashboard low stock alert. */",
    '@Query("select p from Product p where p.active = true and p.stockQuantity <= p.reorderLevel order by p.name asc")',
    "List<Product> findLowStock();",
    "",
    '@Query("select coalesce(sum(p.stockQuantity * p.purchasePrice), 0) from Product p where p.active = true")',
    "BigDecimal inventoryValuationAtCost();",
    "",
    '@Query("select coalesce(sum(p.stockQuantity * p.sellingPrice), 0) from Product p where p.active = true")',
    "BigDecimal inventoryValuationAtSelling();",
], ["java.math.BigDecimal"]),

"Booking": ([
    "List<Booking> findAllByOrderByIdDesc();",
    "List<Booking> findByPreferredDateOrderByPreferredSlotAsc(LocalDate date);",
    "List<Booking> findByStatusOrderByPreferredDateAsc(BookingStatus status);",
    "List<Booking> findByPreferredDateBetweenOrderByPreferredDateAsc(LocalDate from, LocalDate to);",
    "List<Booking> findByFollowUpDateLessThanEqualAndStatusNotInOrderByFollowUpDateAsc(",
    "        LocalDate upto, Collection<BookingStatus> excluded);",
    "long countByPreferredDateAndPreferredSlotAndStatusNotIn(",
    "        LocalDate date, String slot, Collection<BookingStatus> excluded);",
    "long countByPreferredDate(LocalDate date);",
], ["com.torquebay.workshop.domain.BookingStatus", "java.time.LocalDate", "java.util.Collection"]),

"JobCard": ([
    "Optional<JobCard> findByJobNumber(String jobNumber);",
    "List<JobCard> findAllByOrderByIdDesc();",
    "List<JobCard> findByCustomerIdOrderByIdDesc(Long customerId);",
    "List<JobCard> findByVehicleIdOrderByIdDesc(Long vehicleId);",
    "List<JobCard> findByStatusOrderByPromisedDateAsc(JobStatus status);",
    "List<JobCard> findByStatusInOrderByPromisedDateAsc(Collection<JobStatus> statuses);",
    "long countByStatus(JobStatus status);",
    "long countByStatusIn(Collection<JobStatus> statuses);",
    "long countByCreatedAtBetween(LocalDateTime from, LocalDateTime to);",
    "long countByDeliveredAtBetween(LocalDateTime from, LocalDateTime to);",
    "",
    "/** Past the promised date and still not delivered or cancelled. */",
    '@Query("""',
    "        select j from JobCard j",
    "        where j.promisedDate < :today",
    "          and j.status not in (com.torquebay.workshop.domain.JobStatus.DELIVERED,",
    "                               com.torquebay.workshop.domain.JobStatus.CANCELLED)",
    "        order by j.promisedDate asc",
    '        """)',
    "List<JobCard> findDelayed(@Param(\"today\") LocalDate today);",
    "",
    '@Query("""',
    "        select j from JobCard j",
    "        where lower(j.jobNumber) like lower(concat('%', :q, '%'))",
    "           or lower(coalesce(j.description, '')) like lower(concat('%', :q, '%'))",
    "        order by j.id desc",
    '        """)',
    "List<JobCard> search(@Param(\"q\") String q);",
    "",
    "/** Jobs assigned to one employee - the only jobs a STAFF user may see. */",
    '@Query("""',
    "        select j from JobCard j",
    "        where j.id in (select a.jobCardId from JobCardEmployee a where a.employeeId = :employeeId)",
    "        order by j.id desc",
    '        """)',
    "List<JobCard> findAssignedTo(@Param(\"employeeId\") Long employeeId);",
], ["com.torquebay.workshop.domain.JobStatus", "java.time.LocalDate", "java.time.LocalDateTime",
    "java.util.Collection"]),

"JobCardServiceLine": ([
    "List<JobCardServiceLine> findByJobCardIdOrderByIdAsc(Long jobCardId);",
    "void deleteByJobCardId(Long jobCardId);",
    "",
    '@Query("""',
    "        select l.description, count(l), coalesce(sum(l.lineTotal), 0)",
    "        from JobCardServiceLine l",
    "        group by l.description",
    "        order by count(l) desc",
    '        """)',
    "List<Object[]> popularityByDescription();",
], []),

"JobCardEmployee": ([
    "List<JobCardEmployee> findByJobCardIdOrderByIdAsc(Long jobCardId);",
    "List<JobCardEmployee> findByEmployeeId(Long employeeId);",
    "void deleteByJobCardId(Long jobCardId);",
    "boolean existsByJobCardIdAndEmployeeId(Long jobCardId, Long employeeId);",
], []),

"JobPhoto": ([
    "List<JobPhoto> findByJobCardIdOrderByIdAsc(Long jobCardId);",
    "List<JobPhoto> findByJobCardIdAndPhotoTypeOrderByIdAsc(Long jobCardId, PhotoType photoType);",
    "List<JobPhoto> findTop60ByPhotoTypeOrderByIdDesc(PhotoType photoType);",
], ["com.torquebay.workshop.domain.PhotoType"]),

"Quotation": ([
    "Optional<Quotation> findByQuotationNumber(String quotationNumber);",
    "List<Quotation> findAllByOrderByIdDesc();",
    "List<Quotation> findByCustomerIdOrderByIdDesc(Long customerId);",
    "List<Quotation> findByStatusOrderByIdDesc(QuotationStatus status);",
    "List<Quotation> findByStatusAndValidUntilLessThan(QuotationStatus status, LocalDate date);",
], ["com.torquebay.workshop.domain.QuotationStatus", "java.time.LocalDate"]),

"QuotationItem": ([
    "List<QuotationItem> findByQuotationIdOrderBySortOrderAscIdAsc(Long quotationId);",
    "void deleteByQuotationId(Long quotationId);",
], []),

"Invoice": ([
    "Optional<Invoice> findByInvoiceNumber(String invoiceNumber);",
    "List<Invoice> findAllByOrderByIdDesc();",
    "List<Invoice> findByCustomerIdOrderByIdDesc(Long customerId);",
    "List<Invoice> findByJobCardId(Long jobCardId);",
    "List<Invoice> findByInvoiceDateBetweenOrderByInvoiceDateAsc(LocalDate from, LocalDate to);",
    "List<Invoice> findByStatusInOrderByInvoiceDateAsc(Collection<InvoiceStatus> statuses);",
    "",
    '@Query("""',
    "        select coalesce(sum(i.total), 0) from Invoice i",
    "        where i.invoiceDate between :from and :to",
    "          and i.status <> com.torquebay.workshop.domain.InvoiceStatus.CANCELLED",
    '        """)',
    "BigDecimal revenueBetween(@Param(\"from\") LocalDate from, @Param(\"to\") LocalDate to);",
    "",
    '@Query("""',
    "        select coalesce(sum(i.costOfParts), 0) from Invoice i",
    "        where i.invoiceDate between :from and :to",
    "          and i.status <> com.torquebay.workshop.domain.InvoiceStatus.CANCELLED",
    '        """)',
    "BigDecimal partsCostBetween(@Param(\"from\") LocalDate from, @Param(\"to\") LocalDate to);",
    "",
    '@Query("""',
    "        select coalesce(sum(i.balanceDue), 0) from Invoice i",
    "        where i.status in (com.torquebay.workshop.domain.InvoiceStatus.UNPAID,",
    "                           com.torquebay.workshop.domain.InvoiceStatus.PARTIALLY_PAID)",
    '        """)',
    "BigDecimal totalOutstanding();",
    "",
    '@Query("""',
    "        select i from Invoice i",
    "        where lower(i.invoiceNumber) like lower(concat('%', :q, '%'))",
    "        order by i.id desc",
    '        """)',
    "List<Invoice> search(@Param(\"q\") String q);",
], ["com.torquebay.workshop.domain.InvoiceStatus", "java.math.BigDecimal", "java.time.LocalDate",
    "java.util.Collection"]),

"InvoiceItem": ([
    "List<InvoiceItem> findByInvoiceIdOrderBySortOrderAscIdAsc(Long invoiceId);",
    "void deleteByInvoiceId(Long invoiceId);",
], []),

"Payment": ([
    "Optional<Payment> findByReceiptNumber(String receiptNumber);",
    "List<Payment> findByInvoiceIdOrderByIdAsc(Long invoiceId);",
    "List<Payment> findByCustomerIdOrderByIdDesc(Long customerId);",
    "List<Payment> findByJobCardIdOrderByIdAsc(Long jobCardId);",
    "List<Payment> findByPaymentDateBetweenOrderByPaymentDateAsc(LocalDate from, LocalDate to);",
    "List<Payment> findTop50ByOrderByIdDesc();",
    "",
    '@Query("select coalesce(sum(p.amount), 0) from Payment p where p.paymentDate between :from and :to")',
    "BigDecimal collectedBetween(@Param(\"from\") LocalDate from, @Param(\"to\") LocalDate to);",
    "",
    '@Query("select coalesce(sum(p.amount), 0) from Payment p where p.invoiceId = :invoiceId")',
    "BigDecimal totalForInvoice(@Param(\"invoiceId\") Long invoiceId);",
    "",
    '@Query("""',
    "        select coalesce(sum(p.amount), 0) from Payment p",
    "        where p.customerId = :customerId and p.advance = true and p.invoiceId is null",
    '        """)',
    "BigDecimal unappliedAdvanceForCustomer(@Param(\"customerId\") Long customerId);",
    "",
    '@Query("select p.paymentMode, coalesce(sum(p.amount), 0) from Payment p '
        'where p.paymentDate between :from and :to group by p.paymentMode")',
    "List<Object[]> breakdownByMode(@Param(\"from\") LocalDate from, @Param(\"to\") LocalDate to);",
], ["java.math.BigDecimal", "java.time.LocalDate"]),

"Purchase": ([
    "Optional<Purchase> findByPurchaseNumber(String purchaseNumber);",
    "List<Purchase> findAllByOrderByIdDesc();",
    "List<Purchase> findBySupplierIdOrderByIdDesc(Long supplierId);",
    "List<Purchase> findByPurchaseDateBetweenOrderByPurchaseDateAsc(LocalDate from, LocalDate to);",
    "",
    '@Query("select coalesce(sum(p.balanceDue), 0) from Purchase p where p.supplierId = :supplierId")',
    "BigDecimal outstandingForSupplier(@Param(\"supplierId\") Long supplierId);",
    "",
    '@Query("select coalesce(sum(p.balanceDue), 0) from Purchase p")',
    "BigDecimal totalSupplierOutstanding();",
], ["java.math.BigDecimal", "java.time.LocalDate"]),

"PurchaseItem": ([
    "List<PurchaseItem> findByPurchaseIdOrderByIdAsc(Long purchaseId);",
    "void deleteByPurchaseId(Long purchaseId);",
], []),

"SupplierPayment": ([
    "List<SupplierPayment> findBySupplierIdOrderByIdDesc(Long supplierId);",
    "List<SupplierPayment> findByPurchaseIdOrderByIdAsc(Long purchaseId);",
], []),

"StockMovement": ([
    "List<StockMovement> findByProductIdOrderByIdDesc(Long productId);",
    "List<StockMovement> findByJobCardIdOrderByIdAsc(Long jobCardId);",
    "List<StockMovement> findTop100ByOrderByIdDesc();",
    "List<StockMovement> findByCreatedAtBetweenOrderByIdAsc(LocalDateTime from, LocalDateTime to);",
    "",
    "/** Cost of parts consumed on a job - the parts half of job profitability. */",
    '@Query("""',
    "        select coalesce(sum(m.quantity * m.unitCost), 0) from StockMovement m",
    "        where m.jobCardId = :jobCardId",
    "          and m.movementType = com.torquebay.workshop.domain.StockMovementType.CONSUMPTION",
    '        """)',
    "BigDecimal consumedCostForJob(@Param(\"jobCardId\") Long jobCardId);",
], ["java.math.BigDecimal", "java.time.LocalDateTime"]),

"Expense": ([
    "List<Expense> findAllByOrderByExpenseDateDescIdDesc();",
    "List<Expense> findByExpenseDateBetweenOrderByExpenseDateAsc(LocalDate from, LocalDate to);",
    "",
    '@Query("select coalesce(sum(e.amount), 0) from Expense e where e.expenseDate between :from and :to")',
    "BigDecimal totalBetween(@Param(\"from\") LocalDate from, @Param(\"to\") LocalDate to);",
    "",
    '@Query("select e.category, coalesce(sum(e.amount), 0) from Expense e '
        'where e.expenseDate between :from and :to group by e.category order by sum(e.amount) desc")',
    "List<Object[]> byCategoryBetween(@Param(\"from\") LocalDate from, @Param(\"to\") LocalDate to);",
], ["java.math.BigDecimal", "java.time.LocalDate"]),

"Attendance": ([
    "Optional<Attendance> findByEmployeeIdAndAttendanceDate(Long employeeId, LocalDate date);",
    "List<Attendance> findByAttendanceDateOrderByEmployeeIdAsc(LocalDate date);",
    "List<Attendance> findByEmployeeIdAndAttendanceDateBetweenOrderByAttendanceDateAsc(",
    "        Long employeeId, LocalDate from, LocalDate to);",
    "long countByEmployeeIdAndAttendanceDateBetweenAndStatus(",
    "        Long employeeId, LocalDate from, LocalDate to, AttendanceStatus status);",
], ["com.torquebay.workshop.domain.AttendanceStatus", "java.time.LocalDate"]),

"LeaveRequest": ([
    "List<LeaveRequest> findAllByOrderByIdDesc();",
    "List<LeaveRequest> findByEmployeeIdOrderByIdDesc(Long employeeId);",
    "List<LeaveRequest> findByStatusOrderByIdDesc(LeaveStatus status);",
], ["com.torquebay.workshop.domain.LeaveStatus"]),

"SalaryAdvance": ([
    "List<SalaryAdvance> findByEmployeeIdOrderByIdDesc(Long employeeId);",
    "List<SalaryAdvance> findByEmployeeIdAndAdvanceDateBetween(Long employeeId, LocalDate from, LocalDate to);",
    "",
    '@Query("""',
    "        select coalesce(sum(a.amount), 0) from SalaryAdvance a",
    "        where a.employeeId = :employeeId and a.settled = false",
    '        """)',
    "BigDecimal unsettledFor(@Param(\"employeeId\") Long employeeId);",
], ["java.math.BigDecimal", "java.time.LocalDate"]),

"Incentive": ([
    "List<Incentive> findByEmployeeIdOrderByIdDesc(Long employeeId);",
    "List<Incentive> findByEmployeeIdAndIncentiveDateBetween(Long employeeId, LocalDate from, LocalDate to);",
], ["java.time.LocalDate"]),

"MarketingTemplate": ([
    "List<MarketingTemplate> findAllByOrderByTemplateTypeAscNameAsc();",
    "List<MarketingTemplate> findByTemplateTypeOrderByNameAsc(TemplateType templateType);",
], ["com.torquebay.workshop.domain.TemplateType"]),

"ContentCalendarEntry": ([
    "List<ContentCalendarEntry> findByScheduledDateBetweenOrderByScheduledDateAsc(LocalDate from, LocalDate to);",
    "List<ContentCalendarEntry> findAllByOrderByScheduledDateDesc();",
], ["java.time.LocalDate"]),

"AuditLog": ([
    "List<AuditLog> findTop300ByOrderByIdDesc();",
    "List<AuditLog> findByCreatedAtBetweenOrderByIdDesc(LocalDateTime from, LocalDateTime to);",
], ["java.time.LocalDateTime"]),
}


def render(entity, lines, extra):
    needs_query = any("@Query" in l for l in lines)
    needs_param = any("@Param" in l for l in lines)
    needs_list = any("List<" in l for l in lines)
    needs_opt = any("Optional<" in l for l in lines)

    imports = set(extra)
    imports.add("com.torquebay.workshop.domain." + entity)
    imports.add("org.springframework.data.jpa.repository.JpaRepository")
    imports.add("org.springframework.stereotype.Repository")
    if needs_query:
        imports.add("org.springframework.data.jpa.repository.Query")
    if needs_param:
        imports.add("org.springframework.data.repository.query.Param")
    if needs_list:
        imports.add("java.util.List")
    if needs_opt:
        imports.add("java.util.Optional")

    out = ["package com.torquebay.workshop.repo;", ""]
    for i in sorted(imports):
        out.append("import %s;" % i)
    out += ["", "@Repository", "public interface %sRepository extends JpaRepository<%s, Long> {" % (entity, entity), ""]
    for l in lines:
        out.append(("    " + l) if l else "")
    out += ["}"]
    return "\n".join(out) + "\n"


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    for entity, (lines, extra) in SPEC.items():
        (OUT / (entity + "Repository.java")).write_text(render(entity, lines, extra), encoding="utf-8")
    print("generated %d repositories" % len(SPEC))


if __name__ == "__main__":
    main()
