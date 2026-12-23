from flask import Blueprint, request, jsonify
from . import db
from .models import MaterialRequest, MaterialStock, Site, User


material_bp = Blueprint('material', __name__)


@material_bp.route('/requests', methods=['GET'])
def get_material_requests():
    """Get material requests for a site"""
    site_id = request.args.get('site_id', type=int)
    status = request.args.get('status', '')
    
    query = MaterialRequest.query
    if site_id:
        query = query.filter(MaterialRequest.site_id == site_id)
    if status:
        query = query.filter(MaterialRequest.status == status)
    
    requests = query.order_by(MaterialRequest.created_at.desc()).all()
    return jsonify([r.to_dict() for r in requests]), 200


@material_bp.route('/request', methods=['POST'])
def create_material_request():
    """Create material request"""
    data = request.get_json()
    site_id = data.get('siteId', type=int)
    requested_by = data.get('requestedBy', type=int)
    material_name = data.get('materialName', '')
    category = data.get('category', '')
    required_quantity = data.get('requiredQuantity', 0)
    unit = data.get('unit', '')
    current_stock = data.get('currentStock', 0)
    required_by_date = data.get('requiredByDate', '')
    purpose = data.get('purpose', '')
    priority = data.get('priority', 'Medium')
    image = data.get('image', '')
    remarks = data.get('remarks', '')
    
    if not all([site_id, requested_by, material_name]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Parse required by date
    rbd = None
    if required_by_date:
        try:
            from datetime import datetime
            rbd = datetime.strptime(required_by_date, '%Y-%m-%d').date()
        except ValueError:
            pass
    
    # Generate request number
    from datetime import datetime as dt
    req_number = f"REQ-{dt.now().strftime('%Y%m%d%H%M%S')}"
    
    request_obj = MaterialRequest(
        site_id=site_id,
        requested_by=requested_by,
        material_name=material_name,
        category=category,
        required_quantity=required_quantity,
        unit=unit,
        current_stock=current_stock,
        required_by_date=rbd,
        purpose=purpose,
        priority=priority,
        image_path=image,
        remarks=remarks,
        status='Pending',
    )
    db.session.add(request_obj)
    db.session.commit()
    
    # Update or create material stock
    stock = MaterialStock.query.filter_by(
        site_id=site_id, 
        material_name=material_name
    ).first()
    
    if stock:
        stock.opening_stock = current_stock
        db.session.commit()
    else:
        stock = MaterialStock(
            site_id=site_id,
            material_name=material_name,
            opening_stock=current_stock,
        )
        db.session.add(stock)
        db.session.commit()
    
    return jsonify(request_obj.to_dict()), 201


@material_bp.route('/stock', methods=['GET'])
def get_material_stock():
    """Get material stock for a site"""
    site_id = request.args.get('site_id', type=int)
    material_name = request.args.get('material_name', '')
    
    query = MaterialStock.query.filter_by(site_id=site_id)
    if material_name:
        query = query.filter(MaterialStock.material_name == material_name)
    
    stocks = query.all()
    return jsonify([s.to_dict() for s in stocks]), 200


@material_bp.route('/stock/update', methods=['POST'])
def update_material_stock():
    """Update material stock (receive/send/used)"""
    data = request.get_json()
    site_id = data.get('siteId', type=int)
    material_name = data.get('materialName', '')
    operation = data.get('operation', '')  # 'receive', 'use', 'send'
    quantity = data.get('quantity', 0)
    
    if not all([site_id, material_name, operation]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    stock = MaterialStock.query.filter_by(
        site_id=site_id, 
        material_name=material_name
    ).first()
    
    if not stock:
        return jsonify({'error': 'Stock record not found'}), 404
    
    if operation == 'receive':
        stock.received_quantity += quantity
    elif operation == 'use':
        stock.used_quantity += quantity
    elif operation == 'send':
        stock.sent_quantity += quantity
    
    # Calculate closing stock
    stock.closing_stock = (
        stock.opening_stock 
        + stock.received_quantity 
        - stock.used_quantity 
        - stock.sent_quantity
    )
    stock.last_updated = datetime.utcnow()
    
    db.session.commit()
    return jsonify(stock.to_dict()), 200