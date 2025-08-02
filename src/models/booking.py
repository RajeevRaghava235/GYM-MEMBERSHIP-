from datetime import datetime
from src.models.user import db

class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    member_id = db.Column(db.Integer, db.ForeignKey('member.id'), nullable=False)
    class_id = db.Column(db.Integer, db.ForeignKey('class_schedule.id'), nullable=False)
    booking_date = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    status = db.Column(db.String(20), nullable=False, default='confirmed')  # confirmed, cancelled, completed
    payment_status = db.Column(db.String(20), nullable=False, default='pending')  # pending, paid, refunded
    notes = db.Column(db.Text)
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    member = db.relationship('Member', backref='bookings')
    class_schedule = db.relationship('ClassSchedule', backref='bookings')

    def __repr__(self):
        return f'<Booking {self.id} - Member {self.member_id} - Class {self.class_id}>'

    def to_dict(self):
        return {
            'id': self.id,
            'member_id': self.member_id,
            'class_id': self.class_id,
            'class_name': self.class_schedule.class_name if self.class_schedule else None,
            'class_date': self.class_schedule.date.isoformat() if self.class_schedule and self.class_schedule.date else None,
            'class_time': self.class_schedule.start_time.strftime('%H:%M') if self.class_schedule and self.class_schedule.start_time else None,
            'booking_date': self.booking_date.isoformat() if self.booking_date else None,
            'status': self.status,
            'payment_status': self.payment_status,
            'notes': self.notes,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

