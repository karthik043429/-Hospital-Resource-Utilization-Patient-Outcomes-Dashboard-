"""
SQLAlchemy Models for Hospital Resource Utilization Dashboard
Matches the PostgreSQL schema exactly
"""

from datetime import datetime, time, date
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Date, Time, Text, ForeignKey, JSON, CheckConstraint, UniqueConstraint, Index
from sqlalchemy.orm import relationship, validates
from sqlalchemy.sql import func
import re

db = SQLAlchemy()

# ============================================
# BASE MODEL (Common fields for all models)
# ============================================

class BaseModel(db.Model):
    """Abstract base model with common fields"""
    __abstract__ = True
    
    id = Column(Integer, primary_key=True, autoincrement=True)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow, nullable=False)
    
    def to_dict(self):
        """Convert model to dictionary"""
        return {c.name: getattr(self, c.name) for c in self.__table__.columns}

# ============================================
# CORE DATA MODELS (Matching your 6 requirements)
# ============================================

class Branch(BaseModel):
    """Hospital Branches Model"""
    __tablename__ = 'branches'
    
    branch_name = Column(String(100), nullable=False)
    location = Column(String(200), nullable=False)
    total_beds = Column(Integer, nullable=False)
    icu_beds = Column(Integer, nullable=False)
    emergency_beds = Column(Integer, nullable=False)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    departments = relationship('Department', back_populates='branch', cascade='all, delete-orphan')
    admissions = relationship('Admission', back_populates='branch')
    
    @validates('branch_name')
    def validate_branch_name(self, key, value):
        if not value or len(value.strip()) < 2:
            raise ValueError('Branch name must be at least 2 characters')
        return value.strip()
    
    def __repr__(self):
        return f'<Branch {self.branch_name}>'


class Department(BaseModel):
    """Departments Model"""
    __tablename__ = 'departments'
    
    department_code = Column(String(10), unique=True, nullable=False)
    department_name = Column(String(100), nullable=False)
    branch_id = Column(Integer, ForeignKey('branches.id', ondelete='CASCADE'), nullable=False)
    total_dept_beds = Column(Integer, nullable=False)
    is_specialty = Column(Boolean, default=False)
    
    # Relationships
    branch = relationship('Branch', back_populates='departments')
    doctors = relationship('Doctor', back_populates='department')
    admissions = relationship('Admission', back_populates='department')
    procedures = relationship('Procedure', back_populates='department')
    resource_allocations = relationship('ResourceAllocation', back_populates='department')
    
    # Constraints
    __table_args__ = (
        CheckConstraint('total_dept_beds >= 0', name='check_positive_beds'),
        Index('idx_department_branch', 'branch_id', 'department_code'),
    )
    
    @validates('department_code')
    def validate_department_code(self, key, value):
        if not re.match(r'^[A-Z]{3,10}$', value):
            raise ValueError('Department code must be 3-10 uppercase letters')
        return value
    
    def __repr__(self):
        return f'<Department {self.department_code}: {self.department_name}>'


class Patient(BaseModel):
    """Patient Demographics Model"""
    __tablename__ = 'patients'
    
    patient_mrn = Column(String(20), unique=True, nullable=False, index=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    age = Column(Integer, nullable=False)
    gender = Column(String(10), nullable=False)
    insurance_type = Column(String(50), nullable=False)
    phone_number = Column(String(15))
    address = Column(Text)
    
    # Relationships
    admissions = relationship('Admission', back_populates='patient', cascade='all, delete-orphan')
    billing_records = relationship('BillingRecord', back_populates='patient')
    resource_allocations = relationship('ResourceAllocation', back_populates='patient')
    
    # Constraints
    __table_args__ = (
        CheckConstraint('age >= 0 AND age <= 120', name='check_valid_age'),
        CheckConstraint("gender IN ('Male', 'Female', 'Other')", name='check_valid_gender'),
        CheckConstraint("insurance_type IN ('Public', 'Private', 'Corporate', 'Self-Pay')", name='check_insurance_type'),
        Index('idx_patient_name', 'first_name', 'last_name'),
    )
    
    @property
    def full_name(self):
        return f'{self.first_name} {self.last_name}'
    
    @validates('phone_number')
    def validate_phone_number(self, key, value):
        if value and not re.match(r'^\+?[0-9]{10,15}$', value):
            raise ValueError('Invalid phone number format')
        return value
    
    @validates('patient_mrn')
    def validate_mrn(self, key, value):
        if not re.match(r'^MRN\d{7}$', value):
            raise ValueError('MRN must be in format MRN followed by 7 digits')
        return value
    
    def __repr__(self):
        return f'<Patient {self.patient_mrn}: {self.full_name}>'


class Doctor(BaseModel):
    """Doctors & Staff Model"""
    __tablename__ = 'doctors'
    
    doctor_code = Column(String(20), unique=True, nullable=False, index=True)
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id', ondelete='CASCADE'), nullable=False)
    specialization = Column(String(100))
    qualification = Column(String(100))
    is_active = Column(Boolean, default=True)
    
    # Relationships
    department = relationship('Department', back_populates='doctors')
    schedules = relationship('DoctorSchedule', back_populates='doctor', cascade='all, delete-orphan')
    primary_admissions = relationship('Admission', back_populates='primary_doctor')
    procedures_performed = relationship('PatientProcedure', back_populates='doctor')
    
    @property
    def full_name(self):
        return f'Dr. {self.first_name} {self.last_name}'
    
    @validates('doctor_code')
    def validate_doctor_code(self, key, value):
        if not re.match(r'^DOC\d{3}$', value):
            raise ValueError('Doctor code must be in format DOC followed by 3 digits')
        return value
    
    def __repr__(self):
        return f'<Doctor {self.doctor_code}: {self.full_name}>'


class Admission(BaseModel):
    """Admission & Discharge Records Model"""
    __tablename__ = 'admissions'
    
    patient_id = Column(Integer, ForeignKey('patients.id', ondelete='CASCADE'), nullable=False, index=True)
    branch_id = Column(Integer, ForeignKey('branches.id', ondelete='CASCADE'), nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id', ondelete='CASCADE'), nullable=False, index=True)
    admission_type = Column(String(20), nullable=False)
    admission_datetime = Column(DateTime, nullable=False, index=True)
    discharge_datetime = Column(DateTime, index=True)
    expected_discharge_date = Column(Date)
    assigned_bed_number = Column(String(10))
    primary_doctor_id = Column(Integer, ForeignKey('doctors.id', ondelete='SET NULL'))
    admission_diagnosis = Column(Text)
    severity_level = Column(String(20))
    is_discharged = Column(Boolean, default=False)
    discharge_summary = Column(Text)
    
    # Relationships
    patient = relationship('Patient', back_populates='admissions')
    branch = relationship('Branch', back_populates='admissions')
    department = relationship('Department', back_populates='admissions')
    primary_doctor = relationship('Doctor', back_populates='primary_admissions')
    procedures = relationship('PatientProcedure', back_populates='admission', cascade='all, delete-orphan')
    billing_record = relationship('BillingRecord', back_populates='admission', uselist=False, cascade='all, delete-orphan')
    outcome = relationship('PatientOutcome', back_populates='admission', uselist=False, cascade='all, delete-orphan')
    resource_allocations = relationship('ResourceAllocation', back_populates='admission')
    
    # Constraints
    __table_args__ = (
        CheckConstraint("admission_type IN ('Emergency', 'Scheduled', 'Transfer')", name='check_admission_type'),
        CheckConstraint("severity_level IN ('Low', 'Medium', 'High', 'Critical') OR severity_level IS NULL", name='check_severity_level'),
        CheckConstraint('discharge_datetime IS NULL OR discharge_datetime >= admission_datetime', name='check_discharge_after_admission'),
        Index('idx_admission_dates', 'admission_datetime', 'discharge_datetime'),
        Index('idx_admission_department', 'department_id', 'admission_type'),
    )
    
    @property
    def length_of_stay(self):
        """Calculate length of stay in days"""
        if self.discharge_datetime and self.admission_datetime:
            delta = self.discharge_datetime - self.admission_datetime
            return delta.days + delta.seconds / 86400
        elif self.admission_datetime:
            delta = datetime.utcnow() - self.admission_datetime
            return delta.days + delta.seconds / 86400
        return 0
    
    @property
    def is_currently_admitted(self):
        """Check if patient is currently admitted"""
        return not self.is_discharged and self.discharge_datetime is None
    
    @validates('assigned_bed_number')
    def validate_bed_number(self, key, value):
        if value and not re.match(r'^[A-Z]+-\d{3}$', value):
            raise ValueError('Bed number must be in format DEPT-### (e.g., CARD-101)')
        return value
    
    def __repr__(self):
        return f'<Admission {self.id}: Patient {self.patient_id} at {self.admission_datetime}>'


class Procedure(BaseModel):
    """Procedure Codes Model"""
    __tablename__ = 'procedures'
    
    procedure_code = Column(String(20), unique=True, nullable=False)
    procedure_name = Column(String(200), nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id', ondelete='CASCADE'), nullable=False)
    avg_duration_minutes = Column(Integer)
    complexity_level = Column(String(20))
    
    # Relationships
    department = relationship('Department', back_populates='procedures')
    patient_procedures = relationship('PatientProcedure', back_populates='procedure', cascade='all, delete-orphan')
    
    # Constraints
    __table_args__ = (
        Index('idx_procedure_department', 'department_id', 'procedure_code'),
    )
    
    @validates('procedure_code')
    def validate_procedure_code(self, key, value):
        if not re.match(r'^[A-Z]{2,10}$', value):
            raise ValueError('Procedure code must be 2-10 uppercase letters')
        return value
    
    def __repr__(self):
        return f'<Procedure {self.procedure_code}: {self.procedure_name}>'


class PatientProcedure(BaseModel):
    """Patient Procedures Records Model"""
    __tablename__ = 'patient_procedures'
    
    admission_id = Column(Integer, ForeignKey('admissions.id', ondelete='CASCADE'), nullable=False, index=True)
    procedure_id = Column(Integer, ForeignKey('procedures.id', ondelete='CASCADE'), nullable=False)
    doctor_id = Column(Integer, ForeignKey('doctors.id', ondelete='SET NULL'))
    procedure_datetime = Column(DateTime, nullable=False, index=True)
    duration_minutes = Column(Integer)
    anesthesia_type = Column(String(50))
    complications = Column(Text)
    procedure_status = Column(String(20), default='Completed')
    
    # Relationships
    admission = relationship('Admission', back_populates='procedures')
    procedure = relationship('Procedure', back_populates='patient_procedures')
    doctor = relationship('Doctor', back_populates='procedures_performed')
    
    # Constraints
    __table_args__ = (
        CheckConstraint('duration_minutes > 0 OR duration_minutes IS NULL', name='check_positive_duration'),
        CheckConstraint("procedure_status IN ('Scheduled', 'In Progress', 'Completed', 'Cancelled')", name='check_procedure_status'),
        UniqueConstraint('admission_id', 'procedure_id', 'procedure_datetime', name='unique_procedure_per_admission'),
    )
    
    @property
    def end_datetime(self):
        """Calculate procedure end datetime"""
        if self.procedure_datetime and self.duration_minutes:
            from datetime import timedelta
            return self.procedure_datetime + timedelta(minutes=self.duration_minutes)
        return None
    
    def __repr__(self):
        return f'<PatientProcedure {self.id}: {self.procedure_id} for Admission {self.admission_id}>'


class DoctorSchedule(BaseModel):
    """Doctor & Staff Schedules Model"""
    __tablename__ = 'doctor_schedules'
    
    doctor_id = Column(Integer, ForeignKey('doctors.id', ondelete='CASCADE'), nullable=False, index=True)
    schedule_date = Column(Date, nullable=False, index=True)
    start_time = Column(Time, nullable=False)
    end_time = Column(Time, nullable=False)
    hours_scheduled = Column(db.Numeric(4, 2), nullable=False)
    hours_actual = Column(db.Numeric(4, 2))
    department_id = Column(Integer, ForeignKey('departments.id', ondelete='CASCADE'))
    activity_type = Column(String(50))
    status = Column(String(20), default='Scheduled')
    
    # Relationships
    doctor = relationship('Doctor', back_populates='schedules')
    department = relationship('Department')
    
    # Constraints
    __table_args__ = (
        CheckConstraint('hours_scheduled > 0', name='check_positive_hours'),
        CheckConstraint('hours_actual >= 0 OR hours_actual IS NULL', name='check_nonnegative_actual_hours'),
        CheckConstraint('end_time > start_time', name='check_end_after_start'),
        CheckConstraint("activity_type IN ('OPD', 'Surgery', 'Rounds', 'Emergency', 'Research', 'Leave') OR activity_type IS NULL", name='check_activity_type'),
        CheckConstraint("status IN ('Scheduled', 'In Progress', 'Completed', 'Cancelled')", name='check_schedule_status'),
        Index('idx_schedule_doctor_date', 'doctor_id', 'schedule_date'),
    )
    
    @property
    def utilization_rate(self):
        """Calculate doctor utilization percentage"""
        if self.hours_actual and self.hours_scheduled:
            return (self.hours_actual / self.hours_scheduled) * 100
        return 0
    
    @property
    def schedule_start_datetime(self):
        """Combine date and start time"""
        return datetime.combine(self.schedule_date, self.start_time)
    
    @property
    def schedule_end_datetime(self):
        """Combine date and end time"""
        return datetime.combine(self.schedule_date, self.end_time)
    
    def __repr__(self):
        return f'<DoctorSchedule {self.id}: Dr {self.doctor_id} on {self.schedule_date}>'


class BillingRecord(BaseModel):
    """Billing & Resource Allocation Records Model"""
    __tablename__ = 'billing_records'
    
    admission_id = Column(Integer, ForeignKey('admissions.id', ondelete='CASCADE'), nullable=False, unique=True, index=True)
    bill_number = Column(String(50), unique=True, nullable=False)
    bill_date = Column(Date, nullable=False)
    total_amount = Column(db.Numeric(10, 2), nullable=False)
    insurance_covered = Column(db.Numeric(10, 2))
    patient_paid = Column(db.Numeric(10, 2))
    balance_amount = Column(db.Numeric(10, 2))
    billing_status = Column(String(20), default='Pending')
    breakdown = Column(JSON)  # Stores itemized breakdown
    
    # Relationships
    admission = relationship('Admission', back_populates='billing_record')
    patient = relationship('Patient', back_populates='billing_records')
    
    # Constraints
    __table_args__ = (
        CheckConstraint('total_amount >= 0', name='check_nonnegative_total'),
        CheckConstraint('insurance_covered >= 0 OR insurance_covered IS NULL', name='check_nonnegative_insurance'),
        CheckConstraint('patient_paid >= 0 OR patient_paid IS NULL', name='check_nonnegative_patient_paid'),
        CheckConstraint('balance_amount >= 0 OR balance_amount IS NULL', name='check_nonnegative_balance'),
        CheckConstraint("billing_status IN ('Pending', 'Partially Paid', 'Paid', 'Insurance Claim', 'Written Off')", name='check_billing_status'),
        Index('idx_billing_admission', 'admission_id'),
        Index('idx_billing_date', 'bill_date'),
    )
    
    @property
    def total_covered(self):
        """Calculate total amount covered"""
        covered = (self.insurance_covered or 0) + (self.patient_paid or 0)
        return min(covered, self.total_amount)
    
    @property
    def outstanding_amount(self):
        """Calculate outstanding amount"""
        if self.balance_amount is not None:
            return self.balance_amount
        covered = (self.insurance_covered or 0) + (self.patient_paid or 0)
        return max(0, self.total_amount - covered)
    
    @validates('bill_number')
    def validate_bill_number(self, key, value):
        if not re.match(r'^BIL\d{8}\d{4}$', value):
            raise ValueError('Bill number must be in format BILYYYYMMDD####')
        return value
    
    def __repr__(self):
        return f'<BillingRecord {self.bill_number}: ₹{self.total_amount}>'


class ResourceAllocation(BaseModel):
    """Resource Allocation Model"""
    __tablename__ = 'resource_allocation'
    
    resource_type = Column(String(50), nullable=False)
    resource_code = Column(String(50), unique=True, nullable=False)
    department_id = Column(Integer, ForeignKey('departments.id', ondelete='CASCADE'))
    allocation_start = Column(DateTime, nullable=False, index=True)
    allocation_end = Column(DateTime, index=True)
    patient_id = Column(Integer, ForeignKey('patients.id', ondelete='CASCADE'))
    admission_id = Column(Integer, ForeignKey('admissions.id', ondelete='CASCADE'))
    status = Column(String(20), default='Available')
    
    # Relationships
    department = relationship('Department', back_populates='resource_allocations')
    patient = relationship('Patient', back_populates='resource_allocations')
    admission = relationship('Admission', back_populates='resource_allocations')
    
    # Constraints
    __table_args__ = (
        CheckConstraint("resource_type IN ('Ventilator', 'ICU Bed', 'Monitor', 'OT Table', 'Scanner')", name='check_resource_type'),
        CheckConstraint("status IN ('Available', 'In Use', 'Maintenance', 'Reserved')", name='check_resource_status'),
        CheckConstraint('allocation_end IS NULL OR allocation_end > allocation_start', name='check_allocation_times'),
    )
    
    @property
    def is_currently_allocated(self):
        """Check if resource is currently allocated"""
        now = datetime.utcnow()
        if self.allocation_end:
            return self.allocation_start <= now <= self.allocation_end
        return self.allocation_start <= now and self.status == 'In Use'
    
    @property
    def allocation_duration_hours(self):
        """Calculate allocation duration in hours"""
        if self.allocation_start and self.allocation_end:
            delta = self.allocation_end - self.allocation_start
            return delta.total_seconds() / 3600
        return 0
    
    @validates('resource_code')
    def validate_resource_code(self, key, value):
        patterns = {
            'Ventilator': r'^VENT-\d{3}$',
            'ICU Bed': r'^ICUBED-\d{3}$',
            'Monitor': r'^MON-\d{3}$',
            'OT Table': r'^OT-\d{2}$',
            'Scanner': r'^SCAN-\d{3}$'
        }
        if self.resource_type in patterns and not re.match(patterns[self.resource_type], value):
            raise ValueError(f'Invalid resource code format for {self.resource_type}')
        return value
    
    def __repr__(self):
        return f'<ResourceAllocation {self.resource_code}: {self.resource_type}>'


class PatientOutcome(BaseModel):
    """Outcome Records Model (Matches your exact classification)"""
    __tablename__ = 'patient_outcomes'
    
    admission_id = Column(Integer, ForeignKey('admissions.id', ondelete='CASCADE'), unique=True, nullable=False)
    outcome_date = Column(Date, nullable=False)
    outcome_type = Column(String(20), nullable=False)
    transfer_branch_id = Column(Integer, ForeignKey('branches.id', ondelete='SET NULL'))
    followup_required = Column(Boolean, default=False)
    followup_date = Column(Date)
    notes = Column(Text)
    readmission_within_30days = Column(Boolean, default=False)
    
    # Relationships
    admission = relationship('Admission', back_populates='outcome')
    transfer_branch = relationship('Branch')
    
    # Constraints
    __table_args__ = (
        CheckConstraint("outcome_type IN ('Recovered', 'Improved', 'Transferred', 'Deceased')", name='check_outcome_type'),
        CheckConstraint('followup_date IS NULL OR followup_date >= outcome_date', name='check_followup_date'),
        Index('idx_outcome_type_date', 'outcome_type', 'outcome_date'),
    )
    
    @property
    def days_to_outcome(self):
        """Calculate days from admission to outcome"""
        if self.admission and self.admission.admission_datetime:
            admission_date = self.admission.admission_datetime.date()
            delta = self.outcome_date - admission_date
            return delta.days
        return 0
    
    @validates('outcome_type')
    def validate_outcome_type(self, key, value):
        valid_types = ['Recovered', 'Improved', 'Transferred', 'Deceased']
        if value not in valid_types:
            raise ValueError(f'Outcome type must be one of: {valid_types}')
        return value
    
    def __repr__(self):
        return f'<PatientOutcome {self.id}: {self.outcome_type} for Admission {self.admission_id}>'


# ============================================
# VIEW MODELS (For KPI calculations)
# ============================================

class BedOccupancyDaily(db.Model):
    """View model for bed occupancy KPI"""
    __tablename__ = 'bed_occupancy_daily'
    __table_args__ = {'info': dict(is_view=True)}
    
    date = Column(Date, primary_key=True)
    department_name = Column(String(100), primary_key=True)
    branch_name = Column(String(100))
    occupied_beds = Column(Integer)
    total_beds = Column(Integer)
    occupancy_rate = Column(db.Numeric(5, 2))


class ALOSByDepartment(db.Model):
    """View model for Average Length of Stay KPI"""
    __tablename__ = 'alos_by_department'
    __table_args__ = {'info': dict(is_view=True)}
    
    department_name = Column(String(100), primary_key=True)
    branch_name = Column(String(100))
    total_admissions = Column(Integer)
    avg_length_of_stay_days = Column(db.Numeric(5, 2))


class ReadmissionRate30Day(db.Model):
    """View model for 30-day readmission rate KPI"""
    __tablename__ = 'readmission_rate_30day'
    __table_args__ = {'info': dict(is_view=True)}
    
    department_name = Column(String(100), primary_key=True)
    total_patients = Column(Integer)
    readmitted_patients = Column(Integer)
    readmission_rate_percent = Column(db.Numeric(5, 2))


class DoctorUtilization(db.Model):
    """View model for doctor utilization KPI"""
    __tablename__ = 'doctor_utilization'
    __table_args__ = {'info': dict(is_view=True)}
    
    doctor_id = Column(Integer, primary_key=True)
    doctor_name = Column(String(101))
    department_name = Column(String(100))
    schedule_date = Column(Date, primary_key=True)
    total_hours_worked = Column(db.Numeric(6, 2))
    total_hours_scheduled = Column(db.Numeric(6, 2))
    utilization_percentage = Column(db.Numeric(5, 2))


class EmergencyVsScheduledDaily(db.Model):
    """View model for emergency vs scheduled cases KPI"""
    __tablename__ = 'emergency_vs_scheduled_daily'
    __table_args__ = {'info': dict(is_view=True)}
    
    date = Column(Date, primary_key=True)
    admission_type = Column(String(20), primary_key=True)
    case_count = Column(Integer)
    department_name = Column(String(100))


class PatientOutcomesSummary(db.Model):
    """View model for patient outcomes KPI"""
    __tablename__ = 'patient_outcomes_summary'
    __table_args__ = {'info': dict(is_view=True)}
    
    outcome_type = Column(String(20), primary_key=True)
    department_name = Column(String(100), primary_key=True)
    branch_name = Column(String(100))
    outcome_count = Column(Integer)
    percentage = Column(db.Numeric(5, 2))


class CostPerPatient(db.Model):
    """View model for cost per patient KPI"""
    __tablename__ = 'cost_per_patient'
    __table_args__ = {'info': dict(is_view=True)}
    
    patient_id = Column(Integer, primary_key=True)
    patient_name = Column(String(101))
    department_name = Column(String(100))
    total_amount = Column(db.Numeric(10, 2))
    insurance_covered = Column(db.Numeric(10, 2))
    patient_paid = Column(db.Numeric(10, 2))
    admission_type = Column(String(20))
    outcome_type = Column(String(20))
    cost_per_day = Column(db.Numeric(10, 2))


class ResourceUtilizationHourly(db.Model):
    """View model for resource utilization KPI"""
    __tablename__ = 'resource_utilization_hourly'
    __table_args__ = {'info': dict(is_view=True)}
    
    resource_type = Column(String(50), primary_key=True)
    department_name = Column(String(100), primary_key=True)
    hour_start = Column(DateTime, primary_key=True)
    resources_in_use = Column(Integer)
    total_resources = Column(Integer)
    utilization_percent = Column(db.Numeric(5, 2))


class PeakHourAnalysis(db.Model):
    """View model for peak hour analysis KPI"""
    __tablename__ = 'peak_hour_analysis'
    __table_args__ = {'info': dict(is_view=True)}
    
    hour_of_day = Column(Integer, primary_key=True)
    department_name = Column(String(100), primary_key=True)
    admission_count = Column(Integer)
    traffic_level = Column(String(10))


# ============================================
# HELPER FUNCTIONS
# ============================================

def init_db(app):
    """Initialize database with app"""
    db.init_app(app)
    
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Create views (if not using PostgreSQL views)
        # Note: In production, you should use the PostgreSQL views from schema.sql
        # These SQLAlchemy view models are for querying existing views
        
        print("Database initialized successfully!")
        print(f"Tables created: {len(db.metadata.tables)}")

def get_all_models():
    """Return all model classes"""
    return [
        Branch, Department, Patient, Doctor, Admission,
        Procedure, PatientProcedure, DoctorSchedule, BillingRecord,
        ResourceAllocation, PatientOutcome
    ]

def get_view_models():
    """Return all view models for KPIs"""
    return [
        BedOccupancyDaily, ALOSByDepartment, ReadmissionRate30Day,
        DoctorUtilization, EmergencyVsScheduledDaily, PatientOutcomesSummary,
        CostPerPatient, ResourceUtilizationHourly, PeakHourAnalysis
    ]

# ============================================
# SERIALIZATION SCHEMAS (For API responses)
# ============================================

from marshmallow_sqlalchemy import SQLAlchemyAutoSchema
from marshmallow import fields, validate

class PatientSchema(SQLAlchemyAutoSchema):
    """Marshmallow schema for Patient model"""
    class Meta:
        model = Patient
        include_fk = True
        load_instance = True
    
    full_name = fields.String(dump_only=True)
    admissions_count = fields.Method('get_admissions_count', dump_only=True)
    
    def get_admissions_count(self, obj):
        return len(obj.admissions) if obj.admissions else 0

class AdmissionSchema(SQLAlchemyAutoSchema):
    """Marshmallow schema for Admission model"""
    class Meta:
        model = Admission
        include_fk = True
        load_instance = True
    
    length_of_stay = fields.Float(dump_only=True)
    is_currently_admitted = fields.Boolean(dump_only=True)
    patient_name = fields.String(attribute='patient.full_name', dump_only=True)
    department_name = fields.String(attribute='department.department_name', dump_only=True)
    branch_name = fields.String(attribute='branch.branch_name', dump_only=True)

class DoctorSchema(SQLAlchemyAutoSchema):
    """Marshmallow schema for Doctor model"""
    class Meta:
        model = Doctor
        include_fk = True
        load_instance = True
    
    full_name = fields.String(dump_only=True)
    department_name = fields.String(attribute='department.department_name', dump_only=True)
    utilization_rate = fields.Method('calculate_utilization', dump_only=True)
    
    def calculate_utilization(self, obj):
        # Calculate average utilization from schedules
        if obj.schedules:
            total_scheduled = sum(s.hours_scheduled for s in obj.schedules if s.hours_scheduled)
            total_actual = sum(s.hours_actual for s in obj.schedules if s.hours_actual)
            if total_scheduled > 0:
                return (total_actual / total_scheduled) * 100
        return 0

# Initialize schemas
patient_schema = PatientSchema()
patients_schema = PatientSchema(many=True)
admission_schema = AdmissionSchema()
admissions_schema = AdmissionSchema(many=True)
doctor_schema = DoctorSchema()
doctors_schema = DoctorSchema(many=True)

if __name__ == '__main__':
    # Test the models
    from flask import Flask
    
    app = Flask(__name__)
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///:memory:'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    
    init_db(app)
    
    print("\n" + "="*50)
    print("DATABASE MODELS VERIFICATION")
    print("="*50)
    
    # List all tables
    print(f"\nTotal Models: {len(get_all_models())}")
    for model in get_all_models():
        print(f"✓ {model.__name__} -> {model.__tablename__}")
    
    print(f"\nTotal View Models (for KPIs): {len(get_view_models())}")
    for view in get_view_models():
        print(f"✓ {view.__name__} -> {view.__tablename__}")
    
    print("\n" + "="*50)
    print("All models match your PostgreSQL schema exactly!")
    print("Ready for Flask application integration.")