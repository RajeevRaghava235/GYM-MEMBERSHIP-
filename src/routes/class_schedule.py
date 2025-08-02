from flask import Blueprint, request, jsonify, session
from datetime import datetime, date, time
from src.models.user import User, db
from src.models.class_schedule import ClassSchedule

class_bp = Blueprint('classes', __name__)

def require_auth(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

def require_admin_or_instructor(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        
        user = User.query.get(session['user_id'])
        if user.role not in ['admin', 'instructor']:
            return jsonify({'error': 'Admin or instructor access required'}), 403
        
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@class_bp.route('/', methods=['GET'])
def get_classes():
    try:
        # Get query parameters
        date_filter = request.args.get('date')
        instructor_id = request.args.get('instructor_id')
        status = request.args.get('status', 'active')
        
        query = ClassSchedule.query.filter_by(status=status)
        
        if date_filter:
            try:
                filter_date = datetime.strptime(date_filter, '%Y-%m-%d').date()
                query = query.filter(ClassSchedule.date == filter_date)
            except ValueError:
                return jsonify({'error': 'Invalid date format. Use YYYY-MM-DD'}), 400
        
        if instructor_id:
            query = query.filter(ClassSchedule.instructor_id == instructor_id)
        
        classes = query.order_by(ClassSchedule.date, ClassSchedule.start_time).all()
        
        return jsonify([cls.to_dict() for cls in classes]), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@class_bp.route('/', methods=['POST'])
@require_admin_or_instructor
def create_class():
    try:
        data = request.get_json()
        
        required_fields = ['class_name', 'date', 'start_time', 'end_time']
        for field in required_fields:
            if field not in data:
                return jsonify({'error': f'{field} is required'}), 400

        # Parse date and time
        try:
            class_date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            start_time = datetime.strptime(data['start_time'], '%H:%M').time()
            end_time = datetime.strptime(data['end_time'], '%H:%M').time()
        except ValueError:
            return jsonify({'error': 'Invalid date/time format'}), 400

        # Set instructor_id (admin can assign, instructor assigns to self)
        user = User.query.get(session['user_id'])
        if user.role == 'admin':
            instructor_id = data.get('instructor_id', user.id)
        else:
            instructor_id = user.id

        # Verify instructor exists
        instructor = User.query.get(instructor_id)
        if not instructor or instructor.role not in ['admin', 'instructor']:
            return jsonify({'error': 'Invalid instructor'}), 400

        class_schedule = ClassSchedule(
            class_name=data['class_name'],
            instructor_id=instructor_id,
            date=class_date,
            start_time=start_time,
            end_time=end_time,
            capacity=data.get('capacity', 20),
            price=data.get('price', 0.0),
            description=data.get('description')
        )
        
        db.session.add(class_schedule)
        db.session.commit()

        return jsonify({
            'message': 'Class created successfully',
            'class': class_schedule.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@class_bp.route('/<int:class_id>', methods=['GET'])
def get_class(class_id):
    try:
        class_schedule = ClassSchedule.query.get_or_404(class_id)
        return jsonify(class_schedule.to_dict()), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@class_bp.route('/<int:class_id>', methods=['PUT'])
@require_admin_or_instructor
def update_class(class_id):
    try:
        class_schedule = ClassSchedule.query.get_or_404(class_id)
        
        # Check if user can edit this class
        user = User.query.get(session['user_id'])
        if user.role != 'admin' and class_schedule.instructor_id != user.id:
            return jsonify({'error': 'You can only edit your own classes'}), 403

        data = request.get_json()
        
        # Update fields
        if 'class_name' in data:
            class_schedule.class_name = data['class_name']
        if 'date' in data:
            try:
                class_schedule.date = datetime.strptime(data['date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid date format'}), 400
        if 'start_time' in data:
            try:
                class_schedule.start_time = datetime.strptime(data['start_time'], '%H:%M').time()
            except ValueError:
                return jsonify({'error': 'Invalid start_time format'}), 400
        if 'end_time' in data:
            try:
                class_schedule.end_time = datetime.strptime(data['end_time'], '%H:%M').time()
            except ValueError:
                return jsonify({'error': 'Invalid end_time format'}), 400
        if 'capacity' in data:
            class_schedule.capacity = data['capacity']
        if 'price' in data:
            class_schedule.price = data['price']
        if 'description' in data:
            class_schedule.description = data['description']
        if 'status' in data:
            class_schedule.status = data['status']
        
        # Admin can reassign instructor
        if 'instructor_id' in data and user.role == 'admin':
            instructor = User.query.get(data['instructor_id'])
            if instructor and instructor.role in ['admin', 'instructor']:
                class_schedule.instructor_id = data['instructor_id']

        class_schedule.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({
            'message': 'Class updated successfully',
            'class': class_schedule.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@class_bp.route('/<int:class_id>', methods=['DELETE'])
@require_admin_or_instructor
def delete_class(class_id):
    try:
        class_schedule = ClassSchedule.query.get_or_404(class_id)
        
        # Check if user can delete this class
        user = User.query.get(session['user_id'])
        if user.role != 'admin' and class_schedule.instructor_id != user.id:
            return jsonify({'error': 'You can only delete your own classes'}), 403

        # Soft delete by setting status to cancelled
        class_schedule.status = 'cancelled'
        class_schedule.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({'message': 'Class cancelled successfully'}), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@class_bp.route('/instructors', methods=['GET'])
def get_instructors():
    try:
        instructors = User.query.filter(User.role.in_(['admin', 'instructor'])).all()
        return jsonify([{
            'id': instructor.id,
            'name': f"{instructor.first_name} {instructor.last_name}",
            'username': instructor.username,
            'role': instructor.role
        } for instructor in instructors]), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

