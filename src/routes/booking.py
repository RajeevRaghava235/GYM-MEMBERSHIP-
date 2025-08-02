from flask import Blueprint, request, jsonify, session
from datetime import datetime, timedelta
from src.models.user import User, db
from src.models.member import Member
from src.models.class_schedule import ClassSchedule
from src.models.booking import Booking

booking_bp = Blueprint('bookings', __name__)

def require_auth(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@booking_bp.route('/', methods=['GET'])
@require_auth
def get_bookings():
    try:
        user_id = session['user_id']
        user = User.query.get(user_id)
        
        if user.role == 'admin':
            # Admin can see all bookings
            bookings = Booking.query.all()
        else:
            # Members see only their bookings
            member = Member.query.filter_by(user_id=user_id).first()
            if not member:
                return jsonify({'error': 'Member profile not found'}), 404
            bookings = Booking.query.filter_by(member_id=member.id).all()

        return jsonify([booking.to_dict() for booking in bookings]), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@booking_bp.route('/', methods=['POST'])
@require_auth
def create_booking():
    try:
        user_id = session['user_id']
        member = Member.query.filter_by(user_id=user_id).first()
        
        if not member:
            return jsonify({'error': 'Member profile not found. Please create a member profile first.'}), 404

        data = request.get_json()
        class_id = data.get('class_id')
        
        if not class_id:
            return jsonify({'error': 'class_id is required'}), 400

        # Check if class exists and is active
        class_schedule = ClassSchedule.query.get(class_id)
        if not class_schedule:
            return jsonify({'error': 'Class not found'}), 404
        
        if class_schedule.status != 'active':
            return jsonify({'error': 'Class is not available for booking'}), 400

        # Check if class is in the future
        class_datetime = datetime.combine(class_schedule.date, class_schedule.start_time)
        current_time = datetime.utcnow()
        # Allow booking classes that start within the next 2 hours
        booking_buffer = current_time + timedelta(hours=2)
        if class_datetime <= booking_buffer:
            return jsonify({'error': 'Cannot book classes that start in less than 2 hours'}), 400

        # Check if member already booked this class
        existing_booking = Booking.query.filter_by(
            member_id=member.id,
            class_id=class_id,
            status='confirmed'
        ).first()
        
        if existing_booking:
            return jsonify({'error': 'You have already booked this class'}), 400

        # Check if class has available spots
        if class_schedule.available_spots <= 0:
            return jsonify({'error': 'Class is fully booked'}), 400

        # Create booking
        booking = Booking(
            member_id=member.id,
            class_id=class_id,
            status='confirmed',
            payment_status='pending' if class_schedule.price > 0 else 'paid'
        )
        
        db.session.add(booking)
        db.session.commit()

        return jsonify({
            'message': 'Class booked successfully',
            'booking': booking.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@booking_bp.route('/<int:booking_id>', methods=['GET'])
@require_auth
def get_booking(booking_id):
    try:
        user_id = session['user_id']
        user = User.query.get(user_id)
        booking = Booking.query.get_or_404(booking_id)
        
        # Check access permissions
        if user.role != 'admin':
            member = Member.query.filter_by(user_id=user_id).first()
            if not member or booking.member_id != member.id:
                return jsonify({'error': 'Access denied'}), 403

        return jsonify(booking.to_dict()), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@booking_bp.route('/<int:booking_id>', methods=['PUT'])
@require_auth
def update_booking(booking_id):
    try:
        user_id = session['user_id']
        user = User.query.get(user_id)
        booking = Booking.query.get_or_404(booking_id)
        
        # Check access permissions
        if user.role != 'admin':
            member = Member.query.filter_by(user_id=user_id).first()
            if not member or booking.member_id != member.id:
                return jsonify({'error': 'Access denied'}), 403

        data = request.get_json()
        
        # Update allowed fields
        if 'status' in data:
            if data['status'] in ['confirmed', 'cancelled']:
                booking.status = data['status']
        
        if 'payment_status' in data and user.role == 'admin':
            if data['payment_status'] in ['pending', 'paid', 'refunded']:
                booking.payment_status = data['payment_status']
        
        if 'notes' in data:
            booking.notes = data['notes']

        booking.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({
            'message': 'Booking updated successfully',
            'booking': booking.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@booking_bp.route('/<int:booking_id>/cancel', methods=['POST'])
@require_auth
def cancel_booking(booking_id):
    try:
        user_id = session['user_id']
        user = User.query.get(user_id)
        booking = Booking.query.get_or_404(booking_id)
        
        # Check access permissions
        if user.role != 'admin':
            member = Member.query.filter_by(user_id=user_id).first()
            if not member or booking.member_id != member.id:
                return jsonify({'error': 'Access denied'}), 403

        # Check if booking can be cancelled
        if booking.status == 'cancelled':
            return jsonify({'error': 'Booking is already cancelled'}), 400

        # Check if class is in the future (allow cancellation up to 1 hour before)
        class_datetime = datetime.combine(booking.class_schedule.date, booking.class_schedule.start_time)
        current_time = datetime.utcnow()
        cancellation_buffer = current_time + timedelta(hours=1)
        if class_datetime <= cancellation_buffer:
            return jsonify({'error': 'Cannot cancel bookings for classes that start in less than 1 hour'}), 400

        booking.status = 'cancelled'
        booking.updated_at = datetime.utcnow()
        db.session.commit()

        return jsonify({
            'message': 'Booking cancelled successfully',
            'booking': booking.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@booking_bp.route('/my-bookings', methods=['GET'])
@require_auth
def get_my_bookings():
    try:
        user_id = session['user_id']
        member = Member.query.filter_by(user_id=user_id).first()
        
        if not member:
            return jsonify({'error': 'Member profile not found'}), 404

        # Get query parameters
        status = request.args.get('status')
        
        query = Booking.query.filter_by(member_id=member.id)
        
        if status:
            query = query.filter_by(status=status)
        
        bookings = query.order_by(Booking.created_at.desc()).all()

        return jsonify([booking.to_dict() for booking in bookings]), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

