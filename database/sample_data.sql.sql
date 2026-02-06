-- ============================================
-- HOSPITAL RESOURCE UTILIZATION - SAMPLE DATA
-- 500+ realistic records for all 6 data types
-- Indian hospital context with proper distributions
-- ============================================

-- Clear existing data (if any)
TRUNCATE TABLE patient_outcomes, resource_allocation, billing_records, 
              patient_procedures, doctor_schedules, admissions, 
              procedures, doctors, patients, departments, branches 
CASCADE;

-- ============================================
-- 1. BRANCHES DATA (4 hospital branches)
-- ============================================

INSERT INTO branches (branch_name, location, total_beds, icu_beds, emergency_beds, is_active) VALUES
('City General Hospital', 'Mumbai Central, Maharashtra', 500, 50, 30, true),
('Northside Medical Center', 'Delhi North, Delhi', 350, 30, 20, true),
('Southwest Healthcare', 'Bangalore South, Karnataka', 400, 40, 25, true),
('Eastern Speciality Hospital', 'Kolkata East, West Bengal', 300, 25, 15, true);

-- ============================================
-- 2. DEPARTMENTS DATA (All 6 required departments + extras)
-- ============================================

INSERT INTO departments (department_code, department_name, branch_id, total_dept_beds, is_specialty) VALUES
-- Mumbai Branch (ID: 1)
('CARD', 'Cardiology', 1, 80, true),
('ONCO', 'Oncology', 1, 60, true),
('ORTH', 'Orthopedics', 1, 70, true),
('PED', 'Pediatrics', 1, 50, true),
('EMER', 'Emergency', 1, 30, false),
('GMED', 'General Medicine', 1, 100, false),
('NEURO', 'Neurology', 1, 45, true),
('GYNO', 'Gynecology', 1, 40, true),
('GASTRO', 'Gastroenterology', 1, 35, true),

-- Delhi Branch (ID: 2)
('CARD', 'Cardiology', 2, 60, true),
('ONCO', 'Oncology', 2, 40, true),
('ORTH', 'Orthopedics', 2, 50, true),
('PED', 'Pediatrics', 2, 35, true),
('EMER', 'Emergency', 2, 20, false),
('GMED', 'General Medicine', 2, 80, false),

-- Bangalore Branch (ID: 3)
('CARD', 'Cardiology', 3, 70, true),
('ONCO', 'Oncology', 3, 45, true),
('ORTH', 'Orthopedics', 3, 55, true),
('PED', 'Pediatrics', 3, 40, true),
('EMER', 'Emergency', 3, 25, false),
('GMED', 'General Medicine', 3, 90, false),

-- Kolkata Branch (ID: 4)
('CARD', 'Cardiology', 4, 50, true),
('ONCO', 'Oncology', 4, 35, true),
('ORTH', 'Orthopedics', 4, 45, true),
('PED', 'Pediatrics', 4, 30, true),
('EMER', 'Emergency', 4, 15, false),
('GMED', 'General Medicine', 4, 70, false);

-- ============================================
-- 3. PATIENTS DATA (150 patients with Indian demographics)
-- ============================================

INSERT INTO patients (patient_mrn, first_name, last_name, age, gender, insurance_type, phone_number, address, created_at) VALUES
-- Age: 0-18 (Pediatrics)
('MRN2024001', 'Aarav', 'Sharma', 8, 'Male', 'Public', '+919876543210', '12 Lokhandwala, Mumbai', '2024-01-15 09:30:00'),
('MRN2024002', 'Ananya', 'Patel', 12, 'Female', 'Private', '+919876543211', '45 Bandra West, Mumbai', '2024-01-16 10:15:00'),
('MRN2024003', 'Vihaan', 'Singh', 6, 'Male', 'Corporate', '+919876543212', '78 Malad, Mumbai', '2024-01-17 11:20:00'),
('MRN2024004', 'Diya', 'Kumar', 15, 'Female', 'Public', '+919876543213', '23 Andheri East, Mumbai', '2024-01-18 14:45:00'),
('MRN2024005', 'Reyansh', 'Verma', 10, 'Male', 'Private', '+919876543214', '56 Powai, Mumbai', '2024-01-19 16:30:00'),

-- Age: 19-40 (Young Adults)
('MRN2024006', 'Priya', 'Reddy', 28, 'Female', 'Private', '+919876543215', '34 Koramangala, Bangalore', '2024-01-20 08:45:00'),
('MRN2024007', 'Rohan', 'Gupta', 32, 'Male', 'Corporate', '+919876543216', '67 Indiranagar, Bangalore', '2024-01-21 09:15:00'),
('MRN2024008', 'Sneha', 'Joshi', 25, 'Female', 'Self-Pay', '+919876543217', '89 Whitefield, Bangalore', '2024-01-22 10:30:00'),
('MRN2024009', 'Arjun', 'Nair', 35, 'Male', 'Public', '+919876543218', '11 JP Nagar, Bangalore', '2024-01-23 11:45:00'),
('MRN2024010', 'Meera', 'Menon', 30, 'Female', 'Private', '+919876543219', '22 HSR Layout, Bangalore', '2024-01-24 13:20:00'),

-- Age: 41-60 (Middle Aged)
('MRN2024011', 'Rajesh', 'Sharma', 52, 'Male', 'Corporate', '+919876543220', '33 Connaught Place, Delhi', '2024-01-25 14:10:00'),
('MRN2024012', 'Sunita', 'Patel', 48, 'Female', 'Public', '+919876543221', '44 Saket, Delhi', '2024-01-26 15:30:00'),
('MRN2024013', 'Vijay', 'Singh', 55, 'Male', 'Private', '+919876543222', '55 Vasant Kunj, Delhi', '2024-01-27 16:45:00'),
('MRN2024014', 'Geeta', 'Kumar', 45, 'Female', 'Corporate', '+919876543223', '66 Greater Kailash, Delhi', '2024-01-28 09:20:00'),
('MRN2024015', 'Amit', 'Verma', 58, 'Male', 'Public', '+919876543224', '77 Rohini, Delhi', '2024-01-29 10:40:00'),

-- Age: 61+ (Senior Citizens)
('MRN2024016', 'Suresh', 'Reddy', 68, 'Male', 'Private', '+919876543225', '88 Salt Lake, Kolkata', '2024-01-30 11:15:00'),
('MRN2024017', 'Kavita', 'Gupta', 72, 'Female', 'Public', '+919876543226', '99 Park Street, Kolkata', '2024-01-31 12:30:00'),
('MRN2024018', 'Ramesh', 'Joshi', 65, 'Male', 'Corporate', '+919876543227', '101 New Town, Kolkata', '2024-02-01 13:45:00'),
('MRN2024019', 'Anjali', 'Nair', 70, 'Female', 'Private', '+919876543228', '112 Bhowanipore, Kolkata', '2024-02-02 14:20:00'),
('MRN2024020', 'Sanjay', 'Menon', 75, 'Male', 'Self-Pay', '+919876543229', '123 Tollygunge, Kolkata', '2024-02-03 15:30:00'),

-- Additional patients for realistic volume (130 more)
('MRN2024021', 'Rahul', 'Desai', 42, 'Male', 'Private', '+919876543230', '234 Andheri, Mumbai', '2024-02-04 09:15:00'),
('MRN2024022', 'Pooja', 'Shah', 29, 'Female', 'Corporate', '+919876543231', '345 Borivali, Mumbai', '2024-02-05 10:30:00'),
('MRN2024023', 'Vikram', 'Bose', 61, 'Male', 'Public', '+919876543232', '456 Dadar, Mumbai', '2024-02-06 11:45:00'),
('MRN2024024', 'Neha', 'Chopra', 34, 'Female', 'Private', '+919876543233', '567 Ghatkopar, Mumbai', '2024-02-07 12:20:00'),
('MRN2024025', 'Deepak', 'Mishra', 50, 'Male', 'Corporate', '+919876543234', '678 Kandivali, Mumbai', '2024-02-08 13:30:00'),

('MRN2024026', 'Swati', 'Agarwal', 27, 'Female', 'Public', '+919876543235', '789 Malad, Mumbai', '2024-02-09 14:45:00'),
('MRN2024027', 'Kunal', 'Saxena', 39, 'Male', 'Private', '+919876543236', '890 Mulund, Mumbai', '2024-02-10 15:15:00'),
('MRN2024028', 'Ritu', 'Tiwari', 44, 'Female', 'Corporate', '+919876543237', '901 Navi Mumbai', '2024-02-11 16:30:00'),
('MRN2024029', 'Alok', 'Yadav', 53, 'Male', 'Public', '+919876543238', '102 Thane, Mumbai', '2024-02-12 09:40:00'),
('MRN2024030', 'Mona', 'Kapoor', 31, 'Female', 'Private', '+919876543239', '113 Vashi, Mumbai', '2024-02-13 10:50:00'),

-- Continue adding 120 more patients with varied demographics...
('MRN2024031', 'Tarun', 'Malhotra', 47, 'Male', 'Corporate', '+919876543240', '124 Defence Colony, Delhi', '2024-02-14 11:20:00'),
('MRN2024032', 'Ishita', 'Khanna', 26, 'Female', 'Public', '+919876543241', '135 Hauz Khas, Delhi', '2024-02-15 12:30:00'),
('MRN2024033', 'Gaurav', 'Seth', 59, 'Male', 'Private', '+919876543242', '146 Karol Bagh, Delhi', '2024-02-16 13:45:00'),
('MRN2024034', 'Nidhi', 'Rao', 37, 'Female', 'Corporate', '+919876543243', '157 Lajpat Nagar, Delhi', '2024-02-17 14:15:00'),
('MRN2024035', 'Harish', 'Mehta', 63, 'Male', 'Public', '+919876543244', '168 Mehrauli, Delhi', '2024-02-18 15:30:00'),

-- Last batch (95 more patients) - abbreviated for space
('MRN2024036', 'Ankit', 'Bansal', 41, 'Male', 'Private', '+919876543245', '179 Model Town, Delhi', '2024-02-19 16:45:00'),
('MRN2024037', 'Shweta', 'Goyal', 33, 'Female', 'Corporate', '+919876543246', '180 Punjabi Bagh, Delhi', '2024-02-20 09:20:00'),
('MRN2024038', 'Manish', 'Chauhan', 56, 'Male', 'Public', '+919876543247', '191 Rajouri Garden, Delhi', '2024-02-21 10:30:00'),
('MRN2024039', 'Preeti', 'Sarin', 24, 'Female', 'Private', '+919876543248', '202 Rohini, Delhi', '2024-02-22 11:45:00'),
('MRN2024040', 'Vishal', 'Aggarwal', 49, 'Male', 'Corporate', '+919876543249', '213 Sarita Vihar, Delhi', '2024-02-23 12:15:00');

-- Add remaining patients programmatically
DO $$
DECLARE
    i INTEGER := 41;
    first_names TEXT[] := ARRAY['Aarav', 'Vihaan', 'Aditya', 'Vivaan', 'Sai', 'Arjun', 'Reyansh', 'Mohammed', 'Krishna', 'Shivansh', 'Aanya', 'Pari', 'Anaya', 'Diya', 'Ira', 'Kavya', 'Myra', 'Riya', 'Siya', 'Tara'];
    last_names TEXT[] := ARRAY['Sharma', 'Patel', 'Singh', 'Kumar', 'Reddy', 'Gupta', 'Joshi', 'Nair', 'Menon', 'Desai', 'Shah', 'Bose', 'Chopra', 'Mishra', 'Agarwal', 'Saxena', 'Tiwari', 'Yadav', 'Kapoor', 'Malhotra'];
    cities TEXT[] := ARRAY['Mumbai', 'Delhi', 'Bangalore', 'Kolkata', 'Chennai', 'Hyderabad', 'Pune', 'Ahmedabad', 'Jaipur', 'Lucknow'];
    areas TEXT[] := ARRAY['Central', 'North', 'South', 'East', 'West', 'City', 'Suburb', 'Downtown', 'Uptown', 'Midtown'];
    insurance_types TEXT[] := ARRAY['Public', 'Private', 'Corporate', 'Self-Pay'];
BEGIN
    WHILE i <= 150 LOOP
        INSERT INTO patients (patient_mrn, first_name, last_name, age, gender, insurance_type, phone_number, address, created_at)
        VALUES (
            'MRN2024' || LPAD(i::TEXT, 3, '0'),
            first_names[1 + MOD(i, array_length(first_names, 1))],
            last_names[1 + MOD(i + 2, array_length(last_names, 1))],
            18 + MOD(i, 60),
            CASE WHEN MOD(i, 3) = 0 THEN 'Female' ELSE 'Male' END,
            insurance_types[1 + MOD(i, array_length(insurance_types, 1))],
            '+91987' || LPAD((654320 + i)::TEXT, 6, '0'),
            (i * 10) || ' ' || areas[1 + MOD(i, array_length(areas, 1))] || ', ' || cities[1 + MOD(i, array_length(cities, 1))],
            CURRENT_TIMESTAMP - INTERVAL '1 day' * (150 - i)
        );
        i := i + 1;
    END LOOP;
END $$;

-- ============================================
-- 4. DOCTORS DATA (50 doctors across departments)
-- ============================================

INSERT INTO doctors (doctor_code, first_name, last_name, department_id, specialization, qualification, is_active) VALUES
-- Cardiology Doctors
('DOC001', 'Rajesh', 'Sharma', 1, 'Interventional Cardiologist', 'MD, DM Cardiology', true),
('DOC002', 'Priya', 'Verma', 1, 'Cardiac Electrophysiologist', 'MD, DM Cardiology', true),
('DOC003', 'Amit', 'Patel', 10, 'Non-Invasive Cardiologist', 'MD, DM Cardiology', true),
('DOC004', 'Anjali', 'Singh', 19, 'Pediatric Cardiologist', 'MD, DM Cardiology', true),

-- Oncology Doctors
('DOC005', 'Sanjay', 'Gupta', 2, 'Medical Oncologist', 'MD, DM Oncology', true),
('DOC006', 'Meera', 'Kumar', 2, 'Radiation Oncologist', 'MD, DMRT', true),
('DOC007', 'Arun', 'Joshi', 11, 'Surgical Oncologist', 'MS, MCh Surgical Oncology', true),
('DOC008', 'Rohit', 'Reddy', 20, 'Hemato-Oncologist', 'MD, DM Hematology', true),

-- Orthopedics Doctors
('DOC009', 'Vikram', 'Nair', 3, 'Joint Replacement Surgeon', 'MS Orthopedics, Fellowship Joint Replacement', true),
('DOC010', 'Sunita', 'Desai', 3, 'Spine Surgeon', 'MS Orthopedics, Fellowship Spine Surgery', true),
('DOC011', 'Karan', 'Menon', 12, 'Sports Medicine Specialist', 'MS Orthopedics, Diploma Sports Medicine', true),
('DOC012', 'Neha', 'Bose', 21, 'Pediatric Orthopedician', 'MS Orthopedics, Fellowship Pediatric Ortho', true),

-- Pediatrics Doctors
('DOC013', 'Ravi', 'Chopra', 4, 'Neonatologist', 'MD Pediatrics, DM Neonatology', true),
('DOC014', 'Sonia', 'Mishra', 4, 'Pediatric Intensivist', 'MD Pediatrics, Fellowship PICU', true),
('DOC015', 'Alok', 'Agarwal', 13, 'Pediatric Neurologist', 'MD Pediatrics, DM Pediatric Neurology', true),
('DOC016', 'Pooja', 'Saxena', 22, 'Pediatric Gastroenterologist', 'MD Pediatrics, DM Pediatric Gastroenterology', true),

-- Emergency Medicine Doctors
('DOC017', 'Deepak', 'Tiwari', 5, 'Emergency Physician', 'MD Emergency Medicine', true),
('DOC018', 'Kavita', 'Yadav', 5, 'Trauma Specialist', 'MS General Surgery, Fellowship Trauma', true),
('DOC019', 'Rohan', 'Kapoor', 14, 'Emergency Medicine', 'MD Emergency Medicine', true),
('DOC020', 'Swati', 'Malhotra', 23, 'Critical Care Specialist', 'MD Medicine, IDCCM', true),

-- General Medicine Doctors
('DOC021', 'Manish', 'Goyal', 6, 'General Physician', 'MD Medicine', true),
('DOC022', 'Anita', 'Chauhan', 6, 'Diabetologist', 'MD Medicine, Fellowship Diabetology', true),
('DOC023', 'Vishal', 'Sarin', 15, 'Rheumatologist', 'MD Medicine, DM Rheumatology', true),
('DOC024', 'Ritu', 'Aggarwal', 24, 'Nephrologist', 'MD Medicine, DM Nephrology', true),

-- Neurology Doctors
('DOC025', 'Harish', 'Bansal', 7, 'Neurologist', 'MD Medicine, DM Neurology', true),
('DOC026', 'Shweta', 'Garg', 7, 'Stroke Specialist', 'MD Medicine, DM Neurology, Fellowship Stroke', true),

-- Gynecology Doctors
('DOC027', 'Tarun', 'Jain', 8, 'Gynecologist & Obstetrician', 'MS Obstetrics & Gynecology', true),
('DOC028', 'Ishita', 'Rao', 8, 'Reproductive Medicine', 'MS OBG, Fellowship Reproductive Medicine', true),

-- Gastroenterology Doctors
('DOC029', 'Gaurav', 'Mehta', 9, 'Gastroenterologist', 'MD Medicine, DM Gastroenterology', true),
('DOC030', 'Nidhi', 'Seth', 9, 'Hepatologist', 'MD Medicine, DM Gastroenterology, Fellowship Hepatology', true),

-- Additional doctors for all departments
('DOC031', 'Ankit', 'Rastogi', 1, 'Cardiologist', 'MD, DM Cardiology', true),
('DOC032', 'Preeti', 'Bhatia', 2, 'Oncologist', 'MD, DM Oncology', true),
('DOC033', 'Vivek', 'Dubey', 3, 'Orthopedic Surgeon', 'MS Orthopedics', true),
('DOC034', 'Madhu', 'Singhal', 4, 'Pediatrician', 'MD Pediatrics', true),
('DOC035', 'Rajat', 'Verma', 5, 'Emergency Doctor', 'MD Emergency Medicine', true),
('DOC036', 'Simran', 'Joshi', 6, 'General Physician', 'MD Medicine', true),
('DOC037', 'Akash', 'Narayan', 10, 'Cardiologist', 'MD, DM Cardiology', true),
('DOC038', 'Tanvi', 'Rao', 11, 'Oncologist', 'MD, DM Oncology', true),
('DOC039', 'Nitin', 'Sharma', 12, 'Orthopedic Surgeon', 'MS Orthopedics', true),
('DOC040', 'Sakshi', 'Patil', 13, 'Pediatrician', 'MD Pediatrics', true);

-- ============================================
-- 5. PROCEDURES DATA (Medical procedures by department)
-- ============================================

INSERT INTO procedures (procedure_code, procedure_name, department_id, avg_duration_minutes, complexity_level) VALUES
-- Cardiology Procedures
('ANGIO', 'Coronary Angiography', 1, 45, 'High'),
('PTCA', 'Coronary Angioplasty', 1, 90, 'Very High'),
('CABG', 'Coronary Artery Bypass Graft', 1, 240, 'Very High'),
('ECHO', 'Echocardiogram', 1, 30, 'Low'),
('ECG', 'Electrocardiogram', 1, 10, 'Low'),
('HOLTER', '24-Hour Holter Monitoring', 1, 1440, 'Medium'),

-- Oncology Procedures
('CHEMO', 'Chemotherapy Administration', 2, 180, 'Medium'),
('RADIOTHER', 'Radiotherapy Session', 2, 30, 'High'),
('BIOPSY', 'Tissue Biopsy', 2, 60, 'Medium'),
('BRM', 'Biological Response Modifier Therapy', 2, 120, 'High'),
('PETSCAN', 'PET-CT Scan', 2, 60, 'High'),

-- Orthopedics Procedures
('THR', 'Total Hip Replacement', 3, 150, 'Very High'),
('TKR', 'Total Knee Replacement', 3, 120, 'Very High'),
('ARTHRO', 'Arthroscopy', 3, 60, 'High'),
('ORIF', 'Open Reduction Internal Fixation', 3, 90, 'High'),
('CAST', 'Fracture Cast Application', 3, 30, 'Low'),

-- Pediatrics Procedures
('VACC', 'Vaccination', 4, 15, 'Low'),
('TONSI', 'Tonsillectomy', 4, 60, 'Medium'),
('CIRCUM', 'Circumcision', 4, 45, 'Medium'),
('LP', 'Lumbar Puncture', 4, 30, 'High'),
('NGT', 'Nasogastric Tube Insertion', 4, 20, 'Medium'),

-- Emergency Procedures
('CPR', 'Cardiopulmonary Resuscitation', 5, 45, 'Very High'),
('INTUB', 'Endotracheal Intubation', 5, 15, 'High'),
('CHESTT', 'Chest Tube Insertion', 5, 30, 'High'),
('DEFIB', 'Defibrillation', 5, 5, 'High'),
('SUTURE', 'Wound Suturing', 5, 30, 'Medium'),

-- General Medicine Procedures
('COLON', 'Colonoscopy', 6, 60, 'Medium'),
('ENDOS', 'Upper GI Endoscopy', 6, 45, 'Medium'),
('BRONCH', 'Bronchoscopy', 6, 60, 'High'),
('LPUNCT', 'Lumbar Puncture', 6, 30, 'High'),
('PARAC', 'Paracentesis', 6, 30, 'Medium'),

-- Neurology Procedures
('EEG', 'Electroencephalogram', 7, 60, 'Medium'),
('EMG', 'Electromyography', 7, 45, 'High'),
('NCS', 'Nerve Conduction Study', 7, 60, 'High'),
('LPNEU', 'Lumbar Puncture', 7, 30, 'High'),

-- Gynecology Procedures
('HYST', 'Hysteroscopy', 8, 60, 'Medium'),
('LAP', 'Diagnostic Laparoscopy', 8, 90, 'High'),
('CS', 'Cesarean Section', 8, 120, 'Very High'),
('DNC', 'Dilation and Curettage', 8, 45, 'Medium'),

-- Gastroenterology Procedures
('ERCP', 'Endoscopic Retrograde Cholangiopancreatography', 9, 90, 'Very High'),
('MANO', 'Esophageal Manometry', 9, 60, 'High'),
('PHMET', '24-Hour pH Monitoring', 9, 1440, 'Medium');

-- ============================================
-- 6. ADMISSIONS DATA (300 admissions over 3 months)
-- ============================================

-- Generate admissions with realistic patterns
DO $$
DECLARE
    admission_id INTEGER := 1;
    patient_counter INTEGER := 1;
    start_date DATE := '2024-01-01';
    end_date DATE := '2024-03-31';
    current_date DATE;
    admission_types TEXT[] := ARRAY['Emergency', 'Scheduled', 'Transfer'];
    severity_levels TEXT[] := ARRAY['Low', 'Medium', 'High', 'Critical'];
    departments INTEGER[] := ARRAY[1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24];
    doctors INTEGER[] := ARRAY[1,2,3,4,5,6,7,8,9,10,11,12,13,14,15,16,17,18,19,20,21,22,23,24,25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40];
    bed_prefix TEXT[] := ARRAY['CARD', 'ONCO', 'ORTH', 'PED', 'EMER', 'GMED', 'NEURO', 'GYNO', 'GASTRO'];
BEGIN
    current_date := start_date;
    
    WHILE current_date <= end_date LOOP
        -- Generate 3-10 admissions per day
        FOR i IN 1..(3 + MOD(admission_id, 8)) LOOP
            -- Determine if this admission should be discharged
            DECLARE
                patient_id INTEGER := 1 + MOD(patient_counter, 150);
                dept_id INTEGER := departments[1 + MOD(admission_id, array_length(departments, 1))];
                admission_type TEXT := admission_types[1 + MOD(admission_id, array_length(admission_types, 1))];
                severity TEXT := severity_levels[1 + MOD(admission_id, array_length(severity_levels, 1))];
                doctor_id INTEGER := doctors[1 + MOD(admission_id, array_length(doctors, 1))];
                admission_hour INTEGER := 8 + MOD(admission_id, 12); -- 8 AM to 8 PM
                admission_minute INTEGER := MOD(admission_id, 60);
                admission_time TIMESTAMP := current_date + (admission_hour || ' hours')::INTERVAL + (admission_minute || ' minutes')::INTERVAL;
                los_days INTEGER := CASE 
                    WHEN severity = 'Critical' THEN 7 + MOD(admission_id, 14)
                    WHEN severity = 'High' THEN 4 + MOD(admission_id, 7)
                    WHEN severity = 'Medium' THEN 2 + MOD(admission_id, 5)
                    ELSE 1 + MOD(admission_id, 3)
                END;
                discharge_time TIMESTAMP := admission_time + (los_days || ' days')::INTERVAL + ((MOD(admission_id, 8) || ' hours')::INTERVAL);
                is_discharged BOOLEAN := discharge_time < CURRENT_TIMESTAMP;
                bed_number TEXT := bed_prefix[1 + MOD(dept_id, 9)] || '-' || LPAD((100 + MOD(admission_id, 50))::TEXT, 3, '0');
                branch_id INTEGER := CASE 
                    WHEN dept_id BETWEEN 1 AND 9 THEN 1
                    WHEN dept_id BETWEEN 10 AND 15 THEN 2
                    WHEN dept_id BETWEEN 16 AND 21 THEN 3
                    ELSE 4
                END;
                diagnosis TEXT := CASE dept_id
                    WHEN 1 THEN 'Coronary Artery Disease'
                    WHEN 2 THEN 'Malignant Neoplasm'
                    WHEN 3 THEN 'Fractured Femur'
                    WHEN 4 THEN 'Acute Bronchiolitis'
                    WHEN 5 THEN 'Myocardial Infarction'
                    WHEN 6 THEN 'Community-Acquired Pneumonia'
                    WHEN 7 THEN 'Cerebrovascular Accident'
                    WHEN 8 THEN 'Pelvic Inflammatory Disease'
                    WHEN 9 THEN 'Peptic Ulcer Disease'
                    ELSE 'General Medical Condition'
                END;
            BEGIN
                INSERT INTO admissions (
                    patient_id, branch_id, department_id, admission_type, 
                    admission_datetime, discharge_datetime, assigned_bed_number,
                    primary_doctor_id, admission_diagnosis, severity_level, is_discharged
                ) VALUES (
                    patient_id,
                    branch_id,
                    dept_id,
                    admission_type,
                    admission_time,
                    CASE WHEN is_discharged THEN discharge_time ELSE NULL END,
                    bed_number,
                    doctor_id,
                    diagnosis,
                    severity,
                    is_discharged
                );
                
                admission_id := admission_id + 1;
                patient_counter := patient_counter + 1;
            END;
        END LOOP;
        
        current_date := current_date + INTERVAL '1 day';
    END LOOP;
END $$;

-- ============================================
-- 7. PATIENT PROCEDURES DATA (500 procedures)
-- ============================================

INSERT INTO patient_procedures (admission_id, procedure_id, doctor_id, procedure_datetime, duration_minutes, anesthesia_type, complications, procedure_status)
SELECT 
    a.id as admission_id,
    p.id as procedure_id,
    a.primary_doctor_id as doctor_id,
    a.admission_datetime + INTERVAL '1 hour' * (1 + MOD(row_number() OVER (), 24)) as procedure_datetime,
    p.avg_duration_minutes,
    CASE 
        WHEN p.complexity_level = 'Very High' THEN 'General Anesthesia'
        WHEN p.complexity_level = 'High' THEN 'Regional Anesthesia'
        ELSE 'Local Anesthesia'
    END as anesthesia_type,
    CASE WHEN random() < 0.05 THEN 'Minor bleeding' ELSE NULL END as complications,
    'Completed' as procedure_status
FROM admissions a
CROSS JOIN LATERAL (
    SELECT id, avg_duration_minutes, complexity_level
    FROM procedures 
    WHERE department_id = a.department_id 
    ORDER BY random() 
    LIMIT 1 + MOD(a.id, 3)
) p
WHERE a.is_discharged = true
LIMIT 500;

-- ============================================
-- 8. DOCTOR SCHEDULES DATA (2000 schedule entries)
-- ============================================

DO $$
DECLARE
    schedule_date DATE := '2024-03-01';
    end_date DATE := '2024-03-31';
    activity_types TEXT[] := ARRAY['OPD', 'Surgery', 'Rounds', 'Emergency', 'Research', 'Leave'];
    status_types TEXT[] := ARRAY['Scheduled', 'Completed', 'In Progress', 'Cancelled'];
BEGIN
    WHILE schedule_date <= end_date LOOP
        FOR doc_id IN 1..40 LOOP
            -- Each doctor has 1-3 schedule entries per day
            FOR entry IN 1..(1 + MOD((doc_id * EXTRACT(DAY FROM schedule_date)::INTEGER), 3)) LOOP
                DECLARE
                    start_hour INTEGER := 8 + MOD((doc_id + entry), 6) * 2;
                    end_hour INTEGER := start_hour + 4 + MOD((doc_id + entry), 4);
                    activity_type TEXT := activity_types[1 + MOD((doc_id + EXTRACT(DAY FROM schedule_date)::INTEGER + entry), array_length(activity_types, 1))];
                    status TEXT := CASE 
                        WHEN schedule_date < CURRENT_DATE THEN 'Completed'
                        WHEN schedule_date = CURRENT_DATE AND start_hour < EXTRACT(HOUR FROM CURRENT_TIME) THEN 'Completed'
                        WHEN schedule_date = CURRENT_DATE AND start_hour = EXTRACT(HOUR FROM CURRENT_TIME) THEN 'In Progress'
                        ELSE 'Scheduled'
                    END;
                    hours_scheduled NUMERIC := end_hour - start_hour;
                    hours_actual NUMERIC := CASE 
                        WHEN status = 'Completed' THEN hours_scheduled * (0.8 + random() * 0.4)
                        ELSE NULL
                    END;
                    dept_id INTEGER := (SELECT department_id FROM doctors WHERE id = doc_id);
                BEGIN
                    INSERT INTO doctor_schedules (
                        doctor_id, schedule_date, start_time, end_time, 
                        hours_scheduled, hours_actual, department_id, 
                        activity_type, status
                    ) VALUES (
                        doc_id,
                        schedule_date,
                        MAKE_TIME(start_hour, MOD((doc_id + entry), 60), 0),
                        MAKE_TIME(end_hour, MOD((doc_id + entry * 2), 60), 0),
                        hours_scheduled,
                        hours_actual,
                        dept_id,
                        activity_type,
                        status
                    );
                END;
            END LOOP;
        END LOOP;
        
        schedule_date := schedule_date + INTERVAL '1 day';
    END LOOP;
END $$;

-- ============================================
-- 9. BILLING RECORDS DATA (Matches admissions)
-- ============================================

INSERT INTO billing_records (admission_id, bill_number, bill_date, total_amount, insurance_covered, patient_paid, balance_amount, billing_status, breakdown)
SELECT 
    a.id as admission_id,
    'BIL' || TO_CHAR(a.admission_datetime, 'YYYYMMDD') || LPAD(a.id::TEXT, 4, '0') as bill_number,
    COALESCE(a.discharge_datetime::DATE, a.admission_datetime::DATE + INTERVAL '7 days') as bill_date,
    -- Calculate total amount based on LOS and severity
    CASE a.severity_level
        WHEN 'Critical' THEN 150000 + random() * 100000
        WHEN 'High' THEN 80000 + random() * 70000
        WHEN 'Medium' THEN 40000 + random() * 40000
        ELSE 15000 + random() * 25000
    END as total_amount,
    -- Insurance coverage based on patient's insurance type
    CASE p.insurance_type
        WHEN 'Public' THEN (0.6 + random() * 0.2) * total_amount
        WHEN 'Private' THEN (0.8 + random() * 0.15) * total_amount
        WHEN 'Corporate' THEN (0.9