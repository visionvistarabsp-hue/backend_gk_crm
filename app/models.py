from . import db
from datetime import datetime, timedelta
import json


# ============ Database Models ============

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(255), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(255), nullable=False)
    mobile = db.Column(db.String(50))
    designation = db.Column(db.String(50), default='Supervisor')
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    sites = db.relationship('Site', lazy='dynamic')
    attendance_records = db.relationship('Attendance', backref='user_attendance', lazy='dynamic', foreign_keys='Attendance.user_id')
    labour_records = db.relationship('Labour', backref='user_labour_records', lazy='dynamic', foreign_keys='Labour.assigned_user_id')
    vouchers = db.relationship('Voucher', backref='vchr_created_by', lazy='dynamic', foreign_keys='Voucher.created_by')
    payments = db.relationship('Payment', backref='pyment_created_by', lazy='dynamic', foreign_keys='Payment.created_by')
    expenses = db.relationship('Expense', backref='expnc_created_by', lazy='dynamic', foreign_keys='Expense.user_id')
    tasks = db.relationship('Task', backref='task_assigned_to', lazy='dynamic', foreign_keys='Task.assigned_to')
    leave_applications = db.relationship('LeaveApplication', backref='leave_app', lazy='dynamic', foreign_keys='LeaveApplication.user_id')
    notifications = db.relationship('Notification', backref='notif_created_by', lazy='dynamic', foreign_keys='Notification.user_id')
    
    def to_dict(self):
        return {
            'id': self.id,
            'email': self.email,
            'fullName': self.full_name,
            'mobile': self.mobile,
            'designation': self.designation,
            'isActive': self.is_active,
        }
    
    def verify_password(self, password):
        from werkzeug.security import check_password_hash
        return check_password_hash(self.password_hash, password)


class Site(db.Model):
    __tablename__ = 'sites'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    address = db.Column(db.Text)
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    geofence_radius = db.Column(db.Float, default=100.0)  # meters
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Manager who manages this site (User relationship)
    manager_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    # Relationships
    manager = db.relationship('User', foreign_keys=[manager_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'address': self.address,
            'latitude': self.latitude,
            'longitude': self.longitude,
            'geofenceRadius': self.geofence_radius,
        }


class Attendance(db.Model):
    __tablename__ = 'attendance'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'))
    labour_id = db.Column(db.Integer, db.ForeignKey('labour.id'), nullable=True)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    status = db.Column(db.String(20), default='present')  # present, absent
    latitude = db.Column(db.Float)
    longitude = db.Column(db.Float)
    accuracy = db.Column(db.Float)
    address = db.Column(db.String(500))
    
    # Relationships
    user_att = db.relationship('User', foreign_keys=[user_id])
    site = db.relationship('Site', foreign_keys=[site_id])
    labour = db.relationship('Labour', foreign_keys=[labour_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'userId': self.user_id,
            'siteId': self.site_id,
            'labourId': self.labour_id,
            'date': self.date.isoformat() if self.date else None,
            'status': self.status,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'location': {
                'latitude': self.latitude,
                'longitude': self.longitude,
                'accuracy': self.accuracy,
            } if self.latitude else None,
        }


class Labour(db.Model):
    __tablename__ = 'labour'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(255), nullable=False)
    mobile = db.Column(db.String(50))
    department = db.Column(db.String(100))
    per_day_salary = db.Column(db.Float, default=0.0)
    labour_type = db.Column(db.String(50), default='Regular')  # Regular, Daily, Contract
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=True)
    assigned_user_id = db.Column(db.Integer, db.ForeignKey('users.id'))  # Supervisor who assigned
    joining_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='Active')  # Active, Inactive, Deactivated
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    site = db.relationship('Site', foreign_keys=[site_id])
    assigned_user_att = db.relationship('User', foreign_keys=[assigned_user_id])
    attendance_records = db.relationship('Attendance', backref='labour_att', lazy='dynamic', foreign_keys='Attendance.labour_id')
    
    def to_dict(self):
        return {
            'id': self.id,
            'name': self.name,
            'mobile': self.mobile,
            'department': self.department,
            'perDaySalary': self.per_day_salary,
            'labourType': self.labour_type,
            'siteId': self.site_id,
            'siteName': self.site.name if self.site else None,
            'status': self.status,
            'joiningDate': self.joining_date.isoformat() if self.joining_date else None,
        }


class MaterialRequest(db.Model):
    __tablename__ = 'material_requests'
    
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=False)
    requested_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    material_name = db.Column(db.String(255), nullable=False)
    category = db.Column(db.String(100))
    required_quantity = db.Column(db.Float, default=0)
    unit = db.Column(db.String(50))
    current_stock = db.Column(db.Float, default=0)
    required_by_date = db.Column(db.Date)
    purpose = db.Column(db.Text)
    priority = db.Column(db.String(20), default='Medium')  # Low, Medium, High
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Rejected, Dispatched, Received
    image_path = db.Column(db.String(500))
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_at = db.Column(db.DateTime)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relationships
    site = db.relationship('Site', foreign_keys=[site_id])
    requested_by_user = db.relationship('User', foreign_keys=[requested_by])
    approved_by_user = db.relationship('User', foreign_keys=[approved_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'siteId': self.site_id,
            'materialName': self.material_name,
            'category': self.category,
            'requiredQuantity': self.required_quantity,
            'unit': self.unit,
            'currentStock': self.current_stock,
            'requiredByDate': self.required_by_date.isoformat() if self.required_by_date else None,
            'purpose': self.purpose,
            'priority': self.priority,
            'status': self.status,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
        }


class MaterialStock(db.Model):
    __tablename__ = 'material_stock'
    
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=False)
    material_name = db.Column(db.String(255), nullable=False)
    opening_stock = db.Column(db.Float, default=0)
    received_quantity = db.Column(db.Float, default=0)
    used_quantity = db.Column(db.Float, default=0)
    sent_quantity = db.Column(db.Float, default=0)
    closing_stock = db.Column(db.Float, default=0)
    last_updated = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    site = db.relationship('Site', foreign_keys=[site_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'siteId': self.site_id,
            'materialName': self.material_name,
            'openingStock': self.opening_stock,
            'receivedQuantity': self.received_quantity,
            'usedQuantity': self.used_quantity,
            'sentQuantity': self.sent_quantity,
            'closingStock': self.closing_stock,
            'lastUpdated': self.last_updated.isoformat() if self.last_updated else None,
        }


class Challan(db.Model):
    __tablename__ = 'challans'
    
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=False)
    challan_number = db.Column(db.String(50), unique=True, nullable=False)
    date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    party_name = db.Column(db.String(255))
    vehicle_number = db.Column(db.String(100))
    material_name = db.Column(db.String(255))
    quantity = db.Column(db.Float)
    time = db.Column(db.String(10))
    driver_name = db.Column(db.String(255))
    challan_type = db.Column(db.String(20))  # Incoming / Outgoing
    image_path = db.Column(db.String(500))
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relationships
    site = db.relationship('Site', foreign_keys=[site_id])
    created_by_user = db.relationship('User', foreign_keys=[created_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'challanNumber': self.challan_number,
            'date': self.date.isoformat() if isinstance(self.date, datetime) else self.date,
            'partyName': self.party_name,
            'vehicleNumber': self.vehicle_number,
            'materialName': self.material_name,
            'quantity': self.quantity,
            'time': self.time,
            'driverName': self.driver_name,
            'challanType': self.challan_type,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
        }


class DPRReport(db.Model):
    __tablename__ = 'dpr_reports'
    
    id = db.Column(db.Integer, primary_key=True)
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=False)
    dpr_number = db.Column(db.String(50), unique=True, nullable=False)
    date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    supervisor_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    weather_conditions = db.Column(db.Text)
    labour_category = db.Column(db.String(100))
    total_labour = db.Column(db.Integer)
    present_labour = db.Column(db.Integer)
    absent_labour = db.Column(db.Integer)
    work_description = db.Column(db.Text)
    work_location = db.Column(db.String(255))
    work_completed = db.Column(db.Text)
    quantity_completed = db.Column(db.Float)
    unit = db.Column(db.String(50))
    remarks = db.Column(db.Text)
    images = db.Column(db.Text)  # JSON array of image paths
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    site = db.relationship('Site', foreign_keys=[site_id])
    supervisor = db.relationship('User', foreign_keys=[supervisor_id])
    labour_details = db.relationship('DPRLabourDetail', backref='dpr_labour', lazy='select')
    work_details = db.relationship('DPRWorkDetail', backref='dpr_work', lazy='select')
    material_details = db.relationship('DPRMaterialDetail', backref='dpr_mat', lazy='select')
    
    def to_dict(self):
        return {
            'id': self.id,
            'dprNumber': self.dpr_number,
            'date': self.date.isoformat() if isinstance(self.date, datetime) else self.date,
            'supervisorId': self.supervisor_id,
            'weatherConditions': self.weather_conditions,
            'labourCategory': self.labour_category,
            'totalLabour': self.total_labour,
            'presentLabour': self.present_labour,
            'absentLabour': self.absent_labour,
            'workDescription': self.work_description,
            'workLocation': self.work_location,
            'workCompleted': self.work_completed,
            'quantityCompleted': self.quantity_completed,
            'unit': self.unit,
            'remarks': self.remarks,
            'images': self.images,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
        }


class DPRLabourDetail(db.Model):
    __tablename__ = 'dpr_labour_details'
    
    id = db.Column(db.Integer, primary_key=True)
    dpr_id = db.Column(db.Integer, db.ForeignKey('dpr_reports.id'), nullable=False)
    labour_id = db.Column(db.Integer, db.ForeignKey('labour.id'))
    labour_name = db.Column(db.String(255))
    present = db.Column(db.Boolean, default=False)
    work_performed = db.Column(db.Text)
    
    # Relationships
    dpr = db.relationship('DPRReport', backref='dpr_labour_detail', lazy='select')
    labour = db.relationship('Labour', foreign_keys=[labour_id])


class DPRWorkDetail(db.Model):
    __tablename__ = 'dpr_work_details'
    
    id = db.Column(db.Integer, primary_key=True)
    dpr_id = db.Column(db.Integer, db.ForeignKey('dpr_reports.id'), nullable=False)
    description = db.Column(db.Text)
    location = db.Column(db.String(255))
    completed = db.Column(db.Text)
    quantity = db.Column(db.Float)
    unit = db.Column(db.String(50))
    
    # Relationships
    dpr = db.relationship('DPRReport', backref='dpr_work_detail', lazy='select')


class DPRMaterialDetail(db.Model):
    __tablename__ = 'dpr_material_details'
    
    id = db.Column(db.Integer, primary_key=True)
    dpr_id = db.Column(db.Integer, db.ForeignKey('dpr_reports.id'), nullable=False)
    material_name = db.Column(db.String(255))
    quantity_used = db.Column(db.Float)
    unit = db.Column(db.String(50))
    stock_available = db.Column(db.Float)
    remarks = db.Column(db.Text)
    
    # Relationships
    dpr = db.relationship('DPRReport', backref='dpr_material', lazy='select')


class Voucher(db.Model):
    __tablename__ = 'vouchers'
    
    id = db.Column(db.Integer, primary_key=True)
    voucher_number = db.Column(db.String(50), unique=True, nullable=False)
    date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    ac_shri_ms = db.Column(db.String(255))
    for_whom = db.Column(db.String(255))
    received_sum = db.Column(db.String(100))  # Rupees
    on_account_of = db.Column(db.Text)
    receiver_name = db.Column(db.String(255))
    amount_in_numbers = db.Column(db.String(100))
    amount_in_words = db.Column(db.Text)
    payment_mode = db.Column(db.String(50))
    site_or_department = db.Column(db.String(255))
    supporting_doc = db.Column(db.String(500))
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    approved_at = db.Column(db.DateTime)
    
    # Relationships
    created_by_user = db.relationship('User', foreign_keys=[created_by])
    approved_by_user = db.relationship('User', foreign_keys=[approved_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'voucherNumber': self.voucher_number,
            'date': self.date.isoformat() if isinstance(self.date, datetime) else self.date,
            'acShriMs': self.ac_shri_ms,
            'forWhom': self.for_whom,
            'receivedSum': self.received_sum,
            'onAccountOf': self.on_account_of,
            'receiverName': self.receiver_name,
            'amountInNumbers': self.amount_in_numbers,
            'amountInWords': self.amount_in_words,
            'paymentMode': self.payment_mode,
            'siteOrDepartment': self.site_or_department,
            'supportingDoc': self.supporting_doc,
            'status': 'Pending',  # Default status
            'createdAt': self.created_at.isoformat() if self.created_at else None,
        }


class Payment(db.Model):
    __tablename__ = 'payments'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    amount = db.Column(db.Float, nullable=False)
    amount_in_words = db.Column(db.Text)
    payment_mode = db.Column(db.String(50))
    date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    remarks = db.Column(db.Text)
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Rejected
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    def to_dict(self):
        return {
            'id': self.id,
            'amount': self.amount,
            'amountInWords': self.amount_in_words,
            'paymentMode': self.payment_mode,
            'date': self.date.isoformat() if isinstance(self.date, datetime) else self.date,
            'status': self.status,
            'remarks': self.remarks,
        }


class Expense(db.Model):
    __tablename__ = 'expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=True)
    exp_type = db.Column(db.String(50))  # travel, petrol, other
    date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    description = db.Column(db.Text)
    amount = db.Column(db.Float, nullable=False)
    amount_in_words = db.Column(db.Text)
    receipt_path = db.Column(db.String(500))
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Rejected
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    site = db.relationship('Site', foreign_keys=[site_id])
    approved_by_user = db.relationship('User', foreign_keys=[approved_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'type': self.exp_type,
            'date': self.date.isoformat() if isinstance(self.date, datetime) else self.date,
            'description': self.description,
            'amount': self.amount,
            'amountInWords': self.amount_in_words,
            'receiptPath': self.receipt_path,
            'status': self.status,
            'remarks': self.remarks,
        }


class TravelExpense(db.Model):
    __tablename__ = 'travel_expenses'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    site_id = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=True)
    date = db.Column(db.Date, default=lambda: datetime.utcnow().date())
    starting_location = db.Column(db.String(255))
    destination = db.Column(db.String(255))
    kilometers = db.Column(db.Float)
    vehicle_number = db.Column(db.String(100))
    purpose = db.Column(db.Text)
    petrol_expense = db.Column(db.Float)
    travel_type = db.Column(db.String(50))  # local, outstation
    status = db.Column(db.String(20), default='Pending')
    remarks = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    site = db.relationship('Site', foreign_keys=[site_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'date': self.date.isoformat() if isinstance(self.date, datetime) else self.date,
            'startingLocation': self.starting_location,
            'destination': self.destination,
            'kilometers': self.kilometers,
            'vehicleNumber': self.vehicle_number,
            'purpose': self.purpose,
            'petrolExpense': self.petrol_expense,
            'travelType': self.travel_type,
            'status': self.status,
            'remarks': self.remarks,
        }


class Task(db.Model):
    __tablename__ = 'tasks'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(255), nullable=False)
    description = db.Column(db.Text)
    assigned_to = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    assigned_site = db.Column(db.Integer, db.ForeignKey('sites.id'), nullable=True)
    priority = db.Column(db.String(20), default='Medium')  # Low, Medium, High
    start_date = db.Column(db.Date)
    due_date = db.Column(db.Date)
    status = db.Column(db.String(20), default='Assigned')  # Assigned, InProgress, Pending, Completed, Rejected, Overdue
    supporting_documents = db.Column(db.Text)  # JSON array of file paths
    remarks = db.Column(db.Text)
    created_by = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    assigned_to_user = db.relationship('User', foreign_keys=[assigned_to])
    assigned_site_rel = db.relationship('Site', foreign_keys=[assigned_site])
    created_by_user = db.relationship('User', foreign_keys=[created_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'title': self.title,
            'description': self.description,
            'assignedTo': self.assigned_to,
            'assignedSite': self.assigned_site,
            'priority': self.priority,
            'startDate': self.start_date.isoformat() if self.start_date else None,
            'dueDate': self.due_date.isoformat() if self.due_date else None,
            'status': self.status,
            'remarks': self.remarks,
        }


class LeaveApplication(db.Model):
    __tablename__ = 'leave_applications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    designation = db.Column(db.String(50))
    department = db.Column(db.String(100))
    leave_type = db.Column(db.String(50))  # Casual, Sick, Annual, etc.
    start_date = db.Column(db.Date, nullable=False)
    end_date = db.Column(db.Date, nullable=False)
    reason = db.Column(db.Text)
    supporting_document = db.Column(db.String(500))
    application_date = db.Column(db.DateTime, default=datetime.utcnow)
    status = db.Column(db.String(20), default='Pending')  # Pending, Approved, Rejected
    approved_by = db.Column(db.Integer, db.ForeignKey('users.id'))
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    approved_by_user = db.relationship('User', foreign_keys=[approved_by])
    
    def to_dict(self):
        return {
            'id': self.id,
            'userId': self.user_id,
            'designation': self.designation,
            'department': self.department,
            'leaveType': self.leave_type,
            'startDate': self.start_date.isoformat(),
            'endDate': self.end_date.isoformat(),
            'reason': self.reason,
            'supportingDocument': self.supporting_document,
            'status': self.status,
            'applicationDate': self.application_date.isoformat() if self.application_date else None,
        }


class Notification(db.Model):
    __tablename__ = 'notifications'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    type = db.Column(db.String(50), default='general')
    title = db.Column(db.String(255), nullable=False)
    message = db.Column(db.Text, nullable=False)
    related_id = db.Column(db.Integer)  # ID of related record
    status = db.Column(db.String(20), default='Unread')  # Unread, Read
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    user = db.relationship('User', foreign_keys=[user_id])
    
    def to_dict(self):
        return {
            'id': self.id,
            'userId': self.user_id,
            'type': self.type,
            'title': self.title,
            'message': self.message,
            'relatedId': self.related_id,
            'status': self.status,
            'createdAt': self.created_at.isoformat() if self.created_at else None,
        }


# Helper functions
def haversine_distance(lat1, lon1, lat2, lon2):
    """Calculate distance in meters between two GPS coordinates"""
    from math import radians, cos, sin, asin, sqrt
    
    R = 6371000  # Earth radius in meters
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(lat1) * cos(lat2) * sin(dlon / 2) ** 2
    c = 2 * asin(sqrt(a))
    return R * c


def calculate_closing_stock(opening, received, used, sent):
    """Calculate closing stock: opening + received - used - sent"""
    return opening + received - used - sent