-- =====================================================================
-- TorqueBay : reference and configuration seed data
--
-- This is a product sold to many different workshops, so it deliberately
-- ships with NO business identity. Name, address, phone, tax details and
-- logo are all blank until the buyer completes the first-run wizard.
--
-- It also ships with NO user accounts, so there is no default password to
-- look up and no shared credential across installations.
-- =====================================================================

INSERT INTO number_sequences (seq_key, prefix, next_value, pad_width) VALUES
    ('JOB_CARD',  'JC',    1, 4),
    ('QUOTATION', 'QT',    1, 4),
    ('INVOICE',   'INV',   1, 4),
    ('RECEIPT',   'RCPT',  1, 4),
    ('PURCHASE',  'PO',    1, 4),
    ('EMPLOYEE',  'EMP',   1, 3);

INSERT INTO settings (setting_key, setting_value) VALUES
    -- Business identity: intentionally empty, supplied by the first-run wizard.
    ('business.name',        ''),
    ('business.tagline',     ''),
    ('business.address',     ''),
    ('business.phone',       ''),
    ('business.email',       ''),
    ('business.gstin',       ''),
    ('business.logoFile',    ''),

    -- Regional defaults. Every one of these is editable in Settings, so a
    -- workshop outside India can change currency, date format and the
    -- financial year without touching the code.
    ('locale.currencyCode',  'INR'),
    ('locale.currencySymbol','Rs.'),
    ('locale.dateFormat',    'DD-MM-YYYY'),
    ('finance.yearStartMonth','4'),

    ('tax.enabled',          'false'),
    ('tax.label',            'GST'),
    ('tax.defaultPercent',   '18'),

    ('invoice.prefix',       'INV'),
    ('invoice.terms',        'Goods once sold are not returnable. Workmanship warranty 30 days.'),
    ('quotation.validDays',  '15'),
    ('quotation.terms',      'This quotation is valid for 15 days. 50% advance required to begin work.'),

    ('backup.autoEnabled',   'true'),
    ('backup.retentionDays', '30'),
    ('backup.lastRunAt',     ''),

    ('theme.mode',           'dark'),
    ('theme.accent',         '#FF6B1A'),
    ('setup.completed',      'false');

-- ---------------------------------------------------------------------
-- Starter service catalogue for a car modification and styling workshop.
-- Prices are placeholders the owner is expected to edit; they exist so a
-- new installation is usable on day one rather than an empty list.
-- ---------------------------------------------------------------------
INSERT INTO services (name, category, description, default_price, unit, active) VALUES
    ('Sticker Cutting - Small',        'Sticker Cutting', 'Cut vinyl lettering or small decal application',         500.00, 'JOB',   TRUE),
    ('Sticker Cutting - Large',        'Sticker Cutting', 'Large format cut vinyl graphics',                       1500.00, 'JOB',   TRUE),
    ('Custom Decal Design',            'Sticker Cutting', 'Design and plot a custom decal',                         800.00, 'JOB',   TRUE),
    ('Full Body Vinyl Wrap',           'Vinyl Wrapping',  'Complete body colour change wrap',                     35000.00, 'JOB',   TRUE),
    ('Half Body Vinyl Wrap',           'Vinyl Wrapping',  'Partial body wrap',                                    20000.00, 'JOB',   TRUE),
    ('Roof Wrap - Gloss Black',        'Vinyl Wrapping',  'Roof only gloss black wrap',                             4500.00, 'JOB',   TRUE),
    ('Bonnet Wrap',                    'Vinyl Wrapping',  'Bonnet wrap in carbon or matte film',                    3500.00, 'JOB',   TRUE),
    ('Chrome Delete',                  'Vinyl Wrapping',  'Black out all exterior chrome trim',                     3000.00, 'JOB',   TRUE),
    ('Wrap Removal',                   'Vinyl Wrapping',  'Safe removal of old vinyl',                              2500.00, 'JOB',   TRUE),
    ('Car Electrical Diagnosis',       'Electrical',      'Full electrical fault diagnosis',                         600.00, 'JOB',   TRUE),
    ('Wiring Harness Repair',          'Electrical',      'Repair or re-route damaged wiring',                      1800.00, 'JOB',   TRUE),
    ('Battery Replacement Fitting',    'Electrical',      'Battery removal and fitting labour',                      300.00, 'JOB',   TRUE),
    ('Horn or Relay Installation',     'Electrical',      'Air horn or relay wiring',                                900.00, 'JOB',   TRUE),
    ('Headlight DRL Installation',     'LED Lighting',    'DRL strip fitting and wiring',                           2200.00, 'JOB',   TRUE),
    ('LED Headlight Upgrade',          'LED Lighting',    'Projector or LED bulb upgrade with wiring',              3500.00, 'JOB',   TRUE),
    ('Interior Ambient Lighting',      'LED Lighting',    'Footwell and dashboard ambient LED kit fitting',         2800.00, 'JOB',   TRUE),
    ('Underbody Lighting',             'LED Lighting',    'Underbody LED strip installation',                       4000.00, 'JOB',   TRUE),
    ('Reverse Camera Installation',    'Accessories',     'Camera fitting with display wiring',                     1500.00, 'JOB',   TRUE),
    ('Android Stereo Installation',    'Accessories',     'Head unit fitting, canbus and wiring',                   1800.00, 'JOB',   TRUE),
    ('Speaker or Amplifier Fitting',   'Accessories',     'Audio component installation',                           2500.00, 'JOB',   TRUE),
    ('Seat Cover Installation',        'Accessories',     'Custom seat cover fitting',                              1200.00, 'JOB',   TRUE),
    ('Floor Mat Fitting',              'Accessories',     '7D or 9D floor mat fitting',                              500.00, 'JOB',   TRUE),
    ('Body Kit Installation',          'Custom Mods',     'Bumper lip, side skirt and spoiler fitting',             6500.00, 'JOB',   TRUE),
    ('Alloy Wheel Fitting',            'Custom Mods',     'Alloy fitment and balancing labour',                      800.00, 'JOB',   TRUE),
    ('Exhaust Modification',           'Custom Mods',     'Custom exhaust tip or muffler work',                     4500.00, 'JOB',   TRUE),
    ('Headlight Restoration',          'Custom Mods',     'Polishing and clear coat of yellowed lenses',            1500.00, 'JOB',   TRUE),
    ('Ceramic Coating',                'Detailing',       '9H ceramic coating with paint correction',              12000.00, 'JOB',   TRUE),
    ('Paint Protection Film',          'Detailing',       'PPF application on high impact panels',                 18000.00, 'JOB',   TRUE),
    ('Workshop Labour (per hour)',     'Labour',          'General workshop labour charged hourly',                  350.00, 'HOUR',  TRUE);

-- ---------------------------------------------------------------------
-- Marketing templates.
--
-- Every workshop-specific detail is a {{placeholder}} filled from that
-- installation's own settings and job data, so nothing here names a
-- particular business, town or social account.
-- ---------------------------------------------------------------------
INSERT INTO marketing_templates (name, template_type, body, built_in, created_at) VALUES
    ('Instagram - Before and After', 'INSTAGRAM_CAPTION',
     'Transformation complete. {{vehicleBrand}} {{vehicleModel}} in for {{serviceList}}.' || CHAR(10) || CHAR(10) ||
     'Swipe to see the before.' || CHAR(10) || CHAR(10) ||
     'Booking open at {{businessName}}.' || CHAR(10) ||
     'Call {{businessPhone}}' || CHAR(10) || CHAR(10) ||
     '#carmodification #vinylwrap #{{vehicleBrandTag}} #custommods #carstyling',
     TRUE, CURRENT_TIMESTAMP),

    ('Instagram - Fresh Wrap', 'INSTAGRAM_CAPTION',
     '{{vehicleColor}} is retired. Say hello to the new {{vehicleBrand}} {{vehicleModel}}.' || CHAR(10) || CHAR(10) ||
     'Work done: {{serviceList}}' || CHAR(10) ||
     'Turnaround: {{turnaroundDays}} days' || CHAR(10) || CHAR(10) ||
     'Your car next? Send us a message.' || CHAR(10) || CHAR(10) ||
     '#wrapped #carwrap #modifiedcars #{{vehicleBrandTag}} #detailing',
     TRUE, CURRENT_TIMESTAMP),

    ('WhatsApp - Quotation', 'WHATSAPP_QUOTE',
     'Hello {{customerName}},' || CHAR(10) || CHAR(10) ||
     'Thank you for choosing {{businessName}}. Here is your quotation {{quotationNumber}} for {{vehicleBrand}} {{vehicleModel}} ({{registrationNo}}):' || CHAR(10) || CHAR(10) ||
     '{{itemLines}}' || CHAR(10) ||
     'Subtotal: {{subtotal}}' || CHAR(10) ||
     'Discount: {{discount}}' || CHAR(10) ||
     'Total: *{{total}}*' || CHAR(10) || CHAR(10) ||
     'Valid until {{validUntil}}.' || CHAR(10) ||
     'Reply YES to confirm and we will block your slot.' || CHAR(10) || CHAR(10) ||
     '{{businessName}}' || CHAR(10) || '{{businessPhone}}',
     TRUE, CURRENT_TIMESTAMP),

    ('WhatsApp - Job Ready', 'WHATSAPP_STATUS',
     'Hello {{customerName}}, your {{vehicleBrand}} {{vehicleModel}} ({{registrationNo}}) is ready for delivery.' || CHAR(10) || CHAR(10) ||
     'Job card: {{jobNumber}}' || CHAR(10) ||
     'Balance payable: {{balanceDue}}' || CHAR(10) || CHAR(10) ||
     'Please collect at your convenience.' || CHAR(10) ||
     '{{businessName}}' || CHAR(10) || '{{businessPhone}}',
     TRUE, CURRENT_TIMESTAMP),

    ('WhatsApp - Review Request', 'REVIEW_REQUEST',
     'Hi {{customerName}}, hope you are enjoying the new look of your {{vehicleBrand}} {{vehicleModel}}.' || CHAR(10) || CHAR(10) ||
     'If we did a good job, a short online review would mean a lot to a small workshop like ours.' || CHAR(10) || CHAR(10) ||
     'Thank you,' || CHAR(10) || '{{businessName}}',
     TRUE, CURRENT_TIMESTAMP),

    ('WhatsApp - Follow Up', 'FOLLOW_UP',
     'Hello {{customerName}}, this is {{businessName}}.' || CHAR(10) || CHAR(10) ||
     'You had enquired about {{serviceInterest}} for your {{vehicleInfo}}. The slot you wanted is still open.' || CHAR(10) || CHAR(10) ||
     'Shall I book you in? Reply with a convenient day.',
     TRUE, CURRENT_TIMESTAMP);
