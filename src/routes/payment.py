from flask import Blueprint, request, jsonify, session
from datetime import datetime, timedelta
import uuid
from src.models.user import User, db
from src.models.member import Member
from src.models.payment import Payment

payment_bp = Blueprint('payments', __name__)

def require_auth(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@payment_bp.route('/history', methods=['GET'])
@require_auth
def get_payment_history():
    try:
        user_id = session['user_id']
        user = User.query.get(user_id)
        
        if user.role == 'admin':
            # Admin can see all payments
            payments = Payment.query.order_by(Payment.payment_date.desc()).all()
        else:
            # Members see only their payments
            member = Member.query.filter_by(user_id=user_id).first()
            if not member:
                return jsonify({'error': 'Member profile not found'}), 404
            payments = Payment.query.filter_by(member_id=member.id).order_by(Payment.payment_date.desc()).all()

        return jsonify([payment.to_dict() for payment in payments]), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/process-membership', methods=['POST'])
@require_auth
def process_membership_payment():
    try:
        user_id = session['user_id']
        member = Member.query.filter_by(user_id=user_id).first()
        
        if not member:
            return jsonify({'error': 'Member profile not found'}), 404

        data = request.get_json()
        membership_type = data.get('membership_type', 'basic')
        duration = data.get('duration', 'monthly')
        payment_method = data.get('payment_method', 'credit_card')
        password = data.get('password')

        # Verify password
        if not password:
            return jsonify({'error': 'Password is required to confirm payment'}), 400
        
        user = User.query.get(user_id)
        if not user or not user.check_password(password):
            return jsonify({'error': 'Invalid password'}), 401

        # Define membership prices
        membership_prices = {
            'basic': {'monthly': 29.99, 'quarterly': 79.99, 'yearly': 299.99},
            'premium': {'monthly': 49.99, 'quarterly': 134.99, 'yearly': 499.99},
            'vip': {'monthly': 79.99, 'quarterly': 214.99, 'yearly': 799.99}
        }

        if membership_type not in membership_prices:
            return jsonify({'error': 'Invalid membership type'}), 400
        
        if duration not in membership_prices[membership_type]:
            return jsonify({'error': 'Invalid duration'}), 400

        amount = membership_prices[membership_type][duration]

        # Simulate payment processing (in real app, integrate with payment gateway)
        transaction_id = f"MEM_{uuid.uuid4().hex[:8].upper()}"
        
        # Create payment record
        payment = Payment(
            member_id=member.id,
            amount=amount,
            payment_type='membership',
            payment_method=payment_method,
            transaction_id=transaction_id,
            status='completed',
            description=f"{membership_type.title()} membership - {duration}"
        )
        
        db.session.add(payment)

        # Update member's membership
        member.membership_type = membership_type
        
        # Extend membership duration
        duration_days = {
            'monthly': 30,
            'quarterly': 90,
            'yearly': 365
        }
        
        # If current membership is expired, start from now
        start_date = max(datetime.utcnow(), member.membership_end) if member.membership_end else datetime.utcnow()
        member.membership_end = start_date + timedelta(days=duration_days[duration])
        member.status = 'active'
        member.updated_at = datetime.utcnow()

        db.session.commit()

        return jsonify({
            'message': 'Payment processed successfully',
            'payment': payment.to_dict(),
            'membership_end': member.membership_end.isoformat()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/membership-prices', methods=['GET'])
def get_membership_prices():
    try:
        prices = {
            'basic': {
                'monthly': 29.99,
                'quarterly': 79.99,
                'yearly': 299.99,
                'description': 'Access to gym equipment and basic facilities'
            },
            'premium': {
                'monthly': 49.99,
                'quarterly': 134.99,
                'yearly': 499.99,
                'description': 'Everything in Basic plus group classes and nutrition consultation'
            },
            'vip': {
                'monthly': 79.99,
                'quarterly': 214.99,
                'yearly': 799.99,
                'description': 'Everything in Premium plus personal training and priority booking'
            }
        }
        
        return jsonify(prices), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/process-class', methods=['POST'])
@require_auth
def process_class_payment():
    try:
        user_id = session['user_id']
        member = Member.query.filter_by(user_id=user_id).first()
        
        if not member:
            return jsonify({'error': 'Member profile not found'}), 404

        data = request.get_json()
        class_id = data.get('class_id')
        payment_method = data.get('payment_method', 'credit_card')
        password = data.get('password')

        if not class_id:
            return jsonify({'error': 'class_id is required'}), 400

        # Verify password
        if not password:
            return jsonify({'error': 'Password is required to confirm payment'}), 400
        
        user = User.query.get(user_id)
        if not user or not user.check_password(password):
            return jsonify({'error': 'Invalid password'}), 401

        # Get class details
        from src.models.class_schedule import ClassSchedule
        class_schedule = ClassSchedule.query.get(class_id)
        if not class_schedule:
            return jsonify({'error': 'Class not found'}), 404

        amount = class_schedule.price

        # Simulate payment processing
        transaction_id = f"CLS_{uuid.uuid4().hex[:8].upper()}"
        
        # Create payment record
        payment = Payment(
            member_id=member.id,
            amount=amount,
            payment_type='class',
            payment_method=payment_method,
            transaction_id=transaction_id,
            status='completed',
            description=f"Payment for {class_schedule.class_name} on {class_schedule.date}"
        )
        
        db.session.add(payment)
        db.session.commit()

        return jsonify({
            'message': 'Payment processed successfully',
            'payment': payment.to_dict()
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/<int:payment_id>', methods=['GET'])
@require_auth
def get_payment(payment_id):
    try:
        user_id = session['user_id']
        user = User.query.get(user_id)
        payment = Payment.query.get_or_404(payment_id)
        
        # Check access permissions
        if user.role != 'admin':
            member = Member.query.filter_by(user_id=user_id).first()
            if not member or payment.member_id != member.id:
                return jsonify({'error': 'Access denied'}), 403

        return jsonify(payment.to_dict()), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@payment_bp.route('/stats', methods=['GET'])
@require_auth
def get_payment_stats():
    try:
        user = User.query.get(session['user_id'])
        if user.role != 'admin':
            return jsonify({'error': 'Admin access required'}), 403

        # Get payment statistics
        from sqlalchemy import func
        
        # Total revenue
        total_revenue = db.session.query(func.sum(Payment.amount)).filter_by(status='completed').scalar() or 0
        
        # Revenue by type
        revenue_by_type = db.session.query(
            Payment.payment_type,
            func.sum(Payment.amount)
        ).filter_by(status='completed').group_by(Payment.payment_type).all()
        
        # Recent payments
        recent_payments = Payment.query.filter_by(status='completed').order_by(Payment.payment_date.desc()).limit(10).all()
        
        # Monthly revenue (current month)
        current_month_start = datetime.now().replace(day=1, hour=0, minute=0, second=0, microsecond=0)
        monthly_revenue = db.session.query(func.sum(Payment.amount)).filter(
            Payment.status == 'completed',
            Payment.payment_date >= current_month_start
        ).scalar() or 0

        return jsonify({
            'total_revenue': total_revenue,
            'monthly_revenue': monthly_revenue,
            'revenue_by_type': {ptype: float(amount) for ptype, amount in revenue_by_type},
            'recent_payments': [payment.to_dict() for payment in recent_payments]
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

