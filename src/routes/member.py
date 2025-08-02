from flask import Blueprint, request, jsonify, session
from datetime import datetime, timedelta
from src.models.user import User, db
from src.models.member import Member

member_bp = Blueprint('member', __name__)

def require_auth(f):
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            return jsonify({'error': 'Authentication required'}), 401
        return f(*args, **kwargs)
    decorated_function.__name__ = f.__name__
    return decorated_function

@member_bp.route('/my-profile', methods=['GET'])
@require_auth
def get_my_profile():
    try:
        user_id = session['user_id']
        member = Member.query.filter_by(user_id=user_id).first()
        
        if not member:
            return jsonify({'error': 'Member profile not found'}), 404

        member_data = member.to_dict()
        member_data['user'] = member.user.to_dict()
        
        return jsonify(member_data), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@member_bp.route('/my-profile', methods=['PUT'])
@require_auth
def update_my_profile():
    try:
        user_id = session['user_id']
        member = Member.query.filter_by(user_id=user_id).first()
        
        if not member:
            return jsonify({'error': 'Member profile not found'}), 404

        data = request.get_json()
        
        # Update member fields
        if 'phone' in data:
            member.phone = data['phone']
        if 'emergency_contact' in data:
            member.emergency_contact = data['emergency_contact']
        
        # Update user fields
        user = member.user
        if 'first_name' in data:
            user.first_name = data['first_name']
        if 'last_name' in data:
            user.last_name = data['last_name']
        if 'email' in data:
            # Check if email is already taken by another user
            existing_user = User.query.filter_by(email=data['email']).first()
            if existing_user and existing_user.id != user.id:
                return jsonify({'error': 'Email already exists'}), 400
            user.email = data['email']

        member.updated_at = datetime.utcnow()
        db.session.commit()

        member_data = member.to_dict()
        member_data['user'] = user.to_dict()
        
        return jsonify({
            'message': 'Profile updated successfully',
            'member': member_data
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@member_bp.route('/create-profile', methods=['POST'])
@require_auth
def create_member_profile():
    try:
        user_id = session['user_id']
        
        # Check if member profile already exists
        existing_member = Member.query.filter_by(user_id=user_id).first()
        if existing_member:
            return jsonify({'error': 'Member profile already exists'}), 400

        data = request.get_json()
        membership_type = data.get('membership_type', 'basic')
        duration_days = data.get('duration_days', 30)
        
        # Create member profile
        member = Member(
            user_id=user_id,
            membership_type=membership_type,
            membership_start=datetime.utcnow(),
            membership_end=datetime.utcnow() + timedelta(days=duration_days),
            phone=data.get('phone'),
            emergency_contact=data.get('emergency_contact')
        )
        
        db.session.add(member)
        db.session.commit()

        member_data = member.to_dict()
        member_data['user'] = member.user.to_dict()
        
        return jsonify({
            'message': 'Member profile created successfully',
            'member': member_data
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@member_bp.route('/all', methods=['GET'])
@require_auth
def get_all_members():
    try:
        # Check if user is admin
        user = User.query.get(session['user_id'])
        if user.role != 'admin':
            return jsonify({'error': 'Admin access required'}), 403

        members = Member.query.all()
        members_data = []
        
        for member in members:
            member_data = member.to_dict()
            member_data['user'] = member.user.to_dict()
            members_data.append(member_data)
        
        return jsonify(members_data), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@member_bp.route('/<int:member_id>', methods=['GET'])
@require_auth
def get_member(member_id):
    try:
        # Check if user is admin or accessing their own profile
        user = User.query.get(session['user_id'])
        member = Member.query.get_or_404(member_id)
        
        if user.role != 'admin' and member.user_id != user.id:
            return jsonify({'error': 'Access denied'}), 403

        member_data = member.to_dict()
        member_data['user'] = member.user.to_dict()
        
        return jsonify(member_data), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

