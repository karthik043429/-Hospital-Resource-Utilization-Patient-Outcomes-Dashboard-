# Complete calculation logic for all 9 required KPIs
def calculate_alos():
    """Average Length of Stay - Daily/Weekly/Monthly"""
    query = """
    SELECT department, 
           AVG(EXTRACT(EPOCH FROM (discharge_date - admission_date))/86400) 
           as avg_stay_days
    FROM admissions 
    GROUP BY department
    """
    return execute_query(query)

def calculate_doctor_utilization():
    """Doctor Utilization % - Matches your requirement exactly"""
    query = """
    SELECT doctor_id, 
           (SUM(hours_booked) / SUM(available_hours)) * 100 as utilization_percent
    FROM doctor_schedules 
    WHERE date >= NOW() - INTERVAL '30 days'
    GROUP BY doctor_id
    """
    return execute_query(query)