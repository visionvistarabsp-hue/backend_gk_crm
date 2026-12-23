from flask import Blueprint, request, jsonify
from . import db
from .models import Expense, TravelExpense, Site, User


expenses_bp = Blueprint('expenses', __name__)


@expenses_bp.route('/expenses', methods=['GET'])
def get_expenses():
    """Get expenses for a site"""
    site_id = request.args.get('site_id', type=int)
    exp_type = request.args.get('type', '')
    
    query = Expense.query
    if site_id:
        query = query.filter(Expense.site_id == site_id)
    if exp_type:
        query = query.filter(Expense.exp_type == exp_type)
    
    expenses = query.order_by(Expense.created_at.desc()).all()
    return jsonify([e.to_dict() for e in expenses]), 200


@expenses_bp.route('/expense', methods=['POST'])
def create_expense():
    """Create expense record"""
    data = request.get_json()
    user_id = data.get('user_id', type=int)
    site_id = data.get('site_id', type=int)
    exp_type = data.get('type', '')
    date = data.get('date', '')
    description = data.get('description', '')
    amount = data.get('amount', 0.0)
    amount_in_words = data.get('amountInWords', '')
    receipt = data.get('receipt', '')
    remarks = data.get('remarks', '')
    
    if not all([user_id, exp_type, description, amount]):
        return jsonify({'error': 'Missing required fields'}), 400
    
    # Parse date
    from datetime import datetime
    d = None
    if date:
        try:
            d = datetime.strptime(date, '%Y-%m-%d').date()
        except ValueError:
            d = datetime.utcnow().date()
    
    expense = Expense(
        user_id=user_id,
        site_id=site_id,
        exp_type=exp_type,
        date=d,
        description=description,
        amount=amount,
        amount_in_words=amount_in_words,
        receipt_path=receipt,
        remarks=remarks,
    )
    db.session.add(expense)
    db.session.commit()
    
    return jsonify(expense.to_dict()), 201


@expenses_bp.route('/expense/<int:expense_id>/status', methods=['PUT'])
def update_expense_status(expense_id):
    """Update expense approval status"""
    expense = Expense.query.get(expense_id)
    if not expense:
        return jsonify({'error': 'Expense not found'}), 404
    
    data = request.get_json()
    if 'status' in data:
        expense.status = data['status']
    if 'remarks' in data:
        expense.remarks = data['remarks']
    if 'approvedBy' in data:
        expense.approved_by = data['approvedBy']
    
    db.session.commit()
    return jsonify(expense.to_dict()), 200