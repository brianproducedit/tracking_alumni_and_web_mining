from fastapi import APIRouter, Depends, HTTPException, Query, Response
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session
from sqlalchemy import and_, or_, desc, func
from datetime import datetime, timedelta
from typing import Optional, List, Dict, Any
import csv
import io
import json
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
import pandas as pd

from app.core.database import get_db
from app.core.auth import get_current_active_user, require_admin
from app.models.models import (
    User, Alumni, Vehicle, AuditLog, WebScrapingLog, 
    UserAuditLog, EventRegistration, Event
)
from app.models.schemas import UserResponse

router = APIRouter()

@router.get("/audit-logs/csv")
async def export_audit_logs_csv(
    start_date: Optional[datetime] = Query(None, description="Start date for export"),
    end_date: Optional[datetime] = Query(None, description="End date for export"),
    user_id: Optional[int] = Query(None, description="Filter by specific user ID"),
    action: Optional[str] = Query(None, description="Filter by specific action"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Export audit logs to CSV format"""
    
    # Build query
    query = db.query(AuditLog).order_by(desc(AuditLog.timestamp))
    
    if start_date:
        query = query.filter(AuditLog.timestamp >= start_date)
    if end_date:
        query = query.filter(AuditLog.timestamp <= end_date)
    if user_id:
        query = query.filter(AuditLog.user_id == user_id)
    if action:
        query = query.filter(AuditLog.action == action)
    
    # Get data
    audit_logs = query.limit(10000).all()  # Limit to prevent memory issues
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write headers
    writer.writerow([
        'ID', 'Timestamp', 'Username', 'User Role', 'Action', 'Resource Type',
        'Resource ID', 'Description', 'IP Address', 'User Agent', 
        'Request Method', 'Request Path', 'Response Status', 'Success',
        'Duration (ms)', 'Error Message'
    ])
    
    # Write data rows
    for log in audit_logs:
        writer.writerow([
            log.id,
            log.timestamp.isoformat() if log.timestamp else '',
            log.username or '',
            log.user_role or '',
            log.action or '',
            log.resource_type or '',
            log.resource_id or '',
            log.description or '',
            log.ip_address or '',
            log.user_agent or '',
            log.request_method or '',
            log.request_path or '',
            log.response_status or '',
            log.success,
            log.duration_ms or '',
            log.error_message or ''
        ])
    
    # Create response
    output.seek(0)
    filename = f"audit_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/alumni/csv")
async def export_alumni_csv(
    graduation_year: Optional[int] = Query(None, description="Filter by graduation year"),
    department: Optional[str] = Query(None, description="Filter by department"),
    include_contacts: bool = Query(True, description="Include contact information"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Export alumni data to CSV format"""
    
    # Build query
    query = db.query(Alumni).order_by(Alumni.last_name, Alumni.first_name)
    
    if graduation_year:
        query = query.filter(Alumni.graduation_year == graduation_year)
    if department:
        query = query.filter(Alumni.department.ilike(f"%{department}%"))
    
    # Get data
    alumni = query.all()
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write headers
    headers = [
        'ID', 'Registration Number', 'First Name', 'Last Name', 'Middle Name',
        'Graduation Year', 'Degree', 'Department', 'Faculty', 'GPA'
    ]
    
    if include_contacts:
        headers.extend([
            'Email', 'Phone', 'Address', 'City', 'Country',
            'Current Job Title', 'Current Company', 'Industry', 'LinkedIn URL'
        ])
    
    headers.extend(['Created At', 'Updated At'])
    writer.writerow(headers)
    
    # Write data rows
    for alumnus in alumni:
        row = [
            alumnus.id,
            alumnus.reg_number,
            alumnus.first_name,
            alumnus.last_name,
            alumnus.middle_name or '',
            alumnus.graduation_year,
            alumnus.degree,
            alumnus.department,
            alumnus.faculty,
            alumnus.gpa or ''
        ]
        
        if include_contacts:
            row.extend([
                alumnus.email or '',
                alumnus.phone or '',
                alumnus.address or '',
                alumnus.city or '',
                alumnus.country or '',
                alumnus.current_job_title or '',
                alumnus.current_company or '',
                alumnus.industry or '',
                alumnus.linkedin_url or ''
            ])
        
        row.extend([
            alumnus.created_at.isoformat() if alumnus.created_at else '',
            alumnus.updated_at.isoformat() if alumnus.updated_at else ''
        ])
        
        writer.writerow(row)
    
    # Create response
    output.seek(0)
    filename = f"alumni_data_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/alumni/excel")
async def export_alumni_excel(
    graduation_year: Optional[int] = Query(None, description="Filter by graduation year"),
    department: Optional[str] = Query(None, description="Filter by department"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Export alumni data to Excel format with multiple sheets"""
    
    # Build query
    query = db.query(Alumni).order_by(Alumni.last_name, Alumni.first_name)
    
    if graduation_year:
        query = query.filter(Alumni.graduation_year == graduation_year)
    if department:
        query = query.filter(Alumni.department.ilike(f"%{department}%"))
    
    # Get data
    alumni = query.all()
    
    # Create Excel file in memory
    output = io.BytesIO()
    
    with pd.ExcelWriter(output, engine='xlsxwriter') as writer:
        # Alumni data sheet
        alumni_data = []
        for alumnus in alumni:
            alumni_data.append({
                'ID': alumnus.id,
                'Registration Number': alumnus.reg_number,
                'First Name': alumnus.first_name,
                'Last Name': alumnus.last_name,
                'Middle Name': alumnus.middle_name,
                'Graduation Year': alumnus.graduation_year,
                'Degree': alumnus.degree,
                'Department': alumnus.department,
                'Faculty': alumnus.faculty,
                'GPA': alumnus.gpa,
                'Email': alumnus.email,
                'Phone': alumnus.phone,
                'Address': alumnus.address,
                'City': alumnus.city,
                'Country': alumnus.country,
                'Current Job Title': alumnus.current_job_title,
                'Current Company': alumnus.current_company,
                'Industry': alumnus.industry,
                'LinkedIn URL': alumnus.linkedin_url,
                'Created At': alumnus.created_at.replace(tzinfo=None) if alumnus.created_at else None,
                'Updated At': alumnus.updated_at.replace(tzinfo=None) if alumnus.updated_at else None
            })
        
        df_alumni = pd.DataFrame(alumni_data)
        df_alumni.to_excel(writer, sheet_name='Alumni Data', index=False)
        
        # Summary statistics sheet
        summary_data = {
            'Total Alumni': [len(alumni)],
            'Graduation Years': [f"{min(a.graduation_year for a in alumni)} - {max(a.graduation_year for a in alumni)}"],
            'Departments': [len(set(a.department for a in alumni))],
            'Countries': [len(set(a.country for a in alumni if a.country))],
            'With Email': [sum(1 for a in alumni if a.email)],
            'With Phone': [sum(1 for a in alumni if a.phone)],
            'With LinkedIn': [sum(1 for a in alumni if a.linkedin_url)],
            'Export Date': [datetime.now().strftime('%Y-%m-%d %H:%M:%S')]
        }
        
        df_summary = pd.DataFrame(summary_data)
        df_summary.to_excel(writer, sheet_name='Summary', index=False)
        
        # Department breakdown sheet
        dept_stats = {}
        for alumnus in alumni:
            dept = alumnus.department
            if dept not in dept_stats:
                dept_stats[dept] = 0
            dept_stats[dept] += 1
        
        df_departments = pd.DataFrame([
            {'Department': dept, 'Count': count}
            for dept, count in sorted(dept_stats.items(), key=lambda x: x[1], reverse=True)
        ])
        df_departments.to_excel(writer, sheet_name='Department Breakdown', index=False)
    
    output.seek(0)
    filename = f"alumni_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    
    return StreamingResponse(
        output,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/system-report/pdf")
async def export_system_report_pdf(
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Generate a comprehensive system report in PDF format"""
    
    # Collect system statistics
    total_users = db.query(User).count()
    total_alumni = db.query(Alumni).count()
    total_vehicles = db.query(Vehicle).count()
    
    # Recent activity (last 7 days)
    seven_days_ago = datetime.utcnow() - timedelta(days=7)
    recent_actions = db.query(AuditLog).filter(
        AuditLog.timestamp >= seven_days_ago
    ).count()
    
    # Top departments
    dept_stats = db.query(
        Alumni.department,
        func.count(Alumni.id).label('count')
    ).group_by(Alumni.department).order_by(desc('count')).limit(5).all()
    
    # Recent users
    recent_users = db.query(User).order_by(desc(User.created_at)).limit(5).all()
    
    # Create PDF
    output = io.BytesIO()
    doc = SimpleDocTemplate(output, pagesize=letter)
    styles = getSampleStyleSheet()
    story = []
    
    # Title
    title_style = ParagraphStyle(
        'CustomTitle',
        parent=styles['Heading1'],
        fontSize=24,
        spaceAfter=30,
        alignment=1  # Center alignment
    )
    story.append(Paragraph("Alumni Tracking System Report", title_style))
    story.append(Spacer(1, 20))
    
    # Report metadata
    story.append(Paragraph(f"Generated on: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", styles['Normal']))
    story.append(Paragraph(f"Generated by: {current_user.full_name} ({current_user.username})", styles['Normal']))
    story.append(Spacer(1, 20))
    
    # System Overview
    story.append(Paragraph("System Overview", styles['Heading2']))
    overview_data = [
        ['Metric', 'Value'],
        ['Total Users', str(total_users)],
        ['Total Alumni', str(total_alumni)],
        ['Total Vehicles', str(total_vehicles)],
        ['Recent Actions (7 days)', str(recent_actions)]
    ]
    
    overview_table = Table(overview_data)
    overview_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 14),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(overview_table)
    story.append(Spacer(1, 20))
    
    # Top Departments
    story.append(Paragraph("Top Departments by Alumni Count", styles['Heading2']))
    dept_data = [['Department', 'Alumni Count']]
    for dept in dept_stats:
        dept_data.append([dept.department, str(dept.count)])
    
    dept_table = Table(dept_data)
    dept_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 12),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(dept_table)
    story.append(Spacer(1, 20))
    
    # Recent Users
    story.append(Paragraph("Recently Added Users", styles['Heading2']))
    user_data = [['Username', 'Full Name', 'Role', 'Created At']]
    for user in recent_users:
        user_data.append([
            user.username,
            user.full_name,
            user.role,
            user.created_at.strftime('%Y-%m-%d') if user.created_at else 'N/A'
        ])
    
    user_table = Table(user_data)
    user_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.grey),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.whitesmoke),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 10),
        ('BOTTOMPADDING', (0, 0), (-1, 0), 12),
        ('BACKGROUND', (0, 1), (-1, -1), colors.beige),
        ('GRID', (0, 0), (-1, -1), 1, colors.black)
    ]))
    story.append(user_table)
    
    # Build PDF
    doc.build(story)
    output.seek(0)
    
    filename = f"system_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pdf"
    
    return StreamingResponse(
        output,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/web-mining/csv")
async def export_web_mining_logs_csv(
    start_date: Optional[datetime] = Query(None, description="Start date for export"),
    end_date: Optional[datetime] = Query(None, description="End date for export"),
    source_type: Optional[str] = Query(None, description="Filter by source type"),
    success_only: bool = Query(False, description="Export only successful scraping attempts"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Export web mining logs to CSV format"""
    
    # Build query
    query = db.query(WebScrapingLog).order_by(desc(WebScrapingLog.scraping_date))
    
    if start_date:
        query = query.filter(WebScrapingLog.scraping_date >= start_date)
    if end_date:
        query = query.filter(WebScrapingLog.scraping_date <= end_date)
    if source_type:
        query = query.filter(WebScrapingLog.source_type == source_type)
    if success_only:
        query = query.filter(WebScrapingLog.success == True)
    
    # Get data
    logs = query.limit(10000).all()  # Limit to prevent memory issues
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write headers
    writer.writerow([
        'ID', 'Alumni ID', 'Source URL', 'Source Type', 'Scraping Date',
        'Success', 'Error Message', 'Requests Made', 'Data Extracted'
    ])
    
    # Write data rows
    for log in logs:
        data_extracted = ''
        if log.data_extracted:
            # Convert JSON to string for CSV
            data_extracted = json.dumps(log.data_extracted) if isinstance(log.data_extracted, dict) else str(log.data_extracted)
        
        writer.writerow([
            log.id,
            log.alumni_id,
            log.source_url,
            log.source_type,
            log.scraping_date.isoformat() if log.scraping_date else '',
            log.success,
            log.error_message or '',
            log.requests_made,
            data_extracted
        ])
    
    # Create response
    output.seek(0)
    filename = f"web_mining_logs_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )

@router.get("/users/csv")
async def export_users_csv(
    user_ids: Optional[str] = Query(None, description="Comma-separated list of user IDs to export"),
    current_user: UserResponse = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Export users to CSV format"""
    
    # Build query
    query = db.query(User).order_by(User.created_at)
    
    if user_ids:
        try:
            # Parse comma-separated user IDs
            id_list = [int(id.strip()) for id in user_ids.split(',') if id.strip()]
            if id_list:
                query = query.filter(User.id.in_(id_list))
        except ValueError:
            raise HTTPException(status_code=400, detail="Invalid user_ids format")
    
    # Get data
    users = query.all()
    
    # Create CSV content
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    writer.writerow([
        'ID', 'Username', 'Email', 'Full Name', 'Role', 
        'Is Active', 'Created At', 'Updated At'
    ])
    
    # Write data
    for user in users:
        writer.writerow([
            user.id,
            user.username,
            user.email,
            user.full_name,
            user.role,
            user.is_active,
            user.created_at.isoformat() if user.created_at else '',
            user.updated_at.isoformat() if user.updated_at else ''
        ])
    
    # Create response
    output.seek(0)
    filename = f"users_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv"
    
    return StreamingResponse(
        io.BytesIO(output.getvalue().encode('utf-8')),
        media_type="text/csv",
        headers={"Content-Disposition": f"attachment; filename={filename}"}
    )