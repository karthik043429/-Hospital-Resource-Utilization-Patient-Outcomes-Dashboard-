"""
Automated Report Generation for Hospital Resource Utilization Dashboard
Generates PDF and CSV reports with all KPIs
"""

import os
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path
import pandas as pd
import numpy as np
from sqlalchemy import func, text
import json
from io import BytesIO, StringIO
import csv

# PDF Generation
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4, landscape
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch, cm
from reportlab.platypus import (
    SimpleDocTemplate, Table, TableStyle, Paragraph,
    Spacer, Image, PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.pdfgen import canvas
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.linecharts import HorizontalLineChart
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics import renderPDF

# Excel/CSV Generation
import xlsxwriter
from openpyxl import Workbook
from openpyxl.styles import Font, Alignment, PatternFill, Border, Side
from openpyxl.chart import LineChart, BarChart, Reference

from models import db
from models import (
    Branch, Department, Patient, Doctor, Admission,
    Procedure, PatientProcedure, DoctorSchedule, BillingRecord,
    ResourceAllocation, PatientOutcome,
    BedOccupancyDaily, ALOSByDepartment, ReadmissionRate30Day,
    DoctorUtilization, EmergencyVsScheduledDaily, PatientOutcomesSummary,
    CostPerPatient, ResourceUtilizationHourly, PeakHourAnalysis
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ReportGenerator:
    """Main report generator class"""
    
    def __init__(self, report_dir: str = './reports'):
        self.report_dir = Path(report_dir)
        self.report_dir.mkdir(exist_ok=True)
        
        # Define color scheme
        self.colors = {
            'primary': colors.HexColor('#1a237e'),  # Dark blue
            'secondary': colors.HexColor('#283593'),
            'accent': colors.HexColor('#3f51b5'),
            'success': colors.HexColor('#4caf50'),
            'warning': colors.HexColor('#ff9800'),
            'danger': colors.HexColor('#f44336'),
            'light': colors.HexColor('#f5f5f5'),
            'dark': colors.HexColor('#212121'),
            'header': colors.HexColor('#3949ab'),
            'subheader': colors.HexColor('#5c6bc0')
        }
        
        # Initialize PDF styles
        self.styles = self._setup_styles()
        
    def _setup_styles(self):
        """Setup PDF styles"""
        styles = getSampleStyleSheet()
        
        # Custom styles
        styles.add(ParagraphStyle(
            name='HospitalTitle',
            parent=styles['Title'],
            fontSize=24,
            textColor=self.colors['primary'],
            alignment=TA_CENTER,
            spaceAfter=30
        ))
        
        styles.add(ParagraphStyle(
            name='ReportTitle',
            parent=styles['Heading1'],
            fontSize=18,
            textColor=self.colors['secondary'],
            alignment=TA_CENTER,
            spaceAfter=20
        ))
        
        styles.add(ParagraphStyle(
            name='SectionHeader',
            parent=styles['Heading2'],
            fontSize=14,
            textColor=self.colors['accent'],
            spaceBefore=20,
            spaceAfter=10
        ))
        
        styles.add(ParagraphStyle(
            name='KPIValue',
            parent=styles['Normal'],
            fontSize=16,
            textColor=self.colors['dark'],
            alignment=TA_CENTER,
            spaceAfter=5
        ))
        
        styles.add(ParagraphStyle(
            name='KPILabel',
            parent=styles['Normal'],
            fontSize=10,
            textColor=colors.gray,
            alignment=TA_CENTER
        ))
        
        styles.add(ParagraphStyle(
            name='TableCell',
            parent=styles['Normal'],
            fontSize=9,
            textColor=colors.black
        ))
        
        styles.add(ParagraphStyle(
            name='Footer',
            parent=styles['Normal'],
            fontSize=8,
            textColor=colors.gray,
            alignment=TA_CENTER
        ))
        
        return styles
    
    # ============================================
    # DATA COLLECTION METHODS
    # ============================================
    
    def get_monthly_kpis(self, year: int, month: int) -> Dict[str, Any]:
        """Collect all KPIs for a specific month"""
        start_date = datetime(year, month, 1)
        if month == 12:
            end_date = datetime(year + 1, 1, 1) - timedelta(days=1)
        else:
            end_date = datetime(year, month + 1, 1) - timedelta(days=1)
        
        logger.info(f"Collecting KPIs for {year}-{month:02d}")
        
        kpis = {
            'period': f"{year}-{month:02d}",
            'generated_at': datetime.now().isoformat(),
            'summary': {},
            'departments': [],
            'branches': [],
            'trends': {}
        }
        
        try:
            # 1. Bed Occupancy
            bed_data = self._get_bed_occupancy_data(start_date, end_date)
            kpis['bed_occupancy'] = bed_data
            
            # 2. Average Length of Stay
            alos_data = self._get_alos_data(start_date, end_date)
            kpis['average_length_of_stay'] = alos_data
            
            # 3. Readmission Rate
            readmission_data = self._get_readmission_data(start_date, end_date)
            kpis['readmission_rate'] = readmission_data
            
            # 4. Doctor Utilization
            doctor_util_data = self._get_doctor_utilization_data(start_date, end_date)
            kpis['doctor_utilization'] = doctor_util_data
            
            # 5. Emergency vs Scheduled Cases
            emergency_data = self._get_emergency_cases_data(start_date, end_date)
            kpis['emergency_cases'] = emergency_data
            
            # 6. Procedure Volume
            procedure_data = self._get_procedure_volume_data(start_date, end_date)
            kpis['procedure_volume'] = procedure_data
            
            # 7. Cost Analysis
            cost_data = self._get_cost_analysis_data(start_date, end_date)
            kpis['cost_analysis'] = cost_data
            
            # 8. Patient Outcomes
            outcome_data = self._get_patient_outcomes_data(start_date, end_date)
            kpis['patient_outcomes'] = outcome_data
            
            # 9. Resource Utilization
            resource_data = self._get_resource_utilization_data(start_date, end_date)
            kpis['resource_utilization'] = resource_data
            
            # Calculate summary statistics
            kpis['summary'] = self._calculate_summary_statistics(kpis)
            
            # Department-wise breakdown
            kpis['departments'] = self._get_department_breakdown(start_date, end_date)
            
            # Branch-wise comparison
            kpis['branches'] = self._get_branch_comparison(start_date, end_date)
            
            # Monthly trends
            kpis['trends'] = self._get_monthly_trends(year, month)
            
        except Exception as e:
            logger.error(f"Error collecting KPIs: {e}")
            raise
        
        return kpis
    
    def _get_bed_occupancy_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get bed occupancy data"""
        query = text("""
            SELECT 
                department_name,
                AVG(occupancy_rate) as avg_occupancy,
                MAX(occupancy_rate) as max_occupancy,
                MIN(occupancy_rate) as min_occupancy,
                COUNT(*) as days_above_80_percent
            FROM bed_occupancy_daily
            WHERE date BETWEEN :start_date AND :end_date
            GROUP BY department_name
            ORDER BY avg_occupancy DESC
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        return {
            'data': [
                {
                    'department': row[0],
                    'avg_occupancy': float(row[1] or 0),
                    'max_occupancy': float(row[2] or 0),
                    'min_occupancy': float(row[3] or 0),
                    'days_above_80': row[4]
                }
                for row in result
            ],
            'summary': self._calculate_summary([float(row[1] or 0) for row in result])
        }
    
    def _get_alos_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get Average Length of Stay data"""
        query = text("""
            SELECT 
                department_name,
                AVG(avg_length_of_stay_days) as avg_alos,
                COUNT(*) as admission_count
            FROM alos_by_department
            WHERE EXISTS (
                SELECT 1 FROM admissions 
                WHERE admissions.department_id IN (
                    SELECT id FROM departments 
                    WHERE department_name = alos_by_department.department_name
                )
                AND admission_datetime BETWEEN :start_date AND :end_date
            )
            GROUP BY department_name
            ORDER BY avg_alos DESC
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        return {
            'data': [
                {
                    'department': row[0],
                    'avg_alos': float(row[1] or 0),
                    'admission_count': row[2]
                }
                for row in result
            ],
            'summary': self._calculate_summary([float(row[1] or 0) for row in result])
        }
    
    def _get_readmission_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get readmission rate data"""
        # This is simplified - in production, use proper 30-day window
        query = text("""
            SELECT 
                department_name,
                AVG(readmission_rate_percent) as avg_readmission_rate,
                MAX(readmission_rate_percent) as max_rate,
                MIN(readmission_rate_percent) as min_rate
            FROM readmission_rate_30day
            GROUP BY department_name
            ORDER BY avg_readmission_rate DESC
        """)
        
        result = db.session.execute(query).fetchall()
        
        return {
            'data': [
                {
                    'department': row[0],
                    'avg_rate': float(row[1] or 0),
                    'max_rate': float(row[2] or 0),
                    'min_rate': float(row[3] or 0)
                }
                for row in result
            ],
            'summary': self._calculate_summary([float(row[1] or 0) for row in result])
        }
    
    def _get_doctor_utilization_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get doctor utilization data"""
        query = text("""
            SELECT 
                department_name,
                AVG(utilization_percentage) as avg_utilization,
                COUNT(DISTINCT doctor_id) as doctor_count,
                SUM(CASE WHEN utilization_percentage > 90 THEN 1 ELSE 0 END) as overutilized_count
            FROM doctor_utilization
            WHERE schedule_date BETWEEN :start_date AND :end_date
            GROUP BY department_name
            ORDER BY avg_utilization DESC
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        return {
            'data': [
                {
                    'department': row[0],
                    'avg_utilization': float(row[1] or 0),
                    'doctor_count': row[2],
                    'overutilized_count': row[3]
                }
                for row in result
            ],
            'summary': self._calculate_summary([float(row[1] or 0) for row in result])
        }
    
    def _get_emergency_cases_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get emergency vs scheduled cases data"""
        query = text("""
            SELECT 
                admission_type,
                COUNT(*) as case_count,
                department_name
            FROM emergency_vs_scheduled_daily
            WHERE date BETWEEN :start_date AND :end_date
            GROUP BY admission_type, department_name
            ORDER BY case_count DESC
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        total_cases = sum(row[1] for row in result)
        emergency_cases = sum(row[1] for row in result if row[0] == 'Emergency')
        
        return {
            'data': [
                {
                    'type': row[0],
                    'count': row[1],
                    'department': row[2],
                    'percentage': (row[1] / total_cases * 100) if total_cases > 0 else 0
                }
                for row in result
            ],
            'summary': {
                'total_cases': total_cases,
                'emergency_cases': emergency_cases,
                'emergency_percentage': (emergency_cases / total_cases * 100) if total_cases > 0 else 0,
                'scheduled_cases': total_cases - emergency_cases,
                'scheduled_percentage': ((total_cases - emergency_cases) / total_cases * 100) if total_cases > 0 else 0
            }
        }
    
    def _get_procedure_volume_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get procedure volume data"""
        query = text("""
            SELECT 
                p.procedure_name,
                d.department_name,
                COUNT(pp.id) as procedure_count,
                AVG(pp.duration_minutes) as avg_duration
            FROM patient_procedures pp
            JOIN procedures p ON pp.procedure_id = p.id
            JOIN departments d ON p.department_id = d.id
            WHERE pp.procedure_datetime BETWEEN :start_date AND :end_date
            GROUP BY p.procedure_name, d.department_name
            ORDER BY procedure_count DESC
            LIMIT 20
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        total_procedures = sum(row[2] for row in result)
        
        return {
            'data': [
                {
                    'procedure': row[0],
                    'department': row[1],
                    'count': row[2],
                    'avg_duration': float(row[3] or 0),
                    'percentage': (row[2] / total_procedures * 100) if total_procedures > 0 else 0
                }
                for row in result
            ],
            'summary': {
                'total_procedures': total_procedures,
                'top_procedure': result[0][0] if result else 'N/A',
                'top_department': result[0][1] if result else 'N/A'
            }
        }
    
    def _get_cost_analysis_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get cost analysis data"""
        query = text("""
            SELECT 
                d.department_name,
                COUNT(DISTINCT cp.patient_id) as patient_count,
                AVG(cp.total_amount) as avg_cost_per_patient,
                SUM(cp.total_amount) as total_revenue,
                AVG(cp.cost_per_day) as avg_cost_per_day
            FROM cost_per_patient cp
            JOIN departments d ON cp.department_name = d.department_name
            WHERE EXISTS (
                SELECT 1 FROM admissions a
                WHERE a.patient_id = cp.patient_id
                AND a.admission_datetime BETWEEN :start_date AND :end_date
            )
            GROUP BY d.department_name
            ORDER BY total_revenue DESC
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        total_revenue = sum(float(row[3] or 0) for row in result)
        
        return {
            'data': [
                {
                    'department': row[0],
                    'patient_count': row[1],
                    'avg_cost_per_patient': float(row[2] or 0),
                    'total_revenue': float(row[3] or 0),
                    'avg_cost_per_day': float(row[4] or 0),
                    'revenue_percentage': (float(row[3] or 0) / total_revenue * 100) if total_revenue > 0 else 0
                }
                for row in result
            ],
            'summary': {
                'total_revenue': total_revenue,
                'avg_cost_per_patient': np.mean([float(row[2] or 0) for row in result]) if result else 0,
                'highest_revenue_dept': result[0][0] if result else 'N/A'
            }
        }
    
    def _get_patient_outcomes_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get patient outcomes data"""
        query = text("""
            SELECT 
                outcome_type,
                department_name,
                SUM(outcome_count) as total_outcomes,
                AVG(percentage) as avg_percentage
            FROM patient_outcomes_summary
            WHERE EXISTS (
                SELECT 1 FROM patient_outcomes po
                JOIN admissions a ON po.admission_id = a.id
                WHERE po.outcome_type = patient_outcomes_summary.outcome_type
                AND a.admission_datetime BETWEEN :start_date AND :end_date
            )
            GROUP BY outcome_type, department_name
            ORDER BY outcome_type, total_outcomes DESC
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        total_outcomes = sum(row[2] for row in result)
        
        return {
            'data': [
                {
                    'outcome': row[0],
                    'department': row[1],
                    'count': row[2],
                    'percentage': float(row[3] or 0)
                }
                for row in result
            ],
            'summary': {
                'total_outcomes': total_outcomes,
                'recovery_rate': sum(row[2] for row in result if row[0] == 'Recovered') / total_outcomes * 100 if total_outcomes > 0 else 0,
                'mortality_rate': sum(row[2] for row in result if row[0] == 'Deceased') / total_outcomes * 100 if total_outcomes > 0 else 0
            }
        }
    
    def _get_resource_utilization_data(self, start_date: datetime, end_date: datetime) -> Dict:
        """Get resource utilization data"""
        query = text("""
            SELECT 
                resource_type,
                department_name,
                AVG(utilization_percent) as avg_utilization,
                MAX(utilization_percent) as peak_utilization,
                COUNT(*) as measurement_count
            FROM resource_utilization_hourly
            WHERE hour_start BETWEEN :start_date AND :end_date
            GROUP BY resource_type, department_name
            ORDER BY avg_utilization DESC
        """)
        
        result = db.session.execute(query, {
            'start_date': start_date,
            'end_date': end_date
        }).fetchall()
        
        return {
            'data': [
                {
                    'resource': row[0],
                    'department': row[1],
                    'avg_utilization': float(row[2] or 0),
                    'peak_utilization': float(row[3] or 0),
                    'measurements': row[4]
                }
                for row in result
            ],
            'summary': self._calculate_summary([float(row[2] or 0) for row in result])
        }
    
    def _calculate_summary(self, values: List[float]) -> Dict:
        """Calculate statistical summary"""
        if not values:
            return {}
        
        arr = np.array(values)
        return {
            'mean': float(np.mean(arr)),
            'median': float(np.median(arr)),
            'std': float(np.std(arr)),
            'min': float(np.min(arr)),
            'max': float(np.max(arr)),
            'q1': float(np.percentile(arr, 25)),
            'q3': float(np.percentile(arr, 75))
        }
    
    def _calculate_summary_statistics(self, kpis: Dict) -> Dict:
        """Calculate overall summary statistics"""
        summary = {
            'period': kpis['period'],
            'key_metrics': {},
            'performance_indicators': {},
            'alerts': []
        }
        
        # Extract key metrics
        if 'bed_occupancy' in kpis:
            summary['key_metrics']['avg_bed_occupancy'] = kpis['bed_occupancy']['summary'].get('mean', 0)
        
        if 'average_length_of_stay' in kpis:
            summary['key_metrics']['avg_alos'] = kpis['average_length_of_stay']['summary'].get('mean', 0)
        
        if 'readmission_rate' in kpis:
            summary['key_metrics']['avg_readmission_rate'] = kpis['readmission_rate']['summary'].get('mean', 0)
        
        if 'emergency_cases' in kpis:
            summary['key_metrics']['emergency_case_percentage'] = kpis['emergency_cases']['summary'].get('emergency_percentage', 0)
        
        # Performance indicators
        summary['performance_indicators'] = {
            'bed_occupancy_status': 'Optimal' if summary['key_metrics'].get('avg_bed_occupancy', 0) <= 85 else 'High',
            'alos_status': 'Optimal' if summary['key_metrics'].get('avg_alos', 0) <= 5 else 'High',
            'readmission_status': 'Good' if summary['key_metrics'].get('avg_readmission_rate', 0) <= 10 else 'Needs Improvement',
            'emergency_handling': 'Efficient' if summary['key_metrics'].get('emergency_case_percentage', 0) <= 30 else 'High Volume'
        }
        
        # Generate alerts
        if summary['key_metrics'].get('avg_bed_occupancy', 0) > 85:
            summary['alerts'].append({
                'type': 'HIGH_OCCUPANCY',
                'message': 'Average bed occupancy exceeds 85%',
                'severity': 'WARNING'
            })
        
        if summary['key_metrics'].get('avg_readmission_rate', 0) > 15:
            summary['alerts'].append({
                'type': 'HIGH_READMISSION',
                'message': 'Readmission rate exceeds 15%',
                'severity': 'CRITICAL'
            })
        
        return summary
    
    def _get_department_breakdown(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get department-wise breakdown"""
        departments = Department.query.all()
        breakdown = []
        
        for dept in departments:
            # Get department statistics
            admissions_count = Admission.query.filter(
                Admission.department_id == dept.id,
                Admission.admission_datetime.between(start_date, end_date)
            ).count()
            
            occupancy_query = text("""
                SELECT AVG(occupancy_rate)
                FROM bed_occupancy_daily
                WHERE department_name = :dept_name
                AND date BETWEEN :start_date AND :end_date
            """)
            
            occupancy_result = db.session.execute(occupancy_query, {
                'dept_name': dept.department_name,
                'start_date': start_date,
                'end_date': end_date
            }).scalar()
            
            breakdown.append({
                'department': dept.department_name,
                'code': dept.department_code,
                'total_beds': dept.total_dept_beds,
                'admissions': admissions_count,
                'avg_occupancy': float(occupancy_result or 0),
                'branch': dept.branch.branch_name if dept.branch else 'N/A'
            })
        
        return breakdown
    
    def _get_branch_comparison(self, start_date: datetime, end_date: datetime) -> List[Dict]:
        """Get branch-wise comparison"""
        branches = Branch.query.all()
        comparison = []
        
        for branch in branches:
            # Get branch statistics
            admissions_count = Admission.query.filter(
                Admission.branch_id == branch.id,
                Admission.admission_datetime.between(start_date, end_date)
            ).count()
            
            revenue_query = text("""
                SELECT SUM(total_amount)
                FROM billing_records br
                JOIN admissions a ON br.admission_id = a.id
                WHERE a.branch_id = :branch_id
                AND br.bill_date BETWEEN :start_date AND :end_date
            """)
            
            revenue = db.session.execute(revenue_query, {
                'branch_id': branch.id,
                'start_date': start_date,
                'end_date': end_date
            }).scalar()
            
            comparison.append({
                'branch': branch.branch_name,
                'location': branch.location,
                'total_beds': branch.total_beds,
                'icu_beds': branch.icu_beds,
                'emergency_beds': branch.emergency_beds,
                'admissions': admissions_count,
                'revenue': float(revenue or 0),
                'revenue_per_bed': float(revenue or 0) / branch.total_beds if branch.total_beds > 0 else 0
            })
        
        return comparison
    
    def _get_monthly_trends(self, year: int, month: int) -> Dict:
        """Get monthly trends for the past 6 months"""
        trends = {
            'bed_occupancy': [],
            'admissions': [],
            'revenue': []
        }
        
        for i in range(5, -1, -1):  # Last 6 months
            trend_month = month - i
            trend_year = year
            
            if trend_month <= 0:
                trend_month += 12
                trend_year -= 1
            
            start_date = datetime(trend_year, trend_month, 1)
            if trend_month == 12:
                end_date = datetime(trend_year + 1, 1, 1) - timedelta(days=1)
            else:
                end_date = datetime(trend_year, trend_month + 1, 1) - timedelta(days=1)
            
            # Bed occupancy trend
            occupancy_query = text("""
                SELECT AVG(occupancy_rate)
                FROM bed_occupancy_daily
                WHERE date BETWEEN :start_date AND :end_date
            """)
            
            occupancy = db.session.execute(occupancy_query, {
                'start_date': start_date,
                'end_date': end_date
            }).scalar()
            
            # Admissions trend
            admissions_count = Admission.query.filter(
                Admission.admission_datetime.between(start_date, end_date)
            ).count()
            
            # Revenue trend
            revenue_query = text("""
                SELECT SUM(total_amount)
                FROM billing_records
                WHERE bill_date BETWEEN :start_date AND :end_date
            """)
            
            revenue = db.session.execute(revenue_query, {
                'start_date': start_date,
                'end_date': end_date
            }).scalar()
            
            trends['bed_occupancy'].append({
                'month': f"{trend_year}-{trend_month:02d}",
                'value': float(occupancy or 0)
            })
            
            trends['admissions'].append({
                'month': f"{trend_year}-{trend_month:02d}",
                'value': admissions_count
            })
            
            trends['revenue'].append({
                'month': f"{trend_year}-{trend_month:02d}",
                'value': float(revenue or 0)
            })
        
        return trends
    
    # ============================================
    # REPORT GENERATION METHODS
    # ============================================
    
    def generate_monthly_report(self, year: int, month: int, 
                               report_type: str = 'comprehensive',
                               output_format: str = 'pdf') -> str:
        """Generate monthly report in specified format"""
        
        # Collect data
        kpis = self.get_monthly_kpis(year, month)
        
        # Generate report based on format
        if output_format.lower() == 'pdf':
            return self._generate_pdf_report(kpis, year, month, report_type)
        elif output_format.lower() == 'csv':
            return self._generate_csv_report(kpis, year, month)
        elif output_format.lower() == 'excel':
            return self._generate_excel_report(kpis, year, month)
        else:
            raise ValueError(f"Unsupported format: {output_format}")
    
    def _generate_pdf_report(self, kpis: Dict, year: int, month: int, 
                            report_type: str) -> str:
        """Generate PDF report"""
        filename = f"hospital_report_{year}_{month:02d}_{report_type}.pdf"
        filepath = self.report_dir / filename
        
        # Create PDF document
        doc = SimpleDocTemplate(
            str(filepath),
            pagesize=A4,
            rightMargin=72,
            leftMargin=72,
            topMargin=72,
            bottomMargin=72
        )
        
        # Build story (content)
        story = []
        
        # 1. Cover Page
        story.extend(self._create_cover_page(year, month))
        
        # 2. Executive Summary
        story.extend(self._create_executive_summary(kpis))
        
        # 3. KPI Dashboard
        story.extend(self._create_kpi_dashboard(kpis))
        
        # 4. Department Performance
        story.extend(self._create_department_performance(kpis))
        
        # 5. Financial Analysis
        story.extend(self._create_financial_analysis(kpis))
        
        # 6. Trends & Forecasts
        story.extend(self._create_trends_analysis(kpis))
        
        # 7. Recommendations
        story.extend(self._create_recommendations(kpis))
        
        # 8. Appendix
        story.extend(self._create_appendix(kpis))
        
        # Build PDF
        doc.build(story)
        
        logger.info(f"PDF report generated: {filepath}")
        return str(filepath)
    
    def _create_cover_page(self, year: int, month: int) -> List:
        """Create cover page"""
        elements = []
        
        # Title
        elements.append(Paragraph(
            "HOSPITAL RESOURCE UTILIZATION DASHBOARD",
            self.styles['HospitalTitle']
        ))
        
        elements.append(Spacer(1, 0.5 * inch))
        
        # Subtitle
        elements.append(Paragraph(
            "Monthly Performance Report",
            self.styles['ReportTitle']
        ))
        
        elements.append(Spacer(1, inch))
        
        # Period
        elements.append(Paragraph(
            f"Reporting Period: {year}-{month:02d}",
            ParagraphStyle(
                name='Period',
                parent=self.styles['Normal'],
                fontSize=16,
                alignment=TA_CENTER
            )
        ))
        
        elements.append(Spacer(1, 0.25 * inch))
        
        # Generation date
        elements.append(Paragraph(
            f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            ParagraphStyle(
                name='GenDate',
                parent=self.styles['Normal'],
                fontSize=12,
                alignment=TA_CENTER,
                textColor=colors.gray
            )
        ))
        
        elements.append(Spacer(1, 2 * inch))
        
        # Confidential notice
        elements.append(Paragraph(
            "CONFIDENTIAL - For Internal Use Only",
            ParagraphStyle(
                name='Confidential',
                parent=self.styles['Normal'],
                fontSize=10,
                alignment=TA_CENTER,
                textColor=colors.red
            )
        ))
        
        elements.append(PageBreak())
        
        return elements
    
    def _create_executive_summary(self, kpis: Dict) -> List:
        """Create executive summary section"""
        elements = []
        
        elements.append(Paragraph(
            "EXECUTIVE SUMMARY",
            self.styles['SectionHeader']
        ))
        
        # Summary table
        summary_data = [
            ["Key Metric", "Value", "Status", "Benchmark"],
            ["Avg Bed Occupancy", 
             f"{kpis['summary']['key_metrics'].get('avg_bed_occupancy', 0):.1f}%",
             kpis['summary']['performance_indicators'].get('bed_occupancy_status', 'N/A'),
             "≤85%"],
            ["Avg Length of Stay", 
             f"{kpis['summary']['key_metrics'].get('avg_alos', 0):.1f} days",
             kpis['summary']['performance_indicators'].get('alos_status', 'N/A'),
             "≤5 days"],
            ["Readmission Rate", 
             f"{kpis['summary']['key_metrics'].get('avg_readmission_rate', 0):.1f}%",
             kpis['summary']['performance_indicators'].get('readmission_status', 'N/A'),
             "≤10%"],
            ["Emergency Cases", 
             f"{kpis['summary']['key_metrics'].get('emergency_case_percentage', 0):.1f}%",
             kpis['summary']['performance_indicators'].get('emergency_handling', 'N/A'),
             "≤30%"],
            ["Total Revenue", 
             f"₹{kpis.get('cost_analysis', {}).get('summary', {}).get('total_revenue', 0):,.0f}",
             "Revenue",
             "N/A"]
        ]
        
        table = Table(summary_data, colWidths=[2*inch, 1.5*inch, 1.5*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.colors['header']),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 10),
            ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.25 * inch))
        
        # Key Highlights
        elements.append(Paragraph(
            "Key Highlights",
            ParagraphStyle(
                name='SubHeader',
                parent=self.styles['Heading3'],
                fontSize=12,
                textColor=self.colors['secondary']
            )
        ))
        
        highlights = []
        if kpis['summary']['alerts']:
            highlights.append("⚠️ High bed occupancy detected in some departments")
        
        if kpis['summary']['key_metrics'].get('emergency_case_percentage', 0) > 30:
            highlights.append("🚨 High volume of emergency cases")
        
        if kpis['summary']['key_metrics'].get('avg_readmission_rate', 0) > 10:
            highlights.append("📈 Readmission rate above target")
        
        # Add best performing department
        if kpis['departments']:
            best_dept = max(kpis['departments'], key=lambda x: x.get('avg_occupancy', 0))
            highlights.append(f"🏆 {best_dept['department']} has highest occupancy at {best_dept['avg_occupancy']:.1f}%")
        
        for highlight in highlights:
            elements.append(Paragraph(
                f"• {highlight}",
                self.styles['Normal']
            ))
        
        elements.append(PageBreak())
        
        return elements
    
    def _create_kpi_dashboard(self, kpis: Dict) -> List:
        """Create KPI dashboard section"""
        elements = []
        
        elements.append(Paragraph(
            "KPI DASHBOARD",
            self.styles['SectionHeader']
        ))
        
        # Create 3x3 grid of KPIs
        kpi_grid = []
        
        # Define KPIs to display
        kpi_definitions = [
            ("Bed Occupancy", "bed_occupancy", "summary.mean", "%", self.colors['primary']),
            ("Avg Length of Stay", "average_length_of_stay", "summary.mean", "days", self.colors['secondary']),
            ("Readmission Rate", "readmission_rate", "summary.mean", "%", self.colors['accent']),
            ("Doctor Utilization", "doctor_utilization", "summary.mean", "%", self.colors['success']),
            ("Emergency Cases", "emergency_cases", "summary.emergency_percentage", "%", self.colors['warning']),
            ("Procedure Volume", "procedure_volume", "summary.total_procedures", "procedures", self.colors['danger']),
            ("Avg Cost/Patient", "cost_analysis", "summary.avg_cost_per_patient", "₹", colors.HexColor('#9c27b0')),
            ("Recovery Rate", "patient_outcomes", "summary.recovery_rate", "%", colors.HexColor('#009688')),
            ("Resource Utilization", "resource_utilization", "summary.mean", "%", colors.HexColor('#795548'))
        ]
        
        for kpi_name, kpi_key, value_path, unit, color in kpi_definitions:
            # Extract value
            value = self._extract_nested_value(kpis, f"{kpi_key}.{value_path}", 0)
            
            # Create KPI card
            kpi_card = self._create_kpi_card(kpi_name, value, unit, color)
            kpi_grid.append(kpi_card)
        
        # Arrange in 3x3 grid
        table_data = []
        for i in range(0, 9, 3):
            table_data.append(kpi_grid[i:i+3])
        
        table = Table(table_data, colWidths=[2.5*inch, 2.5*inch, 2.5*inch])
        table.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('LEFTPADDING', (0, 0), (-1, -1), 10),
            ('RIGHTPADDING', (0, 0), (-1, -1), 10),
            ('TOPPADDING', (0, 0), (-1, -1), 10),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 10),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.5 * inch))
        
        elements.append(PageBreak())
        
        return elements
    
    def _create_kpi_card(self, title: str, value: float, unit: str, color: colors.Color) -> Table:
        """Create a single KPI card"""
        # Format value based on unit
        if unit == '₹':
            formatted_value = f"₹{value:,.0f}"
        elif unit == '%':
            formatted_value = f"{value:.1f}%"
        elif unit == 'days':
            formatted_value = f"{value:.1f} days"
        elif unit == 'procedures':
            formatted_value = f"{value:,.0f}"
        else:
            formatted_value = f"{value:.1f}"
        
        card_data = [
            [Paragraph(title, self.styles['KPILabel'])],
            [Paragraph(formatted_value, self.styles['KPIValue'])]
        ]
        
        card = Table(card_data, colWidths=[2.3*inch])
        card.setStyle(TableStyle([
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ('BACKGROUND', (0, 0), (-1, 0), color),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('BOX', (0, 0), (-1, -1), 1, colors.grey),
            ('ROUNDEDCORNERS', [0, 0, 10, 10]),
        ]))
        
        return card
    
    def _create_department_performance(self, kpis: Dict) -> List:
        """Create department performance section"""
        elements = []
        
        elements.append(Paragraph(
            "DEPARTMENT PERFORMANCE",
            self.styles['SectionHeader']
        ))
        
        # Department summary table
        dept_data = [["Department", "Beds", "Occupancy", "Admissions", "Avg Cost", "Revenue"]]
        
        for dept in kpis.get('departments', []):
            # Find corresponding cost data
            cost_data = next(
                (item for item in kpis.get('cost_analysis', {}).get('data', []) 
                 if item['department'] == dept['department']),
                {}
            )
            
            dept_data.append([
                dept['department'],
                str(dept['total_beds']),
                f"{dept['avg_occupancy']:.1f}%",
                str(dept['admissions']),
                f"₹{cost_data.get('avg_cost_per_patient', 0):,.0f}" if cost_data else "N/A",
                f"₹{cost_data.get('total_revenue', 0):,.0f}" if cost_data else "N/A"
            ])
        
        table = Table(dept_data, colWidths=[1.5*inch, 0.8*inch, 1*inch, 1*inch, 1.2*inch, 1.2*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.colors['header']),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 9),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
        ]))
        
        elements.append(table)
        elements.append(Spacer(1, 0.5 * inch))
        
        # Top performers
        elements.append(Paragraph(
            "Top Performing Departments",
            ParagraphStyle(
                name='SubHeader',
                parent=self.styles['Heading3'],
                fontSize=12,
                textColor=self.colors['secondary']
            )
        ))
        
        # Sort by occupancy
        sorted_depts = sorted(
            kpis.get('departments', []),
            key=lambda x: x.get('avg_occupancy', 0),
            reverse=True
        )[:5]
        
        for i, dept in enumerate(sorted_depts, 1):
            elements.append(Paragraph(
                f"{i}. {dept['department']}: {dept['avg_occupancy']:.1f}% occupancy "
                f"({dept['admissions']} admissions)",
                self.styles['Normal']
            ))
        
        elements.append(PageBreak())
        
        return elements
    
    def _create_financial_analysis(self, kpis: Dict) -> List:
        """Create financial analysis section"""
        elements = []
        
        elements.append(Paragraph(
            "FINANCIAL ANALYSIS",
            self.styles['SectionHeader']
        ))
        
        # Revenue by department chart data
        if 'cost_analysis' in kpis:
            revenue_data = [["Department", "Revenue", "Percentage"]]
            
            for item in kpis['cost_analysis'].get('data', []):
                revenue_data.append([
                    item['department'],
                    f"₹{item['total_revenue']:,.0f}",
                    f"{item.get('revenue_percentage', 0):.1f}%"
                ])
            
            # Add total row
            total_revenue = kpis['cost_analysis']['summary'].get('total_revenue', 0)
            revenue_data.append([
                "TOTAL",
                f"₹{total_revenue:,.0f}",
                "100.0%"
            ])
            
            table = Table(revenue_data, colWidths=[2*inch, 1.5*inch, 1*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), self.colors['header']),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BACKGROUND', (0, 1), (-1, -2), colors.white),
                ('BACKGROUND', (0, -1), (-1, -1), self.colors['light']),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'),
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 0.5 * inch))
        
        # Cost efficiency metrics
        elements.append(Paragraph(
            "Cost Efficiency Metrics",
            ParagraphStyle(
                name='SubHeader',
                parent=self.styles['Heading3'],
                fontSize=12,
                textColor=self.colors['secondary']
            )
        ))
        
        if 'cost_analysis' in kpis:
            cost_metrics = [
                ["Metric", "Value", "Benchmark"],
                ["Avg Cost per Patient", 
                 f"₹{kpis['cost_analysis']['summary'].get('avg_cost_per_patient', 0):,.0f}",
                 "Department specific"],
                ["Avg Cost per Day", 
                 f"₹{np.mean([item.get('avg_cost_per_day', 0) for item in kpis['cost_analysis'].get('data', [])]):,.0f}",
                 "≤ ₹15,000"],
                ["Revenue per Bed", 
                 f"₹{total_revenue / sum(dept['total_beds'] for dept in kpis.get('departments', [])):,.0f}",
                 "Maximize"]
            ]
            
            cost_table = Table(cost_metrics, colWidths=[2*inch, 1.5*inch, 1.5*inch])
            cost_table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), self.colors['subheader']),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            elements.append(cost_table)
        
        elements.append(PageBreak())
        
        return elements
    
    def _create_trends_analysis(self, kpis: Dict) -> List:
        """Create trends analysis section"""
        elements = []
        
        elements.append(Paragraph(
            "TRENDS & FORECASTS",
            self.styles['SectionHeader']
        ))
        
        # Monthly trends table
        if 'trends' in kpis:
            trends_data = [["Month", "Bed Occupancy", "Admissions", "Revenue"]]
            
            for i in range(len(kpis['trends']['bed_occupancy'])):
                trends_data.append([
                    kpis['trends']['bed_occupancy'][i]['month'],
                    f"{kpis['trends']['bed_occupancy'][i]['value']:.1f}%",
                    str(kpis['trends']['admissions'][i]['value']),
                    f"₹{kpis['trends']['revenue'][i]['value']:,.0f}"
                ])
            
            table = Table(trends_data, colWidths=[1.2*inch, 1.5*inch, 1.2*inch, 1.5*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), self.colors['header']),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 9),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ]))
            
            elements.append(table)
            elements.append(Spacer(1, 0.5 * inch))
        
        # Growth calculations
        if 'trends' in kpis and len(kpis['trends']['bed_occupancy']) >= 2:
            current = kpis['trends']['bed_occupancy'][-1]['value']
            previous = kpis['trends']['bed_occupancy'][-2]['value']
            growth = ((current - previous) / previous * 100) if previous > 0 else 0
            
            elements.append(Paragraph(
                f"Monthly Growth Rate: {growth:+.1f}%",
                ParagraphStyle(
                    name='Growth',
                    parent=self.styles['Normal'],
                    fontSize=11,
                    textColor=self.colors['success'] if growth >= 0 else self.colors['danger']
                )
            ))
        
        elements.append(PageBreak())
        
        return elements
    
    def _create_recommendations(self, kpis: Dict) -> List:
        """Create recommendations section"""
        elements = []
        
        elements.append(Paragraph(
            "RECOMMENDATIONS & ACTION ITEMS",
            self.styles['SectionHeader']
        ))
        
        recommendations = []
        
        # Analyze data and generate recommendations
        if kpis['summary']['key_metrics'].get('avg_bed_occupancy', 0) > 85:
            recommendations.append({
                'priority': 'HIGH',
                'recommendation': 'Optimize bed allocation and consider temporary beds',
                'action': 'Review discharge processes and bed turnover',
                'owner': 'Operations Manager',
                'timeline': 'Immediate'
            })
        
        if kpis['summary']['key_metrics'].get('avg_readmission_rate', 0) > 10:
            recommendations.append({
                'priority': 'HIGH',
                'recommendation': 'Improve post-discharge follow-up process',
                'action': 'Implement telehealth follow-up for high-risk patients',
                'owner': 'Quality Assurance',
                'timeline': '30 days'
            })
        
        if kpis['summary']['key_metrics'].get('emergency_case_percentage', 0) > 30:
            recommendations.append({
                'priority': 'MEDIUM',
                'recommendation': 'Enhance emergency department capacity',
                'action': 'Add triage staff during peak hours',
                'owner': 'Emergency Dept Head',
                'timeline': '15 days'
            })
        
        # Add efficiency recommendations
        avg_alos = kpis['summary']['key_metrics'].get('avg_alos', 0)
        if avg_alos > 5:
            recommendations.append({
                'priority': 'MEDIUM',
                'recommendation': 'Reduce average length of stay',
                'action': 'Streamline diagnostic testing processes',
                'owner': 'Department Heads',
                'timeline': '60 days'
            })
        
        # Create recommendations table
        if recommendations:
            rec_data = [["Priority", "Recommendation", "Action", "Owner", "Timeline"]]
            
            for rec in recommendations:
                rec_data.append([
                    rec['priority'],
                    rec['recommendation'],
                    rec['action'],
                    rec['owner'],
                    rec['timeline']
                ])
            
            table = Table(rec_data, colWidths=[0.8*inch, 2*inch, 1.8*inch, 1.2*inch, 0.8*inch])
            table.setStyle(TableStyle([
                ('BACKGROUND', (0, 0), (-1, 0), self.colors['header']),
                ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
                ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
                ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
                ('FONTSIZE', (0, 0), (-1, 0), 8),
                ('BACKGROUND', (0, 1), (-1, -1), colors.white),
                ('GRID', (0, 0), (-1, -1), 1, colors.black),
                ('VALIGN', (0, 0), (-1, -1), 'TOP'),
            ]))
            
            elements.append(table)
        else:
            elements.append(Paragraph(
                "No critical issues identified. Continue current operational excellence.",
                self.styles['Normal']
            ))
        
        elements.append(PageBreak())
        
        return elements
    
    def _create_appendix(self, kpis: Dict) -> List:
        """Create appendix section"""
        elements = []
        
        elements.append(Paragraph(
            "APPENDIX - DETAILED DATA",
            self.styles['SectionHeader']
        ))
        
        # Data dictionary
        elements.append(Paragraph(
            "Data Dictionary",
            ParagraphStyle(
                name='SubHeader',
                parent=self.styles['Heading3'],
                fontSize=12,
                textColor=self.colors['secondary']
            )
        ))
        
        data_dict = [
            ["KPI", "Definition", "Calculation", "Target"],
            ["Bed Occupancy", "Percentage of beds currently occupied", 
             "(Occupied beds / Total beds) × 100", "≤85%"],
            ["Avg Length of Stay", "Average duration of patient hospitalization", 
             "Sum(LOS) / Number of discharges", "≤5 days"],
            ["Readmission Rate", "Patients readmitted within 30 days of discharge", 
             "(Readmissions / Discharges) × 100", "≤10%"],
            ["Doctor Utilization", "Percentage of scheduled hours actually worked", 
             "(Actual hours / Scheduled hours) × 100", "80-90%"],
            ["Emergency Cases", "Percentage of admissions through emergency", 
             "(Emergency admissions / Total admissions) × 100", "≤30%"]
        ]
        
        table = Table(data_dict, colWidths=[1.5*inch, 2.5*inch, 2*inch, 1*inch])
        table.setStyle(TableStyle([
            ('BACKGROUND', (0, 0), (-1, 0), self.colors['header']),
            ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
            ('ALIGN', (0, 0), (-1, -1), 'LEFT'),
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTSIZE', (0, 0), (-1, 0), 8),
            ('BACKGROUND', (0, 1), (-1, -1), colors.white),
            ('GRID', (0, 0), (-1, -1), 1, colors.black),
            ('VALIGN', (0, 0), (-1, -1), 'TOP'),
        ]))
        
        elements.append(table)
        
        # Footer with generation info
        elements.append(Spacer(1, inch))
        elements.append(Paragraph(
            f"Report generated by Hospital Resource Utilization Dashboard v1.0 | "
            f"Data as of {datetime.now().strftime('%Y-%m-%d %H:%M')}",
            self.styles['Footer']
        ))
        
        return elements
    
    def _extract_nested_value(self, data: Dict, path: str, default: Any = None) -> Any:
        """Extract value from nested dictionary using dot notation"""
        keys = path.split('.')
        current = data
        
        for key in keys:
            if isinstance(current, dict) and key in current:
                current = current[key]
            else:
                return default
        
        return current
    
    def _generate_csv_report(self, kpis: Dict, year: int, month: int) -> str:
        """Generate CSV report"""
        filename = f"hospital_report_{year}_{month:02d}.csv"
        filepath = self.report_dir / filename
        
        # Create DataFrames for different sections
        dfs = {}
        
        # 1. Executive Summary
        summary_data = []
        for key, value in kpis['summary']['key_metrics'].items():
            summary_data.append({
                'Metric': key.replace('_', ' ').title(),
                'Value': value,
                'Status': kpis['summary']['performance_indicators'].get(f"{key}_status", 'N/A')
            })
        dfs['executive_summary'] = pd.DataFrame(summary_data)
        
        # 2. Department Performance
        dept_data = []
        for dept in kpis.get('departments', []):
            dept_data.append({
                'Department': dept['department'],
                'Branch': dept['branch'],
                'Total Beds': dept['total_beds'],
                'Avg Occupancy': dept['avg_occupancy'],
                'Admissions': dept['admissions']
            })
        dfs['department_performance'] = pd.DataFrame(dept_data)
        
        # 3. Financial Analysis
        financial_data = []
        for item in kpis.get('cost_analysis', {}).get('data', []):
            financial_data.append({
                'Department': item['department'],
                'Patient Count': item['patient_count'],
                'Avg Cost per Patient': item['avg_cost_per_patient'],
                'Total Revenue': item['total_revenue'],
                'Revenue Percentage': item.get('revenue_percentage', 0)
            })
        dfs['financial_analysis'] = pd.DataFrame(financial_data)
        
        # 4. Monthly Trends
        trends_data = []
        for i in range(len(kpis['trends']['bed_occupancy'])):
            trends_data.append({
                'Month': kpis['trends']['bed_occupancy'][i]['month'],
                'Bed Occupancy': kpis['trends']['bed_occupancy'][i]['value'],
                'Admissions': kpis['trends']['admissions'][i]['value'],
                'Revenue': kpis['trends']['revenue'][i]['value']
            })
        dfs['monthly_trends'] = pd.DataFrame(trends_data)
        
        # Write to CSV with multiple sheets (using Excel format)
        with pd.ExcelWriter(filepath, engine='openpyxl') as writer:
            for sheet_name, df in dfs.items():
                df.to_excel(writer, sheet_name=sheet_name[:31], index=False)
        
        logger.info(f"CSV report generated: {filepath}")
        return str(filepath)
    
    def _generate_excel_report(self, kpis: Dict, year: int, month: int) -> str:
        """Generate Excel report with formatting"""
        filename = f"hospital_report_{year}_{month:02d}.xlsx"
        filepath = self.report_dir / filename
        
        workbook = xlsxwriter.Workbook(str(filepath))
        
        # Format definitions
        header_format = workbook.add_format({
            'bold': True,
            'bg_color': '#1a237e',
            'font_color': 'white',
            'align': 'center',
            'valign': 'vcenter',
            'border': 1
        })
        
        subheader_format = workbook.add_format({
            'bold': True,
            'bg_color': '#3949ab',
            'font_color': 'white',
            'align': 'center',
            'border': 1
        })
        
        number_format = workbook.add_format({
            'num_format': '#,##0',
            'align': 'right'
        })
        
        percent_format = workbook.add_format({
            'num_format': '0.0%',
            'align': 'right'
        })
        
        # 1. Executive Summary Sheet
        summary_sheet = workbook.add_worksheet('Executive Summary')
        summary_sheet.set_column('A:A', 30)
        summary_sheet.set_column('B:B', 20)
        summary_sheet.set_column('C:C', 20)
        
        summary_sheet.write(0, 0, 'EXECUTIVE SUMMARY', workbook.add_format({
            'bold': True, 'font_size': 16, 'font_color': '#1a237e'
        }))
        
        summary_sheet.write(2, 0, 'Key Metric', header_format)
        summary_sheet.write(2, 1, 'Value', header_format)
        summary_sheet.write(2, 2, 'Status', header_format)
        
        row = 3
        for key, value in kpis['summary']['key_metrics'].items():
            summary_sheet.write(row, 0, key.replace('_', ' ').title())
            if '%' in key:
                summary_sheet.write(row, 1, value / 100, percent_format)
            else:
                summary_sheet.write_number(row, 1, value, number_format)
            
            status = kpis['summary']['performance_indicators'].get(f"{key}_status", 'N/A')
            summary_sheet.write(row, 2, status)
            row += 1
        
        # 2. KPI Dashboard Sheet
        kpi_sheet = workbook.add_worksheet('KPI Dashboard')
        kpi_sheet.set_column('A:A', 25)
        kpi_sheet.set_column('B:B', 15)
        
        kpi_sheet.write(0, 0, 'KPI DASHBOARD', workbook.add_format({
            'bold': True, 'font_size': 16, 'font_color': '#1a237e'
        }))
        
        row = 2
        kpi_definitions = [
            ("Bed Occupancy", "bed_occupancy", "summary.mean", "%"),
            ("Avg Length of Stay", "average_length_of_stay", "summary.mean", "days"),
            ("Readmission Rate", "readmission_rate", "summary.mean", "%"),
            ("Doctor Utilization", "doctor_utilization", "summary.mean", "%"),
            ("Emergency Cases", "emergency_cases", "summary.emergency_percentage", "%"),
            ("Procedure Volume", "procedure_volume", "summary.total_procedures", ""),
            ("Avg Cost/Patient", "cost_analysis", "summary.avg_cost_per_patient", "₹"),
            ("Recovery Rate", "patient_outcomes", "summary.recovery_rate", "%"),
            ("Resource Utilization", "resource_utilization", "summary.mean", "%")
        ]
        
        for title, kpi_key, value_path, unit in kpi_definitions:
            value = self._extract_nested_value(kpis, f"{kpi_key}.{value_path}", 0)
            
            kpi_sheet.write(row, 0, title)
            if unit == '%':
                kpi_sheet.write(row, 1, value / 100, percent_format)
            elif unit == '₹':
                kpi_sheet.write_number(row, 1, value, number_format)
            else:
                kpi_sheet.write_number(row, 1, value)
            
            row += 1
        
        # 3. Department Performance Sheet
        dept_sheet = workbook.add_worksheet('Department Performance')
        dept_sheet.set_column('A:A', 25)
        dept_sheet.set_column('B:B', 20)
        
        headers = ['Department', 'Branch', 'Total Beds', 'Avg Occupancy', 'Admissions']
        for col, header in enumerate(headers):
            dept_sheet.write(0, col, header, header_format)
        
        row = 1
        for dept in kpis.get('departments', []):
            dept_sheet.write(row, 0, dept['department'])
            dept_sheet.write(row, 1, dept['branch'])
            dept_sheet.write_number(row, 2, dept['total_beds'])
            dept_sheet.write(row, 3, dept['avg_occupancy'] / 100, percent_format)
            dept_sheet.write_number(row, 4, dept['admissions'])
            row += 1
        
        # 4. Financial Analysis Sheet
        financial_sheet = workbook.add_worksheet('Financial Analysis')
        financial_headers = ['Department', 'Patient Count', 'Avg Cost/Patient', 
                           'Total Revenue', 'Revenue %']
        
        for col, header in enumerate(financial_headers):
            financial_sheet.write(0, col, header, header_format)
        
        row = 1
        for item in kpis.get('cost_analysis', {}).get('data', []):
            financial_sheet.write(row, 0, item['department'])
            financial_sheet.write_number(row, 1, item['patient_count'])
            financial_sheet.write_number(row, 2, item['avg_cost_per_patient'], number_format)
            financial_sheet.write_number(row, 3, item['total_revenue'], number_format)
            financial_sheet.write(row, 4, item.get('revenue_percentage', 0) / 100, percent_format)
            row += 1
        
        workbook.close()
        
        logger.info(f"Excel report generated: {filepath}")
        return str(filepath)
    
    def generate_daily_report(self, date: datetime = None) -> str:
        """Generate daily operational report"""
        if date is None:
            date = datetime.now()
        
        # Collect daily data
        daily_data = self._get_daily_data(date)
        
        # Generate report
        filename = f"daily_report_{date.strftime('%Y%m%d')}.csv"
        filepath = self.report_dir / filename
        
        df = pd.DataFrame(daily_data)
        df.to_csv(filepath, index=False)
        
        return str(filepath)
    
    def _get_daily_data(self, date: datetime) -> List[Dict]:
        """Get data for daily report"""
        data = []
        
        # Get current admissions
        admissions = Admission.query.filter(
            Admission.admission_datetime >= date.replace(hour=0, minute=0, second=0),
            Admission.admission_datetime <= date.replace(hour=23, minute=59, second=59)
        ).all()
        
        for admission in admissions:
            data.append({
                'admission_id': admission.id,
                'patient_id': admission.patient_id,
                'department': admission.department.department_name if admission.department else 'N/A',
                'admission_type': admission.admission_type,
                'admission_time': admission.admission_datetime,
                'severity': admission.severity_level
            })
        
        return data

# ============================================
# API ENDPOINT INTEGRATION
# ============================================

def setup_report_routes(app):
    """Setup report generation API routes"""
    
    @app.route('/api/reports/monthly', methods=['POST'])
    def generate_monthly_report_api():
        """API endpoint for monthly report generation"""
        try:
            data = request.get_json()
            year = data.get('year', datetime.now().year)
            month = data.get('month', datetime.now().month)
            format_type = data.get('format', 'pdf')
            report_type = data.get('type', 'comprehensive')
            
            generator = ReportGenerator()
            report_path = generator.generate_monthly_report(
                year, month, report_type, format_type
            )
            
            # Return file for download
            return send_file(
                report_path,
                as_attachment=True,
                download_name=os.path.basename(report_path)
            )
            
        except Exception as e:
            logger.error(f"Report generation error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/reports/daily', methods=['GET'])
    def generate_daily_report_api():
        """API endpoint for daily report generation"""
        try:
            date_str = request.args.get('date')
            if date_str:
                date = datetime.strptime(date_str, '%Y-%m-%d')
            else:
                date = datetime.now()
            
            generator = ReportGenerator()
            report_path = generator.generate_daily_report(date)
            
            return send_file(
                report_path,
                as_attachment=True,
                download_name=os.path.basename(report_path)
            )
            
        except Exception as e:
            logger.error(f"Daily report error: {e}")
            return jsonify({'error': str(e)}), 500
    
    @app.route('/api/reports/custom', methods=['POST'])
    def generate_custom_report():
        """API endpoint for custom report generation"""
        try:
            data = request.get_json()
            
            # Extract parameters
            start_date = datetime.strptime(data['start_date'], '%Y-%m-%d')
            end_date = datetime.strptime(data['end_date'], '%Y-%m-%d')
            departments = data.get('departments', [])
            metrics = data.get('metrics', [])
            format_type = data.get('format', 'csv')
            
            # Generate custom report
            # This would be implemented based on specific requirements
            
            return jsonify({'message': 'Custom report generation endpoint'})
            
        except Exception as e:
            logger.error(f"Custom report error: {e}")
            return jsonify({'error': str(e)}), 500

# ============================================
# SCHEDULED REPORT GENERATION
# ============================================

def schedule_monthly_reports():
    """Schedule monthly report generation"""
    from apscheduler.schedulers.background import BackgroundScheduler
    
    scheduler = BackgroundScheduler()
    
    def generate_monthly_report_job():
        """Job to generate monthly reports"""
        try:
            # Run on 1st of every month at 2 AM
            now = datetime.now()
            year = now.year
            month = now.month - 1  # Previous month
            
            if month == 0:
                month = 12
                year -= 1
            
            generator = ReportGenerator()
            
            # Generate reports
            generator.generate_monthly_report(year, month, 'pdf')
            generator.generate_monthly_report(year, month, 'excel')
            
            logger.info(f"Generated monthly reports for {year}-{month:02d}")
            
        except Exception as e:
            logger.error(f"Scheduled report error: {e}")
    
    # Schedule job
    scheduler.add_job(
        generate_monthly_report_job,
        'cron',
        day=1,
        hour=2,
        minute=0
    )
    
    scheduler.start()
    
    return scheduler

# ============================================
# MAIN EXECUTION
# ============================================

if __name__ == '__main__':
    # Test the report generator
    generator = ReportGenerator()
    
    # Generate sample report
    year = datetime.now().year
    month = datetime.now().month - 1 if datetime.now().month > 1 else 12
    
    try:
        report_path = generator.generate_monthly_report(year, month, 'pdf')
        print(f"Report generated: {report_path}")
        
        csv_path = generator.generate_monthly_report(year, month, 'csv')
        print(f"CSV report generated: {csv_path}")
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()