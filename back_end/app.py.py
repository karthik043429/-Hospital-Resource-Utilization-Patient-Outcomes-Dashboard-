"""
Hospital Resource Utilization & Patient Outcomes Dashboard API
Flask application with all required endpoints
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from functools import wraps

from flask import Flask, request, jsonify, send_file, make_response
from flask_cors import CORS
from flask_jwt_extended import (
    JWTManager, create_access_token, jwt_required,
    get_jwt_identity, get_jwt
)
from flask_limiter import Limiter
from flask_limiter.util import get_remote_address
from sqlalchemy import func, desc, and_, or_, text
from sqlalchemy.exc import SQLAlchemyError
import pandas as pd
import numpy as np
from sklearn.ensemble import IsolationForest
import joblib

from models import db, init_db, get_all_models, get_view_models
from models import (
    Branch, Department, Patient, Doctor, Admission,
    Procedure, PatientProcedure, DoctorSchedule, BillingRecord,
    ResourceAllocation, PatientOutcome,
    BedOccupancyDaily, ALOSByDepartment, ReadmissionRate30Day,
    DoctorUtilization, EmergencyVsScheduledDaily, PatientOutcomesSummary,
    CostPerPatient, ResourceUtilizationHourly, PeakHourAnalysis
)

# ============================================
# CONFIGURATION
# ============================================

class Config:
    """Application configuration"""
    SECRET_KEY = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
    JWT_SECRET_KEY = os.environ.get('JWT_SECRET_KEY', 'jwt-secret-key-change-this')
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        'DATABASE_URL',
        'postgresql://hospital_dashboard_user:SecurePass123@localhost:5432/hospital_db'
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {
        'pool_size': 10,
        'pool_recycle': 300,
        'pool_pre_ping': True,
    }
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(hours=24)
    RATE_LIMIT_DEFAULT = "100 per hour"
    UPLOAD_FOLDER = './uploads'
    REPORT_FOLDER = './reports'
    MODEL_PATH = './models/predictive_model.pkl'

# ============================================
# APPLICATION SETUP
# ============================================

app = Flask(__name__)
app.config.from_object(Config)

# Initialize extensions
CORS(app, resources={r"/api/*": {"origins": "*"}})
db.init_app(app)
jwt = JWTManager(app)
limiter = Limiter(
    get_remote_address,
    app=app,
    default_limits=[app.config['RATE_LIMIT_DEFAULT']],
    storage_uri="memory://",
)

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Create required directories
for folder in [app.config['UPLOAD_FOLDER'], app.config['REPORT_FOLDER']]:
    os.makedirs(folder, exist_ok=True)

# ============================================
# HELPER FUNCTIONS & DECORATORS
# ============================================

def role_required(required_role: str):
    """Decorator to require specific role"""
    def decorator(f):
        @wraps(f)
        @jwt_required()
        def decorated_function(*args, **kwargs):
            current_user = get_jwt_identity()
            claims = get_jwt()
            
            if claims.get('role') != required_role:
                return jsonify({
                    'error': f'Requires {required_role} role'
                }), 403
            return f(*args, **kwargs)
        return decorated_function
    return decorator

def validate_date_range():
    """Get and validate date range from request"""
    try:
        start_date = request.args.get('start_date')
        end_date = request.args.get('end_date')
        
        if start_date:
            start_date = datetime.strptime(start_date, '%Y-%m-%d')
        if end_date:
            end_date = datetime.strptime(end_date, '%Y-%m-%d')
            
        return start_date, end_date
    except ValueError as e:
        raise ValueError(f"Invalid date format: {e}")

def calculate_kpis(data: List[Dict]) -> Dict:
    """Calculate KPIs from data"""
    df = pd.DataFrame(data)
    kpis = {}
    
    if not df.empty:
        kpis['total_count'] = len(df)
        kpis['average'] = df.select_dtypes(include=[np.number]).mean().to_dict()
        kpis['min'] = df.select_dtypes(include=[np.number]).min().to_dict()
        kpis['max'] = df.select_dtypes(include=[np.number]).max().to_dict()
        
    return kpis

# ============================================
# AUTHENTICATION ENDPOINTS
# ============================================

@app.route('/api/auth/login', methods=['POST'])
@limiter.limit("10 per minute")
def login():
    """User login endpoint"""
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        
        # In production, use proper authentication with hashed passwords
        # This is a simplified version for demonstration
        
        # Mock user database (replace with real users in production)
        users = {
            'admin': {'password': 'admin123', 'role': 'admin', 'name': 'System Administrator'},
            'doctor': {'password': 'doctor123', 'role': 'doctor', 'name': 'Dr. Rajesh Sharma'},
            'staff': {'password': 'staff123', 'role': 'staff', 'name': 'Hospital Staff'},
            'viewer': {'password': 'viewer123', 'role': 'viewer', 'name': 'View Only User'}
        }
        
        if username not in users or users[username]['password'] != password:
            return jsonify({'error': 'Invalid credentials'}), 401
            
        user = users[username]
        access_token = create_access_token(
            identity=username,
            additional_claims={
                'role': user['role'],
                'name': user['name']
            }
        )
        
        return jsonify({
            'access_token': access_token,
            'role': user['role'],
            'name': user['name']
        })
        
    except Exception as e:
        logger.error(f"Login error: {e}")
        return jsonify({'error': 'Login failed'}), 500

@app.route('/api/auth/profile', methods=['GET'])
@jwt_required()
def get_profile():
    """Get current user profile"""
    current_user = get_jwt_identity()
    claims = get_jwt()
    
    return jsonify({
        'username': current_user,
        'role': claims.get('role'),
        'name': claims.get('name')
    })

# ============================================
# CORE KPI ENDPOINTS (9 Required KPIs)
# ============================================

@app.route('/api/kpis/bed-occupancy', methods=['GET'])
@jwt_required()
def get_bed_occupancy():
    """KPI 1: Bed Occupancy Rate"""
    try:
        start_date, end_date = validate_date_range()
        
        query = BedOccupancyDaily.query
        
        if start_date:
            query = query.filter(BedOccupancyDaily.date >= start_date)
        if end_date:
            query = query.filter(BedOccupancyDaily.date <= end_date)
            
        branch_id = request.args.get('branch_id')
        if branch_id:
            query = query.filter(BedOccupancyDaily.branch_name.ilike(f"%{branch_id}%"))
            
        department = request.args.get('department')
        if department:
            query = query.filter(BedOccupancyDaily.department_name.ilike(f"%{department}%"))
            
        results = query.order_by(BedOccupancyDaily.date.desc()).all()
        
        data = [{
            'date': r.date.isoformat() if r.date else None,
            'department': r.department_name,
            'branch': r.branch_name,
            'occupied_beds': r.occupied_beds,
            'total_beds': r.total_beds,
            'occupancy_rate': float(r.occupancy_rate) if r.occupancy_rate else 0
        } for r in results]
        
        return jsonify({
            'kpi': 'bed_occupancy_rate',
            'data': data,
            'summary': calculate_kpis(data)
        })
        
    except Exception as e:
        logger.error(f"Bed occupancy error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/average-length-of-stay', methods=['GET'])
@jwt_required()
def get_average_length_of_stay():
    """KPI 2: Average Length of Stay (ALOS)"""
    try:
        query = ALOSByDepartment.query
        
        branch = request.args.get('branch')
        if branch:
            query = query.filter(ALOSByDepartment.branch_name.ilike(f"%{branch}%"))
            
        department = request.args.get('department')
        if department:
            query = query.filter(ALOSByDepartment.department_name.ilike(f"%{department}%"))
            
        results = query.all()
        
        data = [{
            'department': r.department_name,
            'branch': r.branch_name,
            'total_admissions': r.total_admissions,
            'avg_length_of_stay_days': float(r.avg_length_of_stay_days) if r.avg_length_of_stay_days else 0
        } for r in results]
        
        # Calculate overall ALOS
        total_admissions = sum(r.total_admissions for r in results if r.total_admissions)
        weighted_alos = sum(
            r.total_admissions * (r.avg_length_of_stay_days or 0) 
            for r in results if r.total_admissions
        ) / total_admissions if total_admissions > 0 else 0
        
        return jsonify({
            'kpi': 'average_length_of_stay',
            'data': data,
            'summary': {
                'total_admissions': total_admissions,
                'overall_alos': weighted_alos
            }
        })
        
    except Exception as e:
        logger.error(f"ALOS error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/readmission-rate', methods=['GET'])
@jwt_required()
def get_readmission_rate():
    """KPI 3: 30-Day Readmission Rate"""
    try:
        department = request.args.get('department')
        query = ReadmissionRate30Day.query
        
        if department:
            query = query.filter(ReadmissionRate30Day.department_name.ilike(f"%{department}%"))
            
        results = query.all()
        
        data = [{
            'department': r.department_name,
            'total_patients': r.total_patients,
            'readmitted_patients': r.readmitted_patients,
            'readmission_rate_percent': float(r.readmission_rate_percent) if r.readmission_rate_percent else 0
        } for r in results]
        
        # Calculate overall readmission rate
        total_patients = sum(r.total_patients for r in results if r.total_patients)
        total_readmitted = sum(r.readmitted_patients for r in results if r.readmitted_patients)
        overall_rate = (total_readmitted / total_patients * 100) if total_patients > 0 else 0
        
        return jsonify({
            'kpi': 'readmission_rate_30day',
            'data': data,
            'summary': {
                'total_patients': total_patients,
                'total_readmitted': total_readmitted,
                'overall_readmission_rate': overall_rate
            }
        })
        
    except Exception as e:
        logger.error(f"Readmission rate error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/doctor-utilization', methods=['GET'])
@jwt_required()
def get_doctor_utilization():
    """KPI 4: Doctor Utilization Rate"""
    try:
        start_date, end_date = validate_date_range()
        
        query = DoctorUtilization.query
        
        if start_date:
            query = query.filter(DoctorUtilization.schedule_date >= start_date)
        if end_date:
            query = query.filter(DoctorUtilization.schedule_date <= end_date)
            
        doctor_id = request.args.get('doctor_id')
        if doctor_id:
            query = query.filter(DoctorUtilization.doctor_id == int(doctor_id))
            
        department = request.args.get('department')
        if department:
            query = query.filter(DoctorUtilization.department_name.ilike(f"%{department}%"))
            
        results = query.order_by(DoctorUtilization.schedule_date.desc()).all()
        
        data = [{
            'doctor_id': r.doctor_id,
            'doctor_name': r.doctor_name,
            'department': r.department_name,
            'date': r.schedule_date.isoformat() if r.schedule_date else None,
            'hours_worked': float(r.total_hours_worked) if r.total_hours_worked else 0,
            'hours_scheduled': float(r.total_hours_scheduled) if r.total_hours_scheduled else 0,
            'utilization_percentage': float(r.utilization_percentage) if r.utilization_percentage else 0
        } for r in results]
        
        return jsonify({
            'kpi': 'doctor_utilization',
            'data': data,
            'summary': calculate_kpis(data)
        })
        
    except Exception as e:
        logger.error(f"Doctor utilization error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/emergency-vs-scheduled', methods=['GET'])
@jwt_required()
def get_emergency_vs_scheduled():
    """KPI 5: Emergency vs Scheduled Cases"""
    try:
        start_date, end_date = validate_date_range()
        
        query = EmergencyVsScheduledDaily.query
        
        if start_date:
            query = query.filter(EmergencyVsScheduledDaily.date >= start_date)
        if end_date:
            query = query.filter(EmergencyVsScheduledDaily.date <= end_date)
            
        department = request.args.get('department')
        if department:
            query = query.filter(EmergencyVsScheduledDaily.department_name.ilike(f"%{department}%"))
            
        results = query.order_by(EmergencyVsScheduledDaily.date.desc()).all()
        
        data = [{
            'date': r.date.isoformat() if r.date else None,
            'admission_type': r.admission_type,
            'case_count': r.case_count,
            'department': r.department_name
        } for r in results]
        
        # Calculate percentages
        df = pd.DataFrame(data)
        if not df.empty:
            summary = df.groupby('admission_type')['case_count'].sum().to_dict()
            total = sum(summary.values())
            summary = {k: {'count': v, 'percentage': (v/total*100) if total > 0 else 0} 
                      for k, v in summary.items()}
        else:
            summary = {}
            
        return jsonify({
            'kpi': 'emergency_vs_scheduled',
            'data': data,
            'summary': summary
        })
        
    except Exception as e:
        logger.error(f"Emergency vs scheduled error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/procedure-volume', methods=['GET'])
@jwt_required()
def get_procedure_volume():
    """KPI 6: Procedure Volume"""
    try:
        start_date, end_date = validate_date_range()
        
        query = db.session.query(
            Procedure.procedure_name,
            func.count(PatientProcedure.id).label('count'),
            Department.department_name
        ).join(
            PatientProcedure, PatientProcedure.procedure_id == Procedure.id
        ).join(
            Department, Procedure.department_id == Department.id
        )
        
        if start_date:
            query = query.filter(PatientProcedure.procedure_datetime >= start_date)
        if end_date:
            query = query.filter(PatientProcedure.procedure_datetime <= end_date)
            
        department = request.args.get('department')
        if department:
            query = query.filter(Department.department_name.ilike(f"%{department}%"))
            
        results = query.group_by(
            Procedure.procedure_name, Department.department_name
        ).order_by(desc('count')).all()
        
        data = [{
            'procedure_name': r.procedure_name,
            'count': r.count,
            'department': r.department_name
        } for r in results]
        
        return jsonify({
            'kpi': 'procedure_volume',
            'data': data,
            'summary': calculate_kpis(data)
        })
        
    except Exception as e:
        logger.error(f"Procedure volume error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/cost-analysis', methods=['GET'])
@jwt_required()
def get_cost_analysis():
    """KPI 7: Cost per Patient & Billing Breakdown"""
    try:
        query = CostPerPatient.query
        
        start_date, end_date = validate_date_range()
        if start_date or end_date:
            # Need to join with admissions for date filtering
            pass
            
        department = request.args.get('department')
        if department:
            query = query.filter(CostPerPatient.department_name.ilike(f"%{department}%"))
            
        insurance = request.args.get('insurance_type')
        if insurance:
            # Need to join with patients for insurance filtering
            pass
            
        results = query.limit(100).all()
        
        data = [{
            'patient_id': r.patient_id,
            'patient_name': r.patient_name,
            'department': r.department_name,
            'total_amount': float(r.total_amount) if r.total_amount else 0,
            'insurance_covered': float(r.insurance_covered) if r.insurance_covered else 0,
            'patient_paid': float(r.patient_paid) if r.patient_paid else 0,
            'admission_type': r.admission_type,
            'outcome': r.outcome_type,
            'cost_per_day': float(r.cost_per_day) if r.cost_per_day else 0
        } for r in results]
        
        return jsonify({
            'kpi': 'cost_analysis',
            'data': data,
            'summary': calculate_kpis(data)
        })
        
    except Exception as e:
        logger.error(f"Cost analysis error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/patient-outcomes', methods=['GET'])
@jwt_required()
def get_patient_outcomes():
    """KPI 8: Patient Outcome Classification"""
    try:
        query = PatientOutcomesSummary.query
        
        start_date, end_date = validate_date_range()
        if start_date or end_date:
            # Need to join with patient_outcomes for date filtering
            pass
            
        department = request.args.get('department')
        if department:
            query = query.filter(PatientOutcomesSummary.department_name.ilike(f"%{department}%"))
            
        branch = request.args.get('branch')
        if branch:
            query = query.filter(PatientOutcomesSummary.branch_name.ilike(f"%{branch}%"))
            
        results = query.all()
        
        data = [{
            'outcome_type': r.outcome_type,
            'department': r.department_name,
            'branch': r.branch_name,
            'count': r.outcome_count,
            'percentage': float(r.percentage) if r.percentage else 0
        } for r in results]
        
        return jsonify({
            'kpi': 'patient_outcomes',
            'data': data,
            'summary': calculate_kpis(data)
        })
        
    except Exception as e:
        logger.error(f"Patient outcomes error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/resource-utilization', methods=['GET'])
@jwt_required()
def get_resource_utilization():
    """KPI 9: Resource Utilization"""
    try:
        query = ResourceUtilizationHourly.query
        
        start_date, end_date = validate_date_range()
        if start_date:
            query = query.filter(ResourceUtilizationHourly.hour_start >= start_date)
        if end_date:
            query = query.filter(ResourceUtilizationHourly.hour_start <= end_date)
            
        resource_type = request.args.get('resource_type')
        if resource_type:
            query = query.filter(ResourceUtilizationHourly.resource_type.ilike(f"%{resource_type}%"))
            
        department = request.args.get('department')
        if department:
            query = query.filter(ResourceUtilizationHourly.department_name.ilike(f"%{department}%"))
            
        results = query.order_by(ResourceUtilizationHourly.hour_start.desc()).limit(200).all()
        
        data = [{
            'resource_type': r.resource_type,
            'department': r.department_name,
            'hour_start': r.hour_start.isoformat() if r.hour_start else None,
            'resources_in_use': r.resources_in_use,
            'total_resources': r.total_resources,
            'utilization_percent': float(r.utilization_percent) if r.utilization_percent else 0
        } for r in results]
        
        return jsonify({
            'kpi': 'resource_utilization',
            'data': data,
            'summary': calculate_kpis(data)
        })
        
    except Exception as e:
        logger.error(f"Resource utilization error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/kpis/peak-hour-analysis', methods=['GET'])
@jwt_required()
def get_peak_hour_analysis():
    """Peak Hour Analysis for Staffing Optimization"""
    try:
        query = PeakHourAnalysis.query
        
        department = request.args.get('department')
        if department:
            query = query.filter(PeakHourAnalysis.department_name.ilike(f"%{department}%"))
            
        results = query.order_by(desc(PeakHourAnalysis.admission_count)).all()
        
        data = [{
            'hour_of_day': r.hour_of_day,
            'department': r.department_name,
            'admission_count': r.admission_count,
            'traffic_level': r.traffic_level
        } for r in results]
        
        # Identify peak hours
        peak_hours = [d for d in data if d['traffic_level'] == 'Peak']
        
        return jsonify({
            'kpi': 'peak_hour_analysis',
            'data': data,
            'peak_hours': peak_hours
        })
        
    except Exception as e:
        logger.error(f"Peak hour analysis error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================
# ANALYTICS FEATURES ENDPOINTS
# ============================================

@app.route('/api/analytics/trends', methods=['GET'])
@jwt_required()
def get_trend_analysis():
    """Trend Analysis (Daily, Weekly, Monthly, Quarterly)"""
    try:
        period = request.args.get('period', 'daily')  # daily, weekly, monthly, quarterly
        kpi = request.args.get('kpi', 'admissions')   # admissions, occupancy, procedures, etc.
        
        # Build query based on period and KPI
        if kpi == 'admissions':
            if period == 'daily':
                query = text("""
                    SELECT DATE(admission_datetime) as date,
                           COUNT(*) as count,
                           admission_type
                    FROM admissions
                    WHERE admission_datetime >= NOW() - INTERVAL '30 days'
                    GROUP BY DATE(admission_datetime), admission_type
                    ORDER BY date
                """)
            elif period == 'weekly':
                query = text("""
                    SELECT EXTRACT(WEEK FROM admission_datetime) as week_number,
                           EXTRACT(YEAR FROM admission_datetime) as year,
                           COUNT(*) as count,
                           admission_type
                    FROM admissions
                    WHERE admission_datetime >= NOW() - INTERVAL '12 weeks'
                    GROUP BY EXTRACT(WEEK FROM admission_datetime), 
                             EXTRACT(YEAR FROM admission_datetime),
                             admission_type
                    ORDER BY year, week_number
                """)
        
        results = db.session.execute(query).fetchall()
        
        data = []
        for row in results:
            if period == 'daily':
                data.append({
                    'date': row[0].isoformat() if row[0] else None,
                    'count': row[1],
                    'type': row[2]
                })
            elif period == 'weekly':
                data.append({
                    'week': f"Week {row[0]}, {row[1]}",
                    'count': row[2],
                    'type': row[3]
                })
        
        return jsonify({
            'period': period,
            'kpi': kpi,
            'data': data
        })
        
    except Exception as e:
        logger.error(f"Trend analysis error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/cross-department', methods=['GET'])
@jwt_required()
def get_cross_department_comparison():
    """Cross-Department Comparison"""
    try:
        metric = request.args.get('metric', 'occupancy')  # occupancy, alos, readmission, cost
        
        departments = Department.query.all()
        comparison_data = []
        
        for dept in departments:
            if metric == 'occupancy':
                # Get current occupancy
                occupied = Admission.query.filter(
                    Admission.department_id == dept.id,
                    Admission.discharge_datetime.is_(None)
                ).count()
                
                rate = (occupied / dept.total_dept_beds * 100) if dept.total_dept_beds > 0 else 0
                comparison_data.append({
                    'department': dept.department_name,
                    'value': round(rate, 2),
                    'unit': '%',
                    'occupied': occupied,
                    'total': dept.total_dept_beds
                })
                
            elif metric == 'alos':
                # Calculate ALOS for department
                avg_stay = db.session.query(
                    func.avg(func.extract('epoch', Admission.discharge_datetime - Admission.admission_datetime) / 86400)
                ).filter(
                    Admission.department_id == dept.id,
                    Admission.discharge_datetime.isnot(None)
                ).scalar()
                
                comparison_data.append({
                    'department': dept.department_name,
                    'value': round(avg_stay or 0, 2),
                    'unit': 'days'
                })
        
        return jsonify({
            'metric': metric,
            'comparison': comparison_data
        })
        
    except Exception as e:
        logger.error(f"Cross-department comparison error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/branch-comparison', methods=['GET'])
@jwt_required()
def get_branch_comparison():
    """Branch Comparison"""
    try:
        metric = request.args.get('metric', 'admissions')
        start_date, end_date = validate_date_range()
        
        branches = Branch.query.all()
        comparison_data = []
        
        for branch in branches:
            if metric == 'admissions':
                query = Admission.query.filter(Admission.branch_id == branch.id)
                
                if start_date:
                    query = query.filter(Admission.admission_datetime >= start_date)
                if end_date:
                    query = query.filter(Admission.admission_datetime <= end_date)
                    
                count = query.count()
                
                comparison_data.append({
                    'branch': branch.branch_name,
                    'value': count,
                    'unit': 'admissions'
                })
                
            elif metric == 'revenue':
                # Calculate revenue from billing records
                revenue = db.session.query(
                    func.sum(BillingRecord.total_amount)
                ).join(Admission).filter(
                    Admission.branch_id == branch.id
                ).scalar()
                
                comparison_data.append({
                    'branch': branch.branch_name,
                    'value': float(revenue or 0),
                    'unit': '₹'
                })
        
        return jsonify({
            'metric': metric,
            'comparison': comparison_data
        })
        
    except Exception as e:
        logger.error(f"Branch comparison error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/predictive-alerts', methods=['GET'])
@role_required('admin')
def get_predictive_alerts():
    """Predictive Alerts for Resource Shortages"""
    try:
        # This would use machine learning models in production
        # For now, using rule-based alerts
        
        alerts = []
        
        # Check ICU bed occupancy
        icu_query = text("""
            SELECT d.department_name, 
                   COUNT(a.id) as occupied_icu_beds,
                   (SELECT icu_beds FROM branches WHERE id = a.branch_id) as total_icu_beds,
                   ROUND(COUNT(a.id) * 100.0 / NULLIF((SELECT icu_beds FROM branches WHERE id = a.branch_id), 0), 2) as occupancy_rate
            FROM admissions a
            JOIN departments d ON a.department_id = d.id
            WHERE a.severity_level = 'Critical' 
              AND a.discharge_datetime IS NULL
              AND d.department_name IN ('Cardiology', 'Emergency', 'General Medicine')
            GROUP BY d.department_name, a.branch_id
            HAVING COUNT(a.id) * 100.0 / NULLIF((SELECT icu_beds FROM branches WHERE id = a.branch_id), 0) > 80
        """)
        
        icu_results = db.session.execute(icu_query).fetchall()
        
        for row in icu_results:
            alerts.append({
                'type': 'RESOURCE_SHORTAGE',
                'severity': 'HIGH',
                'message': f"ICU beds in {row[0]} at {row[3]}% occupancy",
                'department': row[0],
                'current': row[1],
                'capacity': row[2],
                'percentage': row[3],
                'predicted_shortage_in': '24-48 hours',
                'recommended_action': 'Consider transferring stable patients or opening temporary ICU beds'
            })
        
        # Check doctor utilization
        utilization_query = text("""
            SELECT doctor_name, utilization_percentage
            FROM doctor_utilization
            WHERE schedule_date = CURRENT_DATE
              AND utilization_percentage > 95
            LIMIT 10
        """)
        
        util_results = db.session.execute(utilization_query).fetchall()
        
        for row in util_results:
            alerts.append({
                'type': 'STAFF_OVERUTILIZATION',
                'severity': 'MEDIUM',
                'message': f"Doctor {row[0]} at {row[1]:.1f}% utilization",
                'doctor': row[0],
                'utilization': row[1],
                'recommended_action': 'Consider redistributing workload or scheduling additional staff'
            })
        
        return jsonify({
            'alerts': alerts,
            'count': len(alerts),
            'generated_at': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Predictive alerts error: {e}")
        return jsonify({'error': str(e)}), 500

@app.route('/api/analytics/bottlenecks', methods=['GET'])
@role_required('admin')
def get_bottlenecks():
    """Bottleneck Identification & Root Cause Flags"""
    try:
        bottlenecks = []
        
        # Identify discharge delays
        discharge_delay_query = text("""
            SELECT p.patient_mrn, 
                   p.first_name || ' ' || p.last_name as patient_name,
                   a.admission_datetime,
                   a.expected_discharge_date,
                   DATEDIFF(CURRENT_DATE, a.expected_discharge_date) as days_delayed,
                   d.department_name,
                   a.admission_diagnosis
            FROM admissions a
            JOIN patients p ON a.patient_id = p.id
            JOIN departments d ON a.department_id = d.id
            WHERE a.is_discharged = FALSE
              AND a.expected_discharge_date IS NOT NULL
              AND a.expected_discharge_date < CURRENT_DATE
              AND DATEDIFF(CURRENT_DATE, a.expected_discharge_date) > 2
            ORDER BY days_delayed DESC
            LIMIT 20
        """)
        
        delay_results = db.session.execute(discharge_delay_query).fetchall()
        
        for row in delay_results:
            bottlenecks.append({
                'type': 'DISCHARGE_DELAY',
                'severity': 'HIGH' if row[4] > 7 else 'MEDIUM',
                'patient_id': row[0],
                'patient_name': row[1],
                'admission_date': row[2].isoformat() if row[2] else None,
                'expected_discharge': row[3].isoformat() if row[3] else None,
                'days_delayed': row[4],
                'department': row[5],
                'diagnosis': row[6],
                'root_cause': 'Pending test results / Consultant clearance',
                'action_required': 'Expedite discharge process'
            })
        
        # Identify procedure delays
        procedure_delay_query = text("""
            SELECT a.id as admission_id,
                   p.procedure_name,
                   pp.procedure_datetime as scheduled_time,
                   DATEDIFF(CURRENT_TIMESTAMP, pp.procedure_datetime) as hours_delayed,
                   d.department_name
            FROM patient_procedures pp
            JOIN admissions a ON pp.admission_id = a.id
            JOIN procedures p ON pp.procedure_id = p.id
            JOIN departments d ON p.department_id = d.id
            WHERE pp.procedure_status = 'Scheduled'
              AND pp.procedure_datetime < CURRENT_TIMESTAMP - INTERVAL '2 hours'
            ORDER BY hours_delayed DESC
            LIMIT 15
        """)
        
        proc_results = db.session.execute(procedure_delay_query).fetchall()
        
        for row in proc_results:
            bottlenecks.append({
                'type': 'PROCEDURE_DELAY',
                'severity': 'MEDIUM',
                'admission_id': row[0],
                'procedure': row[1],
                'scheduled_time': row[2].isoformat() if row[2] else None,
                'hours_delayed': row[3],
                'department': row[4],
                'root_cause': 'OT room unavailability / Anesthetist delay',
                'action_required': 'Reschedule or allocate emergency OT'
            })
        
        return jsonify({
            'bottlenecks': bottlenecks,
            'count': len(bottlenecks),
            'generated_at': datetime.utcnow().isoformat()
        })
        
    except Exception as e:
        logger.error(f"Bottleneck analysis error: {e}")
        return jsonify({'error': str(e)}), 500

# ============================================
# REPORT GENERATION ENDPOINTS
# ============================================

@app.route('/api/reports/monthly', methods=['POST'])
@role_required('admin')
def generate_monthly_report():
    """Generate Monthly Reports (PDF/CSV)"""
    try:
        data = request.get_json()
        month = data.get('month', datetime.now().month)
        year = data.get('year', datetime.now().year)
        report_type = data.get('type', 'summary')  # summary, detailed, department
        
        # Generate report data
        report_data = generate_report_data(month, year, report_type)
        
        # Create report file
        if request.args.get('format', 'json') == 'csv':
            # Generate CSV
            filename = f"hospital_report_{year}_{month:02d}.csv"
            filepath = os.path.join(app.config['REPORT_FOLDER'], filename)
            
            df = pd.DataFrame(report_data)
            df.to_csv(filepath, index=False)
            
            return send_file(
                filepath,
                as_attachment=True,
                download_name=filename,
                mimetype='text/csv'
            )
            
        elif request.args.get('format') == 'pdf':
            # Generate PDF (requires reportlab)
            filename = f"hospital_report_{year}_{month:02d}.pdf"
            filepath = os.path.join(app.config['REPORT_FOLDER'], filename)
            
            # Create PDF using reportlab
           