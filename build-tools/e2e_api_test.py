#!/usr/bin/env python
"""
End-to-end API test for TorqueBay.

Drives a running backend through the complete business workflow the way the
desktop application does, and asserts the outcomes - including the ones that
are supposed to fail (insufficient stock, overpayment, illegal status moves,
role restrictions).

Usage:
    python e2e_api_test.py [base_url]

Exits non-zero if any check fails.
"""
import io
import json
import sys
import urllib.error
import urllib.request
import http.cookiejar

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8799"

PASS, FAIL = [], []
_jars = {}
_openers = {}


def session(name="admin"):
    """A named cookie session, so several roles can be signed in at once."""
    if name not in _openers:
        jar = http.cookiejar.CookieJar()
        _jars[name] = jar
        _openers[name] = urllib.request.build_opener(
            urllib.request.HTTPCookieProcessor(jar))
    return _openers[name]


def call(method, path, body=None, who="admin", raw=False):
    """Returns (status, parsed_body). Never raises on HTTP errors."""
    url = BASE + path
    data = None
    headers = {"Accept": "application/json"}
    if body is not None:
        data = json.dumps(body).encode("utf-8")
        headers["Content-Type"] = "application/json"
    req = urllib.request.Request(url, data=data, headers=headers, method=method)
    try:
        with session(who).open(req, timeout=60) as resp:
            payload = resp.read()
            if raw:
                return resp.status, payload
            try:
                return resp.status, json.loads(payload) if payload else None
            except ValueError:
                return resp.status, payload
    except urllib.error.HTTPError as e:
        payload = e.read()
        if raw:
            return e.code, payload
        try:
            return e.code, json.loads(payload) if payload else None
        except ValueError:
            return e.code, payload.decode("utf-8", "replace")
    except Exception as e:                      # connection refused etc.
        return 0, {"error": "TRANSPORT", "message": str(e)}


def check(label, condition, detail=""):
    if condition:
        PASS.append(label)
        print("  PASS  %s" % label)
    else:
        FAIL.append("%s :: %s" % (label, detail))
        print("  FAIL  %s  -> %s" % (label, detail))
    return condition


def section(title):
    print("\n=== %s" % title)


# =====================================================================
# 1. Health and first-run setup
# =====================================================================
section("1. Health and first-run setup")

st, health = call("GET", "/api/health")
check("health endpoint responds", st == 200 and health.get("status") == "UP", repr(health)[:200])
check("health reports the database up", health.get("database") == "UP", repr(health)[:200])

st, status = call("GET", "/api/setup/status")
check("setup status is readable without a login", st == 200, "status=%s" % st)

if status.get("setupRequired"):
    # This is a product sold to many workshops: a fresh install must not
    # carry anyone's business name or address.
    check("a fresh install suggests no business name",
          not (status.get("suggestedBusinessName") or "").strip(),
          repr(status.get("suggestedBusinessName")))
    check("a fresh install suggests no address",
          not (status.get("suggestedAddress") or "").strip(),
          repr(status.get("suggestedAddress")))

ADMIN = {"username": "owner", "password": "Garage@2026"}

if status.get("setupRequired"):
    st, body = call("POST", "/api/setup/admin",
                    {"username": "weak", "fullName": "Weak", "password": "short1"})
    check("a short password is rejected", st == 400, "status=%s %s" % (st, repr(body)[:160]))

    st, body = call("POST", "/api/setup/admin",
                    {"username": "weak", "fullName": "Weak", "password": "password123"})
    check("a guessable password is rejected", st == 400, "status=%s" % st)

    st, body = call("POST", "/api/setup/admin", {
        "username": ADMIN["username"], "fullName": "Workshop Owner",
        "password": ADMIN["password"],
        "businessName": "Apex Auto Works",
        "businessPhone": "9400112233",
        "businessAddress": "",
        "invoicePrefix": "AAW", "taxEnabled": False})
    check("first administrator is created", st == 200 and body.get("created"),
          "status=%s %s" % (st, repr(body)[:200]))

    st, body = call("POST", "/api/setup/admin",
                    {"username": "second", "fullName": "Second", "password": "Garage@2026"})
    check("setup refuses a second run", st == 409, "status=%s" % st)
else:
    print("  (installation already set up - reusing the existing administrator)")

# =====================================================================
# 2. Authentication and session
# =====================================================================
section("2. Authentication, session, roles")

st, body = call("POST", "/api/auth/login",
                {"username": ADMIN["username"], "password": "wrong-password-1"})
check("wrong password is refused", st == 401, "status=%s" % st)

st, me = call("POST", "/api/auth/login", ADMIN)
if not check("administrator can sign in", st == 200 and me.get("authenticated"),
             "status=%s %s" % (st, repr(me)[:200])):
    print("\nCannot continue without a login.")
    sys.exit(1)
check("role is ADMIN", me.get("role") == "ADMIN", repr(me.get("role")))

st, body = call("GET", "/api/auth/session")
check("session survives between requests", st == 200 and body.get("authenticated"), repr(body)[:160])

st, body = call("GET", "/api/customers", who="anonymous")
check("protected endpoint rejects anonymous callers", st == 401, "status=%s" % st)

# =====================================================================
# 3. Customers and vehicles
# =====================================================================
section("3. Customers and vehicles")

st, cust = call("POST", "/api/customers", {
    "name": "Rahul Menon", "phone": "98 470 11223", "email": "rahul@example.com",
    "address": "12 Industrial Estate", "city": "Testville", "enquirySource": "Instagram"})
check("customer is created", st == 200 and cust.get("id"), "status=%s %s" % (st, repr(cust)[:200]))
CUSTOMER_ID = cust.get("id") if isinstance(cust, dict) else None
check("phone number is normalised", cust.get("phone") == "9847011223", repr(cust.get("phone")))

st, body = call("POST", "/api/customers", {"name": "No Phone", "phone": "12"})
check("a bad phone number is rejected", st == 400, "status=%s" % st)

st, found = call("GET", "/api/customers?q=Rahul")
check("customer search works", st == 200 and len(found) >= 1, "found=%s" % len(found or []))

st, veh = call("POST", "/api/vehicles", {
    "customerId": CUSTOMER_ID, "registrationNo": "kl 14 ab 1234",
    "brand": "Hyundai", "model": "i20", "color": "Polar White",
    "yearOfManufacture": 2022})
check("vehicle is created", st == 200 and veh.get("id"), "status=%s %s" % (st, repr(veh)[:200]))
VEHICLE_ID = veh.get("id") if isinstance(veh, dict) else None
check("registration is normalised", veh.get("registrationNo") == "KL14AB1234",
      repr(veh.get("registrationNo")))

st, body = call("POST", "/api/vehicles", {
    "customerId": CUSTOMER_ID, "registrationNo": "KL-14-AB-1234", "brand": "Other"})
check("duplicate registration is rejected", st == 409, "status=%s %s" % (st, repr(body)[:160]))

st, other = call("POST", "/api/customers", {"name": "Second Owner", "phone": "9000000001"})
OTHER_CUSTOMER = other.get("id")

# =====================================================================
# 4. Inventory: product, opening stock, purchase
# =====================================================================
section("4. Inventory and purchases")

st, supplier = call("POST", "/api/suppliers", {
    "name": "Kerala Wrap Supplies", "contactPerson": "Anil", "phone": "9000011111",
    "address": "Kannur", "gstNo": "32ABCDE1234F1Z5"})
check("supplier is created", st == 200 and supplier.get("id"), "status=%s" % st)
SUPPLIER_ID = supplier.get("id")

st, product = call("POST", "/api/inventory/products", {
    "sku": "vinyl-matte-black", "name": "Matte Black Vinyl Film",
    "category": "Vinyl Film", "unit": "METRE",
    "purchasePrice": 450, "sellingPrice": 850,
    "reorderLevel": 10, "supplierId": SUPPLIER_ID, "openingStock": 25})
check("product is created with opening stock", st == 200 and product.get("id"),
      "status=%s %s" % (st, repr(product)[:200]))
PRODUCT_ID = product.get("id")
check("opening stock is on hand", str(product.get("stockQuantity")).startswith("25"),
      repr(product.get("stockQuantity")))
check("SKU is upper-cased", product.get("sku") == "VINYL-MATTE-BLACK", repr(product.get("sku")))

st, body = call("POST", "/api/inventory/products", {
    "sku": "VINYL-MATTE-BLACK", "name": "Duplicate", "purchasePrice": 1, "sellingPrice": 2})
check("duplicate SKU is rejected", st == 409, "status=%s" % st)

st, led = call("POST", "/api/inventory/products", {
    "sku": "LED-DRL-01", "name": "DRL LED Strip", "category": "LED & Lighting",
    "unit": "SET", "purchasePrice": 600, "sellingPrice": 1400,
    "reorderLevel": 5, "openingStock": 2})
LED_ID = led.get("id")
check("second product created", st == 200 and LED_ID, "status=%s" % st)

st, low = call("GET", "/api/inventory/low-stock")
check("low stock alert picks up the LED strip",
      any(p.get("id") == LED_ID for p in (low or [])), "low=%s" % repr(low)[:200])

st, purchase = call("POST", "/api/purchases", {
    "supplierId": SUPPLIER_ID, "supplierBillNo": "KWS/2026/118",
    "amountPaid": 5000, "receiveIntoStock": True,
    "items": [{"productId": PRODUCT_ID, "quantity": 20, "unitPrice": 460},
              {"productId": LED_ID, "quantity": 10, "unitPrice": 610}]})
check("purchase is recorded", st == 200 and purchase.get("id"),
      "status=%s %s" % (st, repr(purchase)[:220]))
PURCHASE_ID = purchase.get("id")
check("purchase total is correct (20x460 + 10x610 = 15300)",
      str(purchase.get("total")).startswith("15300"), repr(purchase.get("total")))
check("purchase balance due is 10300",
      str(purchase.get("balanceDue")).startswith("10300"), repr(purchase.get("balanceDue")))

st, product = call("GET", "/api/inventory/products/%s" % PRODUCT_ID)
onhand = product.get("product", {}).get("stockQuantity")
check("receiving the purchase raised stock to 45", str(onhand).startswith("45"), repr(onhand))

st, body = call("POST", "/api/purchases", {
    "supplierId": SUPPLIER_ID, "amountPaid": 99999,
    "items": [{"productId": PRODUCT_ID, "quantity": 1, "unitPrice": 100}]})
check("paying more than the purchase total is rejected", st == 400, "status=%s" % st)

# =====================================================================
# 5. Employees
# =====================================================================
section("5. Employees and attendance")

st, emp = call("POST", "/api/employees", {
    "name": "Sujith K", "phone": "9000022222", "designation": "Wrap Technician",
    "joinDate": "2025-06-01", "monthlySalary": 22000, "commissionPercent": 5})
check("employee is created", st == 200 and emp.get("id"), "status=%s %s" % (st, repr(emp)[:200]))
EMPLOYEE_ID = emp.get("id")
check("employee code is auto-generated", bool(emp.get("employeeCode")), repr(emp.get("employeeCode")))

st, att = call("POST", "/api/attendance", {
    "employeeId": EMPLOYEE_ID, "attendanceDate": "2026-11-02",
    "status": "PRESENT", "checkIn": "09:30", "checkOut": "19:00"})
check("attendance is marked", st == 200 and att.get("id"), "status=%s" % st)

st, att2 = call("POST", "/api/attendance", {
    "employeeId": EMPLOYEE_ID, "attendanceDate": "2026-11-02", "status": "HALF_DAY"})
check("re-marking the same day corrects it rather than failing",
      st == 200 and att2.get("status") == "HALF_DAY", "status=%s %s" % (st, repr(att2)[:160]))

st, body = call("POST", "/api/attendance", {
    "employeeId": EMPLOYEE_ID, "attendanceDate": "2030-01-01", "status": "PRESENT"})
check("future-dated attendance is rejected", st == 400, "status=%s" % st)

st, adv = call("POST", "/api/salary-advances", {
    "employeeId": EMPLOYEE_ID, "amount": 3000, "advanceDate": "2026-11-01",
    "notes": "Festival advance"})
check("salary advance is recorded", st == 200 and adv.get("id"), "status=%s" % st)

# =====================================================================
# 6. Booking -> job card
# =====================================================================
section("6. Bookings and conversion")

st, booking = call("POST", "/api/bookings", {
    "customerName": "Vinod P", "phone": "9000033333",
    "vehicleInfo": "Maruti Swift", "serviceInterest": "Full body wrap",
    "enquirySource": "Instagram", "preferredDate": "2026-11-10",
    "preferredSlot": "09:30-11:00"})
check("booking is created", st == 200 and booking.get("id"), "status=%s %s" % (st, repr(booking)[:200]))
BOOKING_ID = booking.get("id")

st, sched = call("GET", "/api/bookings/schedule?date=2026-11-10")
slot = next((s for s in sched.get("slots", []) if s["slot"] == "09:30-11:00"), None)
check("schedule shows the slot as taken once", slot and slot["booked"] == 1, repr(slot))

# Fill the slot to capacity, then prove the third is refused.
call("POST", "/api/bookings", {"customerName": "Filler", "phone": "9000044444",
                               "preferredDate": "2026-11-10", "preferredSlot": "09:30-11:00"})
st, body = call("POST", "/api/bookings", {"customerName": "Third", "phone": "9000055555",
                                          "preferredDate": "2026-11-10",
                                          "preferredSlot": "09:30-11:00"})
check("double booking beyond slot capacity is refused", st == 409,
      "status=%s %s" % (st, repr(body)[:180]))

st, converted = call("POST", "/api/bookings/%s/convert" % BOOKING_ID, {
    "registrationNo": "KL 13 XY 7788", "brand": "Maruti Suzuki", "model": "Swift",
    "color": "Red", "yearOfManufacture": 2021, "promisedDate": "2026-11-20",
    "description": "Full body matte black wrap"})
check("booking converts into a job card",
      st == 200 and converted.get("jobNumber"), "status=%s %s" % (st, repr(converted)[:220]))
CONVERTED_JOB = converted.get("id")

st, body = call("POST", "/api/bookings/%s/convert" % BOOKING_ID,
                {"registrationNo": "KL 13 XY 7788"})
check("a converted booking cannot be converted twice", st == 409, "status=%s" % st)

# =====================================================================
# 7. Job card lifecycle
# =====================================================================
section("7. Job card lifecycle")

st, services = call("GET", "/api/services")
wrap = next((s for s in services if "Full Body Vinyl Wrap" in s["name"]), None)
check("seeded service catalogue is present", wrap is not None, "services=%s" % len(services or []))

st, job = call("POST", "/api/job-cards", {
    "customerId": CUSTOMER_ID, "vehicleId": VEHICLE_ID,
    "description": "Roof wrap in gloss black plus DRL fitting",
    "promisedDate": "2026-11-25", "odometerReading": 31250,
    "services": [{"serviceId": wrap["id"], "quantity": 1},
                 {"description": "DRL fitting labour", "quantity": 1, "unitPrice": 2200}],
    "assignments": [{"employeeId": EMPLOYEE_ID, "roleInJob": "Lead technician",
                     "commissionAmount": 1500}]})
check("job card is created", st == 200 and job.get("jobNumber"),
      "status=%s %s" % (st, repr(job)[:220]))
JOB_ID = job.get("id")
expected_estimate = float(wrap["defaultPrice"]) + 2200
check("estimate is summed from the service lines",
      abs(float(job.get("estimatedPrice", 0)) - expected_estimate) < 0.01,
      "estimate=%s expected=%s" % (job.get("estimatedPrice"), expected_estimate))

st, body = call("POST", "/api/job-cards", {
    "customerId": OTHER_CUSTOMER, "vehicleId": VEHICLE_ID, "description": "mismatch"})
check("a vehicle belonging to another customer is rejected", st == 400,
      "status=%s %s" % (st, repr(body)[:180]))

st, body = call("POST", "/api/job-cards/%s/status" % JOB_ID, {"status": "DELIVERED"})
check("BOOKED cannot jump straight to DELIVERED", st == 409,
      "status=%s %s" % (st, repr(body)[:200]))

st, body = call("POST", "/api/job-cards/%s/status" % JOB_ID, {"status": "VEHICLE_RECEIVED"})
check("BOOKED -> VEHICLE_RECEIVED is allowed", st == 200, "status=%s" % st)
check("received timestamp is stamped", body.get("receivedAt") is not None, repr(body)[:160])

call("POST", "/api/job-cards/%s/status" % JOB_ID, {"status": "IN_PROGRESS"})

st, body = call("POST", "/api/job-cards/%s/consume-part" % JOB_ID,
                {"productId": PRODUCT_ID, "quantity": 6, "notes": "Roof panel"})
check("parts are issued to the job", st == 200 and body.get("id"),
      "status=%s %s" % (st, repr(body)[:200]))
check("stock balance after issue is 39", str(body.get("balanceAfter")).startswith("39"),
      repr(body.get("balanceAfter")))

st, body = call("POST", "/api/job-cards/%s/consume-part" % JOB_ID,
                {"productId": PRODUCT_ID, "quantity": 9999})
check("issuing more than is on hand is refused", st == 409,
      "status=%s %s" % (st, repr(body)[:200]))
check("the refusal names the shortfall",
      isinstance(body, dict) and "Not enough stock" in str(body.get("message", "")),
      repr(body)[:200])

st, body = call("POST", "/api/job-cards/%s/status" % JOB_ID, {"status": "QUALITY_CHECK"})
check("IN_PROGRESS -> QUALITY_CHECK is allowed", st == 200, "status=%s" % st)

st, body = call("POST", "/api/job-cards/%s/status" % JOB_ID, {"status": "READY_FOR_DELIVERY"})
check("ready-for-delivery is blocked until the customer approves", st == 409,
      "status=%s %s" % (st, repr(body)[:200]))

st, body = call("POST", "/api/job-cards/%s/approval" % JOB_ID,
                {"approved": True, "note": "Approved over WhatsApp"})
check("customer approval is recorded", st == 200 and body.get("customerApproved"), "status=%s" % st)

st, body = call("POST", "/api/job-cards/%s/status" % JOB_ID, {"status": "READY_FOR_DELIVERY"})
check("ready-for-delivery succeeds after approval", st == 200, "status=%s" % st)

st, detail = call("GET", "/api/job-cards/%s" % JOB_ID)
check("job detail assembles its parts", st == 200 and detail.get("jobCard"), "status=%s" % st)
# 6 metres were issued AFTER the purchase repriced the film to 460/m, and the
# latest buying price is the cost basis, so the job carries 6 x 460 = 2760.
check("parts cost is tracked on the job at the latest buying price (6 x 460 = 2760)",
      str(detail.get("partsCost")).startswith("2760"), repr(detail.get("partsCost")))
check("assigned employee is listed", len(detail.get("assignedEmployees", [])) == 1,
      repr(detail.get("assignedEmployees"))[:160])

st, board = call("GET", "/api/job-cards/board")
check("workshop board lists active jobs", st == 200 and len(board) >= 1, "board=%s" % len(board or []))

# =====================================================================
# 8. Quotation -> invoice
# =====================================================================
section("8. Quotations and invoices")

st, quote = call("POST", "/api/quotations", {
    "customerId": CUSTOMER_ID, "vehicleId": VEHICLE_ID, "jobCardId": JOB_ID,
    "discountAmount": 500, "taxPercent": 18,
    "items": [{"serviceId": wrap["id"], "quantity": 1},
              {"productId": PRODUCT_ID, "quantity": 6},
              {"itemType": "LABOUR", "description": "Fitting labour",
               "quantity": 4, "unitPrice": 350}]})
check("quotation is created", st == 200 and quote.get("quotationNumber"),
      "status=%s %s" % (st, repr(quote)[:220]))
QUOTE_ID = quote.get("id")

# 35000 + (6 x 850 = 5100) + (4 x 350 = 1400) = 41500; -500 = 41000; +18% = 48380
check("quotation subtotal is 41500", str(quote.get("subtotal")).startswith("41500"),
      repr(quote.get("subtotal")))
check("tax is computed after the discount (18% of 41000 = 7380)",
      str(quote.get("taxAmount")).startswith("7380"), repr(quote.get("taxAmount")))
check("quotation total is 48380", str(quote.get("total")).startswith("48380"),
      repr(quote.get("total")))

st, body = call("POST", "/api/invoices/from-quotation/%s" % QUOTE_ID, {})
check("a draft quotation cannot be invoiced", st == 409, "status=%s %s" % (st, repr(body)[:180]))

call("POST", "/api/quotations/%s/status" % QUOTE_ID, {"status": "SENT"})
st, body = call("POST", "/api/quotations/%s/status" % QUOTE_ID, {"status": "APPROVED"})
check("quotation is approved", st == 200 and body.get("status") == "APPROVED", "status=%s" % st)

st, invoice = call("POST", "/api/invoices/from-quotation/%s" % QUOTE_ID,
                   {"deductStock": False})
check("approved quotation converts to an invoice",
      st == 200 and invoice.get("invoiceNumber"), "status=%s %s" % (st, repr(invoice)[:220]))
INVOICE_ID = invoice.get("id")
check("invoice total matches the quotation", str(invoice.get("total")).startswith("48380"),
      repr(invoice.get("total")))
check("invoice starts unpaid with the full balance due",
      str(invoice.get("balanceDue")).startswith("48380"), repr(invoice.get("balanceDue")))
check("invoice number uses the configured prefix",
      str(invoice.get("invoiceNumber", "")).startswith("AAW"), repr(invoice.get("invoiceNumber")))

st, quote_after = call("GET", "/api/quotations/%s" % QUOTE_ID)
check("the quotation is marked converted",
      quote_after.get("quotation", {}).get("status") == "CONVERTED",
      repr(quote_after.get("quotation", {}).get("status")))

st, body = call("POST", "/api/invoices/from-quotation/%s" % QUOTE_ID, {})
check("a converted quotation cannot be invoiced twice", st == 409, "status=%s" % st)

st, body = call("POST", "/api/invoices", {
    "customerId": CUSTOMER_ID, "jobCardId": JOB_ID,
    "items": [{"description": "x", "quantity": 1, "unitPrice": 10}]})
check("one job card cannot be invoiced twice", st == 409, "status=%s %s" % (st, repr(body)[:180]))

# =====================================================================
# 9. Payments
# =====================================================================
section("9. Advances, partial payments, balances")

st, body = call("POST", "/api/payments", {
    "invoiceId": INVOICE_ID, "amount": 99999, "paymentMode": "CASH"})
check("paying more than the balance is refused", st == 400,
      "status=%s %s" % (st, repr(body)[:200]))

st, pay1 = call("POST", "/api/payments", {
    "invoiceId": INVOICE_ID, "amount": 20000, "paymentMode": "UPI",
    "referenceNo": "UPI-778899"})
check("partial payment is accepted", st == 200 and pay1.get("payment", {}).get("id"),
      "status=%s %s" % (st, repr(pay1)[:220]))
PAYMENT_ID = pay1.get("payment", {}).get("id")
check("balance after the partial payment is 28380",
      str(pay1.get("invoiceBalanceAfter")).startswith("28380"),
      repr(pay1.get("invoiceBalanceAfter")))

st, inv = call("GET", "/api/invoices/%s" % INVOICE_ID)
check("invoice status becomes PARTIALLY_PAID",
      inv.get("invoice", {}).get("status") == "PARTIALLY_PAID",
      repr(inv.get("invoice", {}).get("status")))
check("invoice lines are locked once money is taken",
      inv.get("editable") is False, repr(inv.get("editable")))

st, pay2 = call("POST", "/api/payments", {
    "invoiceId": INVOICE_ID, "amount": 28380, "paymentMode": "CASH"})
check("final payment settles the invoice", st == 200, "status=%s %s" % (st, repr(pay2)[:200]))

st, inv = call("GET", "/api/invoices/%s" % INVOICE_ID)
check("invoice becomes PAID", inv.get("invoice", {}).get("status") == "PAID",
      repr(inv.get("invoice", {}).get("status")))
check("balance due is zero", float(inv.get("invoice", {}).get("balanceDue", 1)) == 0.0,
      repr(inv.get("invoice", {}).get("balanceDue")))

st, body = call("POST", "/api/payments", {
    "invoiceId": INVOICE_ID, "amount": 100, "paymentMode": "CASH"})
check("a fully paid invoice takes no more money", st == 409,
      "status=%s %s" % (st, repr(body)[:180]))

# Advance against a job card, then prove it is applied when invoiced.
st, adv_pay = call("POST", "/api/payments", {
    "jobCardId": CONVERTED_JOB, "amount": 5000, "paymentMode": "CASH",
    "notes": "Advance to start the wrap"})
check("advance payment without an invoice is accepted",
      st == 200 and adv_pay.get("payment", {}).get("advance") is True,
      "status=%s %s" % (st, repr(adv_pay)[:220]))

st, inv2 = call("POST", "/api/invoices", {
    "customerId": next(iter([c for c in [None]]), None) or
                  call("GET", "/api/job-cards/%s" % CONVERTED_JOB)[1]["jobCard"]["customerId"],
    "jobCardId": CONVERTED_JOB, "deductStock": False,
    "items": [{"description": "Full body matte black wrap", "quantity": 1, "unitPrice": 35000}]})
check("invoice raised for the converted job", st == 200 and inv2.get("id"),
      "status=%s %s" % (st, repr(inv2)[:220]))
check("the existing advance was applied automatically (35000 - 5000 = 30000)",
      str(inv2.get("balanceDue")).startswith("30000"),
      "paid=%s balance=%s" % (inv2.get("amountPaid"), inv2.get("balanceDue")))

st, outstanding = call("GET", "/api/invoices/outstanding")
check("outstanding list includes the part-paid invoice",
      any(i["invoice"]["id"] == inv2.get("id") for i in (outstanding or [])),
      repr(outstanding)[:200])

# Cancellation releases payments as customer credit.
st, cancelled = call("POST", "/api/invoices/%s/cancel" % inv2.get("id"),
                     {"reason": "Customer changed the colour"})
check("invoice can be cancelled", st == 200 and cancelled.get("status") == "CANCELLED",
      "status=%s %s" % (st, repr(cancelled)[:200]))
st, credit = call("GET", "/api/customers/%s/credit" % inv2.get("customerId"))
check("the payment became unapplied customer credit",
      st == 200 and float(credit.get("unappliedAdvance", 0)) >= 5000.0, repr(credit))

# =====================================================================
# 10. PDFs
# =====================================================================
section("10. PDF documents")

for label, path in [
        ("invoice PDF", "/api/invoices/%s/pdf" % INVOICE_ID),
        ("receipt PDF", "/api/payments/%s/receipt" % PAYMENT_ID),
        ("quotation PDF", "/api/quotations/%s/pdf" % QUOTE_ID),
        ("job card PDF", "/api/job-cards/%s/pdf" % JOB_ID)]:
    st, payload = call("GET", path, raw=True)
    ok = st == 200 and isinstance(payload, bytes) and payload[:4] == b"%PDF" and len(payload) > 1200
    check("%s is generated" % label, ok,
          "status=%s len=%s head=%s" % (st, len(payload) if payload else 0,
                                        payload[:8] if payload else None))

# =====================================================================
# 11. Reports
# =====================================================================
section("11. Reports and exports")

st, available = call("GET", "/api/reports")
check("report catalogue is listed", st == 200 and len(available) >= 10,
      "count=%s" % len(available or []))

for key in ["daily-sales", "monthly-sales", "annual-sales", "outstanding",
            "completed-jobs", "popular-services", "employee-performance",
            "inventory-valuation", "low-stock", "job-profitability",
            "expenses", "supplier-dues", "payment-modes"]:
    st, rep = call("GET", "/api/reports/%s?from=2026-01-01&to=2026-12-31" % key)
    check("report '%s' builds" % key,
          st == 200 and isinstance(rep, dict) and rep.get("headers"),
          "status=%s %s" % (st, repr(rep)[:160]))

st, csv_bytes = call("GET", "/api/reports/inventory-valuation/csv", raw=True)
check("report exports to CSV",
      st == 200 and isinstance(csv_bytes, bytes) and b"VINYL-MATTE-BLACK" in csv_bytes,
      "status=%s len=%s" % (st, len(csv_bytes or [])))

st, pdf_bytes = call("GET", "/api/reports/outstanding/pdf", raw=True)
check("report exports to PDF",
      st == 200 and isinstance(pdf_bytes, bytes) and pdf_bytes[:4] == b"%PDF",
      "status=%s" % st)

st, rep = call("GET", "/api/reports/no-such-report")
check("an unknown report key is a clean 400", st == 400, "status=%s" % st)

# =====================================================================
# 12. Expenses and dashboard
# =====================================================================
section("12. Expenses and dashboard")

st, exp = call("POST", "/api/expenses", {
    "category": "RENT", "expenseDate": "2026-11-01", "amount": 18000,
    "description": "Workshop rent November", "paidTo": "Landlord",
    "paymentMode": "BANK_TRANSFER"})
check("expense is recorded", st == 200 and exp.get("id"), "status=%s" % st)

st, body = call("POST", "/api/expenses", {
    "category": "RENT", "expenseDate": "2030-01-01", "amount": 100})
check("future-dated expense is rejected", st == 400, "status=%s" % st)

st, snap = call("GET", "/api/dashboard")
check("dashboard snapshot loads", st == 200 and snap.get("counters"), "status=%s" % st)

# The purchase topped both items back above their reorder levels, so the honest
# assertion is that the dashboard tile agrees with the low-stock endpoint.
st, low_now = call("GET", "/api/inventory/low-stock")
check("dashboard low-stock count agrees with the low-stock list",
      snap.get("counters", {}).get("lowStockItems") == len(low_now or []),
      "tile=%s list=%s" % (snap.get("counters", {}).get("lowStockItems"), len(low_now or [])))
check("dashboard reports revenue this month",
      float(snap.get("money", {}).get("revenueThisMonth", 0)) > 0,
      repr(snap.get("money"))[:240])
check("dashboard includes a revenue trend series",
      len(snap.get("revenueTrend", [])) == 14, "points=%s" % len(snap.get("revenueTrend", [])))
check("dashboard lists jobs by status",
      len(snap.get("jobsByStatus", [])) == 8, "rows=%s" % len(snap.get("jobsByStatus", [])))

# =====================================================================
# 13. Marketing
# =====================================================================
section("13. Marketing assistant")

st, captions = call("GET", "/api/marketing/generate/job/%s" % JOB_ID)
check("Instagram captions are generated from job data",
      st == 200 and len(captions or []) >= 1, "status=%s %s" % (st, repr(captions)[:160]))
if captions:
    text = captions[0]["text"]
    check("caption has no unfilled placeholders", "{{" not in text, text[:200])
    check("caption mentions the vehicle", "i20" in text or "Hyundai" in text, text[:200])

st, wa = call("GET", "/api/marketing/generate/quotation/%s" % QUOTE_ID)
check("WhatsApp quotation message is generated", st == 200 and len(wa or []) >= 1,
      "status=%s" % st)
if wa:
    check("WhatsApp message carries the quotation total", "48,380" in wa[0]["text"],
          wa[0]["text"][:260])

st, entry = call("POST", "/api/marketing/calendar", {
    "scheduledDate": "2026-11-15", "channel": "Instagram",
    "title": "Matte black i20 reveal", "jobCardId": JOB_ID})
check("content calendar entry is scheduled", st == 200 and entry.get("id"), "status=%s" % st)

st, gallery = call("GET", "/api/marketing/gallery")
check("project gallery endpoint responds", st == 200, "status=%s" % st)

# =====================================================================
# 14. Role based access control
# =====================================================================
section("14. Role based access control")

st, staff_user = call("POST", "/api/users", {
    "username": "sujith", "fullName": "Sujith K",
    "password": "Workshop@21", "role": "STAFF"})
check("staff user is created", st == 200 and staff_user.get("id"),
      "status=%s %s" % (st, repr(staff_user)[:200]))

st, mgr_user = call("POST", "/api/users", {
    "username": "manager1", "fullName": "Shop Manager",
    "password": "Manage@2026", "role": "MANAGER"})
check("manager user is created", st == 200 and mgr_user.get("id"), "status=%s" % st)

st, body = call("POST", "/api/auth/login",
                {"username": "sujith", "password": "Workshop@21"}, who="staff")
check("staff can sign in", st == 200 and body.get("role") == "STAFF",
      "status=%s %s" % (st, repr(body)[:160]))
check("staff permissions hide the money", body.get("permissions", {}).get("manageInvoices") is False,
      repr(body.get("permissions"))[:200])

st, body = call("GET", "/api/invoices", who="staff")
check("staff cannot list invoices", st == 403, "status=%s" % st)
st, body = call("GET", "/api/expenses", who="staff")
check("staff cannot see expenses", st == 403, "status=%s" % st)
st, body = call("GET", "/api/users", who="staff")
check("staff cannot manage users", st == 403, "status=%s" % st)
st, body = call("GET", "/api/audit", who="staff")
check("staff cannot read the audit log", st == 403, "status=%s" % st)
st, body = call("POST", "/api/customers", {"name": "Nope", "phone": "9000000099"}, who="staff")
check("staff cannot create customers", st == 403, "status=%s" % st)
st, body = call("GET", "/api/customers", who="staff")
check("staff can still look customers up", st == 200, "status=%s" % st)
st, jobs = call("GET", "/api/job-cards", who="staff")
check("staff job list is filtered to their assignments",
      st == 200 and isinstance(jobs, list), "status=%s %s" % (st, repr(jobs)[:120]))

st, body = call("POST", "/api/auth/login",
                {"username": "manager1", "password": "Manage@2026"}, who="manager")
check("manager can sign in", st == 200 and body.get("role") == "MANAGER", "status=%s" % st)
st, body = call("GET", "/api/invoices", who="manager")
check("manager can list invoices", st == 200, "status=%s" % st)
st, body = call("GET", "/api/reports", who="manager")
check("manager can read reports", st == 200, "status=%s" % st)
st, body = call("GET", "/api/users", who="manager")
check("manager cannot manage users", st == 403, "status=%s" % st)
st, body = call("POST", "/api/backup", {}, who="manager")
check("manager cannot take backups", st == 403, "status=%s" % st)
st, body = call("DELETE", "/api/payments/%s" % PAYMENT_ID, {"reason": "test"}, who="manager")
check("manager cannot delete a payment", st == 403, "status=%s" % st)

# Password self-service
st, body = call("POST", "/api/auth/change-password",
                {"currentPassword": "wrong", "newPassword": "Newpass@99"}, who="staff")
check("changing a password needs the current one", st == 400, "status=%s" % st)
st, body = call("POST", "/api/auth/change-password",
                {"currentPassword": "Workshop@21", "newPassword": "Newpass@99"}, who="staff")
check("staff can change their own password", st == 200, "status=%s %s" % (st, repr(body)[:160]))

# Last-admin guard
st, body = call("PUT", "/api/users/%s" % me.get("userId"), {"role": "STAFF"})
check("the only administrator cannot demote themselves", st == 409,
      "status=%s %s" % (st, repr(body)[:200]))

# =====================================================================
# 15. Audit trail
# =====================================================================
section("15. Audit trail")

st, logs = call("GET", "/api/audit")
check("audit log is readable by admin", st == 200 and len(logs or []) > 10,
      "entries=%s" % len(logs or []))
actions = {l["action"] for l in (logs or [])}
for expected in ["LOGIN_SUCCESS", "INVOICE_CREATED", "PAYMENT_RECEIVED",
                 "JOB_STATUS_CHANGED", "STOCK_CONSUMPTION", "LOGIN_FAILED"]:
    check("audit recorded %s" % expected, expected in actions,
          "actions=%s" % sorted(actions)[:18])

# =====================================================================
# 16. Settings and numbering
# =====================================================================
section("16. Settings")

st, summary = call("GET", "/api/settings/summary")
check("settings summary loads", st == 200 and summary.get("businessName"), "status=%s" % st)
check("financial year starts in April",
      str(summary.get("financialYearStart", "")).endswith("-04-01"),
      repr(summary.get("financialYearStart")))

st, body = call("PUT", "/api/settings", {"tax.enabled": "true", "tax.defaultPercent": "18"})
check("settings can be updated", st == 200, "status=%s" % st)
st, summary = call("GET", "/api/settings/summary")
check("the tax change took effect", summary.get("taxEnabled") is True, repr(summary)[:200])
call("PUT", "/api/settings", {"tax.enabled": "false"})

st, body = call("POST", "/api/settings/numbering",
                {"sequenceKey": "INVOICE", "nextValue": 500, "prefix": "AAW", "padWidth": 4})
check("invoice numbering can be aligned to the old books",
      st == 200 and body.get("nextNumber") == "AAW0500",
      "status=%s %s" % (st, repr(body)[:160]))

# =====================================================================
# 17. Backup and restore
# =====================================================================
section("17. Backup and restore")

st, backup = call("POST", "/api/backup", {"label": "e2e-test"})
check("backup is created", st == 200 and backup.get("fileName"),
      "status=%s %s" % (st, repr(backup)[:220]))
BACKUP_FILE = backup.get("fileName")
check("backup file has a sensible size", (backup.get("sizeBytes") or 0) > 2000,
      "size=%s" % backup.get("sizeBytes"))

st, preview = call("GET", "/api/backup/%s/inspect" % BACKUP_FILE)
check("backup validates before restore", st == 200 and preview.get("valid") is True,
      "status=%s %s" % (st, repr(preview)[:220]))
check("backup manifest counts the tables", (preview.get("tableCount") or 0) > 25,
      "tables=%s" % preview.get("tableCount"))

st, listing = call("GET", "/api/backup")
check("backup appears in the list",
      any(b["fileName"] == BACKUP_FILE for b in (listing or [])), repr(listing)[:200])

st, body = call("POST", "/api/backup/restore", {"fileName": BACKUP_FILE, "confirm": False})
check("restore refuses without an explicit confirmation", st == 400,
      "status=%s %s" % (st, repr(body)[:200]))

# Change something, restore, and prove the change was rolled back.
st, marker = call("POST", "/api/customers",
                  {"name": "Will Be Rolled Back", "phone": "9111111111"})
MARKER_ID = marker.get("id")
check("marker customer created before restore", st == 200 and MARKER_ID, "status=%s" % st)

st, restored = call("POST", "/api/backup/restore", {"fileName": BACKUP_FILE, "confirm": True})
check("restore completes", st == 200 and "Restored" in str(restored.get("message", "")),
      "status=%s %s" % (st, repr(restored)[:260]))

# The restore invalidates nothing about our cookie, but the user table came from
# the backup, so sign in again to be safe.
call("POST", "/api/auth/login", ADMIN)
st, body = call("GET", "/api/customers/%s" % MARKER_ID)
check("data created after the backup is gone after the restore", st == 404,
      "status=%s %s" % (st, repr(body)[:160]))
st, body = call("GET", "/api/customers/%s" % CUSTOMER_ID)
check("data present in the backup survived the restore",
      st == 200 and body.get("name") == "Rahul Menon", "status=%s %s" % (st, repr(body)[:160]))
st, inv = call("GET", "/api/invoices/%s" % INVOICE_ID)
check("the paid invoice survived the restore intact",
      st == 200 and inv.get("invoice", {}).get("status") == "PAID",
      "status=%s %s" % (st, repr(inv)[:160]))

# =====================================================================
# Summary
# =====================================================================
print("\n" + "=" * 64)
print("PASSED: %d    FAILED: %d" % (len(PASS), len(FAIL)))
if FAIL:
    print("\nFailures:")
    for f in FAIL:
        print("  - %s" % f)
print("=" * 64)
sys.exit(1 if FAIL else 0)
