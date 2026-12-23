from flask import Blueprint, request, jsonify
from . import db
from .models import Labour, Site, User


labour_bp = Blueprint('labour', __name__)


@labour_bp.route('/labours', methods=['GET'])
def get_labours():
    """Get all labours for a site"""
    site_id = request.args.get('site_id', type=int)
    
    query = Labour.query
    if site_id:
        query = query.filter(Labour.site_id == site_id)
    
    labours = query.all()
    return jsonify([l.to_dict() for l in labours]), 200


@labour_bp.route('/labour', methods=['POST'])
def create_labour():
    """Create new labour record"""
    data = request.get_json()
    name = data.get('name', '')
    mobile = data.get('mobile', '')
    department = data.get('department', '')
    per_day_salary = data.get('perDaySalary', 0.0)
    labour_type = data.get('labourType', 'Regular')
    site_id = data.get('siteId', type=int)
    joining_date = data.get('joiningDate', '')
    remarks = data.get('remarks', '')
    
    if not name:
        return jsonify({'error': 'Labour name is required'}), 400
    
    # Parse joining date
    jd = None
    if joining_date:
        try:
            from datetime import datetime
            jd = datetime.strptime(joining_date, '%Y-%m-%d').date()
        except ValueError:
            pass
    
    labour = Labour(
        name=name,
        mobile=mobile,
        department=department,
        per_day_salary=per_day_salary,
        labour_type=labour_type,
        site_id=site_id,
        joining_date=jd,
        remarks=remarks,
    )
    db.session.add(labour)
    db.session.commit()
    
    return jsonify(labour.to_dict()), 201


@labour_bp.route('/labour/<int:labour_id>', methods=['PUT'])
def update_labour(labour_id):
    """Update labour record"""
    labour = Labour.query.get(labour_id)
    if not labour:
        return jsonify({'error': 'Labour not found'}), 404
    
    data = request.get_json()
    if 'name' in data:
        labour.name = data['name']
    if 'mobile' in data:
        labour.mobile = data['mobile']
    if 'department' in data:
        labour.department = data['department']
    if 'perDaySalary' in data:
        labour.per_day_salary = data['perDaySalary']
    if 'labourType' in data:
        labour.labour_type = data['labourType']
    if 'siteId' in data:
        labour.site_id = data['siteId']
    if 'joiningDate' in data:
        try:
            from datetime import datetime
            labour.joining_date = datetime.strptime(data['joiningDate'], '%Y-%m-%d').date()
        except ValueError:
            pass
    if 'remarks' in data:
        labour.remarks = data['remarks']
    
    db.session.commit()
    return jsonify(labour.to_dict()), 200


@labour_bp.route('/labour/<int:labour_id>', methods=['DELETE'])
def deactivate_labour(labour_id):
    """Deactivate labour"""
    labour = Labour.query.get(labour_id)
    if not labour:
        return jsonify({'error': 'Labour not found'}), 404
    
    labour.status = 'Deactivated'
    db.session.commit()
    return jsonify(labour.to_dict()), 200