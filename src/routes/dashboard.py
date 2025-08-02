from flask import Blueprint, request, jsonify, session
from datetime import datetime, timedelta
from sqlalchemy import func, and_
from src.models.user import User, db
from src.models.member import Member
from src.models.class_schedule import ClassSchedule
from src.models.booking import Booking
from src.models.payment import Payment

dashboard_bp = Blueprint('dashboard', __name__)

def require_admin(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        
        user = User.query.get(session['user_id'])
        if user.role != 'admin':
            return jsonify({'error': 'Admin access required'}), 403
        
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@dashboard_bp.route('/overview', methods=['GET'])
@require_admin
def get_dashboard_overview():
    try:
        # Get current date for calculations
        now = datetime.utcnow()
        current_month_start = now.replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        last_month_start = (current_month_start - timedelta(days=1)).replace(day=1)
        
        # Member statistics
        total_members = Member.query.count()
        active_members = Member.query.filter_by(status='active').count()
        expired_members = Member.query.filter(Member.membership_end < now).count()
        new_members_this_month = Member.query.filter(Member.created_at >= current_month_start).count()
        
        # Class statistics
        total_classes = ClassSchedule.query.filter_by(status='active').count()
        classes_today = ClassSchedule.query.filter(
            ClassSchedule.date == now.date(),
            ClassSchedule.status == 'active'
        ).count()
        
        # Booking statistics
        total_bookings = Booking.query.filter_by(status='confirmed').count()
        bookings_this_month = Booking.query.filter(
            Booking.created_at >= current_month_start,
            Booking.status == 'confirmed'
        ).count()
        
        # Revenue statistics
        total_revenue = db.session.query(func.sum(Payment.amount)).filter_by(status='completed').scalar() or 0
        monthly_revenue = db.session.query(func.sum(Payment.amount)).filter(
            Payment.status == 'completed',
            Payment.payment_date >= current_month_start
        ).scalar() or 0
        
        last_month_revenue = db.session.query(func.sum(Payment.amount)).filter(
            Payment.status == 'completed',
            Payment.payment_date >= last_month_start,
            Payment.payment_date < current_month_start
        ).scalar() or 0
        
        # Calculate revenue growth
        revenue_growth = 0
        if last_month_revenue > 0:
            revenue_growth = ((monthly_revenue - last_month_revenue) / last_month_revenue) * 100
        
        # Payment status
        pending_payments = Payment.query.filter_by(status='pending').count()
        completed_payments = Payment.query.filter_by(status='completed').count()
        
        return jsonify({
            'members': {
                'total': total_members,
                'active': active_members,
                'expired': expired_members,
                'new_this_month': new_members_this_month
            },
            'classes': {
                'total': total_classes,
                'today': classes_today
            },
            'bookings': {
                'total': total_bookings,
                'this_month': bookings_this_month
            },
            'revenue': {
                'total': float(total_revenue),
                'monthly': float(monthly_revenue),
                'growth_percentage': round(revenue_growth, 2)
            },
            'payments': {
                'pending': pending_payments,
                'completed': completed_payments
            }
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@dashboard_bp.route('/members', methods=['GET'])
@require_admin
def get_member_analytics():
    try:
        # Membership type distribution
        membership_distribution = db.session.query(
            Member.membership_type,
            func.count(Member.id)
        ).group_by(Member.membership_type).all()
        
        # Member status distribution
        status_distribution = db.session.query(
            Member.status,
            func.count(Member.id)
        ).group_by(Member.status).all()
        
        # New members over time (last 6 months)
        six_months_ago = datetime.utcnow() - timedelta(days=180)
        new_members_trend = db.session.query(
            func.date_trunc('month', Member.created_at).label('month'),
            func.count(Member.id)
        ).filter(Member.created_at >= six_months_ago).group_by('month').all()
        
        # Recent members
        recent_members = Member.query.order_by(Member.created_at.desc()).limit(10).all()
        
        return jsonify({
            'membership_distribution': {mtype: count for mtype, count in membership_distribution},
            'status_distribution': {status: count for status, count in status_distribution},
            'new_members_trend': [
                {
                    'month': month.strftime('%Y-%m') if month else None,
                    'count': count
                } for month, count in new_members_trend
            ],
            'recent_members': [
                {
                    'id': member.id,
                    'name': f"{member.user.first_name} {member.user.last_name}",
                    'membership_type': member.membership_type,
                    'created_at': member.created_at.isoformat(),
                    'status': member.status
                } for member in recent_members
            ]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@dashboard_bp.route('/classes', methods=['GET'])
@require_admin
def get_class_analytics():
    try:
        # Class popularity (by booking count)
        class_popularity = db.session.query(
            ClassSchedule.class_name,
            func.count(Booking.id).label('booking_count')
        ).join(Booking, ClassSchedule.id == Booking.class_id)\
         .filter(Booking.status == 'confirmed')\
         .group_by(ClassSchedule.class_name)\
         .order_by(func.count(Booking.id).desc()).all()
        
        # Instructor performance
        instructor_performance = db.session.query(
            User.first_name,
            User.last_name,
            func.count(ClassSchedule.id).label('classes_taught'),
            func.count(Booking.id).label('total_bookings')
        ).join(ClassSchedule, User.id == ClassSchedule.instructor_id)\
         .outerjoin(Booking, and_(ClassSchedule.id == Booking.class_id, Booking.status == 'confirmed'))\
         .group_by(User.id, User.first_name, User.last_name).all()
        
        # Upcoming classes
        upcoming_classes = ClassSchedule.query.filter(
            ClassSchedule.date >= datetime.utcnow().date(),
            ClassSchedule.status == 'active'
        ).order_by(ClassSchedule.date, ClassSchedule.start_time).limit(10).all()
        
        # Class utilization (capacity vs bookings)
        class_utilization = db.session.query(
            ClassSchedule.class_name,
            ClassSchedule.capacity,
            func.count(Booking.id).label('bookings')
        ).outerjoin(Booking, and_(ClassSchedule.id == Booking.class_id, Booking.status == 'confirmed'))\
         .filter(ClassSchedule.status == 'active')\
         .group_by(ClassSchedule.id, ClassSchedule.class_name, ClassSchedule.capacity).all()
        
        return jsonify({
            'class_popularity': [
                {
                    'class_name': name,
                    'booking_count': count
                } for name, count in class_popularity
            ],
            'instructor_performance': [
                {
                    'name': f"{first_name} {last_name}",
                    'classes_taught': classes_taught,
                    'total_bookings': total_bookings or 0
                } for first_name, last_name, classes_taught, total_bookings in instructor_performance
            ],
            'upcoming_classes': [cls.to_dict() for cls in upcoming_classes],
            'class_utilization': [
                {
                    'class_name': name,
                    'capacity': capacity,
                    'bookings': bookings or 0,
                    'utilization_rate': round((bookings or 0) / capacity * 100, 2) if capacity > 0 else 0
                } for name, capacity, bookings in class_utilization
            ]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@dashboard_bp.route('/revenue', methods=['GET'])
@require_admin
def get_revenue_analytics():
    try:
        # Revenue by payment type
        revenue_by_type = db.session.query(
            Payment.payment_type,
            func.sum(Payment.amount)
        ).filter_by(status='completed').group_by(Payment.payment_type).all()
        
        # Monthly revenue trend (last 12 months)
        twelve_months_ago = datetime.utcnow() - timedelta(days=365)
        monthly_revenue = db.session.query(
            func.date_trunc('month', Payment.payment_date).label('month'),
            func.sum(Payment.amount)
        ).filter(
            Payment.status == 'completed',
            Payment.payment_date >= twelve_months_ago
        ).group_by('month').order_by('month').all()
        
        # Payment method distribution
        payment_methods = db.session.query(
            Payment.payment_method,
            func.count(Payment.id),
            func.sum(Payment.amount)
        ).filter_by(status='completed').group_by(Payment.payment_method).all()
        
        # Recent high-value payments
        high_value_payments = Payment.query.filter(
            Payment.status == 'completed',
            Payment.amount >= 50
        ).order_by(Payment.payment_date.desc()).limit(10).all()
        
        return jsonify({
            'revenue_by_type': {ptype: float(amount) for ptype, amount in revenue_by_type},
            'monthly_revenue_trend': [
                {
                    'month': month.strftime('%Y-%m') if month else None,
                    'revenue': float(revenue)
                } for month, revenue in monthly_revenue
            ],
            'payment_methods': [
                {
                    'method': method,
                    'count': count,
                    'total_amount': float(amount)
                } for method, count, amount in payment_methods
            ],
            'high_value_payments': [payment.to_dict() for payment in high_value_payments]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@dashboard_bp.route('/attendance', methods=['GET'])
@require_admin
def get_attendance_reports():
    try:
        # Daily attendance (last 30 days)
        thirty_days_ago = datetime.utcnow() - timedelta(days=30)
        daily_attendance = db.session.query(
            func.date(ClassSchedule.date).label('date'),
            func.count(Booking.id).label('attendance')
        ).join(Booking, ClassSchedule.id == Booking.class_id)\
         .filter(
             ClassSchedule.date >= thirty_days_ago.date(),
             Booking.status == 'confirmed'
         ).group_by(func.date(ClassSchedule.date))\
         .order_by(func.date(ClassSchedule.date)).all()
        
        # Peak hours analysis
        peak_hours = db.session.query(
            func.extract('hour', ClassSchedule.start_time).label('hour'),
            func.count(Booking.id).label('bookings')
        ).join(Booking, ClassSchedule.id == Booking.class_id)\
         .filter(Booking.status == 'confirmed')\
         .group_by(func.extract('hour', ClassSchedule.start_time))\
         .order_by(func.count(Booking.id).desc()).all()
        
        # Member attendance frequency
        member_attendance = db.session.query(
            User.first_name,
            User.last_name,
            func.count(Booking.id).label('classes_attended')
        ).join(Member, User.id == Member.user_id)\
         .join(Booking, Member.id == Booking.member_id)\
         .filter(Booking.status == 'confirmed')\
         .group_by(User.id, User.first_name, User.last_name)\
         .order_by(func.count(Booking.id).desc()).limit(10).all()
        
        return jsonify({
            'daily_attendance': [
                {
                    'date': date.isoformat() if date else None,
                    'attendance': attendance
                } for date, attendance in daily_attendance
            ],
            'peak_hours': [
                {
                    'hour': int(hour) if hour else 0,
                    'bookings': bookings
                } for hour, bookings in peak_hours
            ],
            'top_members': [
                {
                    'name': f"{first_name} {last_name}",
                    'classes_attended': classes_attended
                } for first_name, last_name, classes_attended in member_attendance
            ]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

