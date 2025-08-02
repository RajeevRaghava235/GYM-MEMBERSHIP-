from flask import Blueprint, request, jsonify, session
from datetime import datetime
from src.models.user import User, db
import logging

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['POST'])
def login():
    try:
        data = request.get_json()
        username = data.get('username')
        password = data.get('password')
        logging.info(f'Login attempt for username: {username}')
        if not username or not password:
            logging.warning('Username or password missing')
            return jsonify({'error': 'Username and password are required'}), 400

        user = User.query.filter_by(username=username).first()
        if user:
            logging.info(f'User found: {user.username}, is_active: {user.is_active}')
        if user and user.check_password(password) and user.is_active:
            # Update last login
            user.last_login = datetime.utcnow()
            db.session.commit()
            
            # Store user info in session
            session['user_id'] = user.id
            session['username'] = user.username
            session['role'] = user.role
            logging.info(f'Login successful for user: {user.username}')
            return jsonify({
                'message': 'Login successful',
                'user': user.to_dict()
            }), 200
        else:
            logging.warning('Invalid credentials or inactive user')
            return jsonify({'error': 'Invalid credentials'}), 401

    except Exception as e:
        logging.error(f'Login error: {e}')
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/logout', methods=['POST'])
def logout():
    try:
        session.clear()
        return jsonify({'message': 'Logout successful'}), 200
    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/register', methods=['POST'])
def register():
    try:
        data = request.get_json()
        username = data.get('username')
        email = data.get('email')
        password = data.get('password')
        first_name = data.get('first_name')
        last_name = data.get('last_name')
        role = data.get('role', 'member')

        if not all([username, email, password, first_name, last_name]):
            return jsonify({'error': 'All fields are required'}), 400

        # Check if user already exists
        if User.query.filter_by(username=username).first():
            return jsonify({'error': 'Username already exists'}), 400
        
        if User.query.filter_by(email=email).first():
            return jsonify({'error': 'Email already exists'}), 400

        # Create new user
        user = User(
            username=username,
            email=email,
            first_name=first_name,
            last_name=last_name,
            role=role
        )
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        # Automatically create a Member profile for new members
        if role == 'member':
            from src.models.member import Member
            from datetime import datetime, timedelta
            member = Member(
                user_id=user.id,
                membership_type='basic',
                membership_start=datetime.utcnow(),
                membership_end=datetime.utcnow() + timedelta(days=30),
                status='active'
            )
            db.session.add(member)
        db.session.commit()

        return jsonify({
            'message': 'User registered successfully',
            'user': user.to_dict()
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/profile', methods=['GET'])
def get_profile():
    try:
        if 'user_id' not in session:
            return jsonify({'error': 'Not authenticated'}), 401

        user = User.query.get(session['user_id'])
        if not user:
            return jsonify({'error': 'User not found'}), 404

        return jsonify(user.to_dict()), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500

@auth_bp.route('/check-session', methods=['GET'])
def check_session():
    try:
        logging.info(f'Check session: user_id in session: {session.get("user_id")}')
        if 'user_id' in session:
            user = User.query.get(session['user_id'])
            if user and user.is_active:
                logging.info(f'User authenticated: {user.username}')
                return jsonify({
                    'authenticated': True,
                    'user': user.to_dict()
                }), 200
        logging.info('User not authenticated')
        return jsonify({'authenticated': False}), 200

    except Exception as e:
        logging.error(f'Check session error: {e}')
        return jsonify({'error': str(e)}), 500

