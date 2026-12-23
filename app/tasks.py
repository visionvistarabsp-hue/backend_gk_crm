from flask import Blueprint, request, jsonify
from . import db
from .models import Task, User


tasks_bp = Blueprint('tasks', __name__)


@tasks_bp.route('/tasks', methods=['GET'])
def get_tasks():
    """Get tasks"""
    assigned_to = request.args.get('assigned_to', type=int)
    assigned_site = request.args.get('assigned_site', type=int)
    status = request.args.get('status', '')
    priority = request.args.get('priority', '')
    
    query = Task.query
    
    if assigned_to:
        query = query.filter(Task.assigned_to == assigned_to)
    if assigned_site:
        query = query.filter(Task.assigned_site == assigned_site)
    if status:
        query = query.filter(Task.status == status)
    if priority:
        query = query.filter(Task.priority == priority)
    
    tasks = query.order_by(Task.created_at.desc()).all()
    return jsonify([t.to_dict() for t in tasks]), 200


@tasks_bp.route('/task', methods=['POST'])
def create_task():
    """Create new task"""
    data = request.get_json()
    title = data.get('title', '')
    description = data.get('description', '')
    assigned_to = data.get('assignedTo', type=int)
    assigned_site = data.get('assignedSite', type=int)
    priority = data.get('priority', 'Medium')
    start_date = data.get('startDate', '')
    due_date = data.get('dueDate', '')
    status = data.get('status', 'Assigned')
    supporting_docs = data.get('supportingDocuments', [])
    remarks = data.get('remarks', '')
    created_by = data.get('createdBy', type=int)
    
    if not title:
        return jsonify({'error': 'Task title is required'}), 400
    
    # Parse dates
    from datetime import datetime
    sd = None
    dd = None
    if start_date:
        try:
            sd = datetime.strptime(start_date, '%Y-%m-%d').date()
        except ValueError:
            pass
    if due_date:
        try:
            dd = datetime.strptime(due_date, '%Y-%m-%d').date()
        except ValueError:
            pass
    
    task = Task(
        title=title,
        description=description,
        assigned_to=assigned_to,
        assigned_site=assigned_site,
        priority=priority,
        start_date=sd,
        due_date=dd,
        status=status,
        supporting_documents=supporting_docs if supporting_docs else None,
        remarks=remarks,
        created_by=created_by,
    )
    db.session.add(task)
    db.session.commit()
    
    return jsonify(task.to_dict()), 201


@tasks_bp.route('/task/<int:task_id>/status', methods=['PUT'])
def update_task_status(task_id):
    """Update task status"""
    task = Task.query.get(task_id)
    if not task:
        return jsonify({'error': 'Task not found'}), 404
    
    data = request.get_json()
    if 'status' in data:
        task.status = data['status']
    if 'remarks' in data:
        task.remarks = data['remarks']
    
    db.session.commit()
    return jsonify(task.to_dict()), 200