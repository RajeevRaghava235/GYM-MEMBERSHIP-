#!/usr/bin/env python3

import os
import sys
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

from datetime import datetime, timedelta, date, time
from src.models.user import User, db
from src.models.member import Member
from src.models.class_schedule import ClassSchedule
from src.models.booking import Booking
from src.models.payment import Payment
from src.main import app

def create_seed_data():
    with app.app_context():
        # Clear existing data
        db.drop_all()
        db.create_all()
        
        print("Creating seed data...")
        
        # Create admin user
        admin = User(
            username='admin',
            email='admin@fitflow.com',
            first_name='Admin',
            last_name='User',
            role='admin'
        )
        admin.set_password('admin123')
        db.session.add(admin)
        
        # Create instructor users
        instructor1 = User(
            username='instructor1',
            email='sarah@fitflow.com',
            first_name='Sarah',
            last_name='Johnson',
            role='instructor'
        )
        instructor1.set_password('instructor123')
        db.session.add(instructor1)
        
        instructor2 = User(
            username='instructor2',
            email='mike@fitflow.com',
            first_name='Mike',
            last_name='Wilson',
            role='instructor'
        )
        instructor2.set_password('instructor123')
        db.session.add(instructor2)
        
        # Create member users
        member_users = [
            ('john_doe', 'john@example.com', 'John', 'Doe'),
            ('jane_smith', 'jane@example.com', 'Jane', 'Smith'),
            ('bob_brown', 'bob@example.com', 'Bob', 'Brown'),
            ('alice_green', 'alice@example.com', 'Alice', 'Green'),
            ('charlie_white', 'charlie@example.com', 'Charlie', 'White')
        ]
        
        users = []
        for username, email, first_name, last_name in member_users:
            user = User(
                username=username,
                email=email,
                first_name=first_name,
                last_name=last_name,
                role='member'
            )
            user.set_password('member123')
            db.session.add(user)
            users.append(user)
        
        db.session.commit()
        
        # Create member profiles
        membership_types = ['basic', 'premium', 'vip', 'basic', 'premium']
        members = []
        
        for i, user in enumerate(users):
            member = Member(
                user_id=user.id,
                membership_type=membership_types[i],
                membership_start=datetime.utcnow() - timedelta(days=30),
                membership_end=datetime.utcnow() + timedelta(days=30),
                phone=f'+1-555-{1000 + i:04d}',
                emergency_contact=f'Emergency Contact {i+1}',
                status='active'
            )
            db.session.add(member)
            members.append(member)
        
        db.session.commit()
        
        # Create class schedules
        class_data = [
            ('Morning Yoga', instructor1.id, 15.0, 'Start your day with peaceful yoga practice'),
            ('HIIT Training', instructor2.id, 20.0, 'High-intensity interval training for maximum results'),
            ('Strength Training', instructor1.id, 25.0, 'Build muscle and strength with our expert guidance'),
            ('Cardio Blast', instructor2.id, 18.0, 'High-energy cardio workout to boost your fitness'),
            ('Pilates', instructor1.id, 22.0, 'Core strengthening and flexibility training'),
            ('Zumba', instructor2.id, 16.0, 'Dance your way to fitness with our fun Zumba classes')
        ]
        
        classes = []
        today = date.today()
        
        for i, (name, instructor_id, price, description) in enumerate(class_data):
            # Create classes for the next 7 days
            for day_offset in range(7):
                class_date = today + timedelta(days=day_offset)
                
                # Morning class
                morning_class = ClassSchedule(
                    class_name=name,
                    instructor_id=instructor_id,
                    date=class_date,
                    start_time=time(9, 0),  # 9:00 AM
                    end_time=time(10, 0),   # 10:00 AM
                    capacity=20,
                    price=price,
                    description=description,
                    status='active'
                )
                db.session.add(morning_class)
                classes.append(morning_class)
                
                # Evening class
                evening_class = ClassSchedule(
                    class_name=name,
                    instructor_id=instructor_id,
                    date=class_date,
                    start_time=time(18, 0),  # 6:00 PM
                    end_time=time(19, 0),    # 7:00 PM
                    capacity=20,
                    price=price,
                    description=description,
                    status='active'
                )
                db.session.add(evening_class)
                classes.append(evening_class)
        
        db.session.commit()
        
        # Create some bookings
        import random
        bookings = []
        
        for member in members[:3]:  # First 3 members have bookings
            # Book 2-3 random classes
            member_classes = random.sample(classes[:20], random.randint(2, 3))
            
            for class_schedule in member_classes:
                booking = Booking(
                    member_id=member.id,
                    class_id=class_schedule.id,
                    booking_date=datetime.utcnow() - timedelta(days=random.randint(0, 5)),
                    status='confirmed',
                    payment_status='paid' if class_schedule.price > 0 else 'paid'
                )
                db.session.add(booking)
                bookings.append(booking)
        
        db.session.commit()
        
        # Create payment records
        payments = []
        
        # Membership payments
        for member in members:
            payment_amount = {
                'basic': 29.99,
                'premium': 49.99,
                'vip': 79.99
            }[member.membership_type]
            
            payment = Payment(
                member_id=member.id,
                amount=payment_amount,
                payment_type='membership',
                payment_method='credit_card',
                transaction_id=f'MEM_{member.id:04d}_{datetime.utcnow().strftime("%Y%m")}',
                status='completed',
                payment_date=datetime.utcnow() - timedelta(days=random.randint(1, 30)),
                description=f'{member.membership_type.title()} membership - monthly'
            )
            db.session.add(payment)
            payments.append(payment)
        
        # Class payments
        for booking in bookings:
            if booking.class_schedule.price > 0:
                payment = Payment(
                    member_id=booking.member_id,
                    amount=booking.class_schedule.price,
                    payment_type='class',
                    payment_method=random.choice(['credit_card', 'debit_card']),
                    transaction_id=f'CLS_{booking.id:04d}_{datetime.utcnow().strftime("%Y%m%d")}',
                    status='completed',
                    payment_date=booking.booking_date,
                    description=f'Payment for {booking.class_schedule.class_name}'
                )
                db.session.add(payment)
                payments.append(payment)
        
        db.session.commit()
        
        print(f"Seed data created successfully!")
        print(f"- Users: {User.query.count()}")
        print(f"- Members: {Member.query.count()}")
        print(f"- Classes: {ClassSchedule.query.count()}")
        print(f"- Bookings: {Booking.query.count()}")
        print(f"- Payments: {Payment.query.count()}")
        
        print("\nDemo accounts:")
        print("Admin: admin / admin123")
        print("Instructor: instructor1 / instructor123")
        print("Member: john_doe / member123")

if __name__ == '__main__':
    create_seed_data()

