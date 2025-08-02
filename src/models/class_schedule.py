from datetime import datetime
from src.models.user import db

class ClassSchedule(db.Model):
    __tablename__ = 'class_schedule'
    
    id = db.Column(db.Integer, primary_key=True)
    class_name = db.Column(db.String(100), nullable=False)
    instructor_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    date = db.Column(db.Date, nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    capacity = db.Column(db.Integer, nullable=False, default=20)
    price = db.Column(db.Float, nullable=False, default=0.0)
    description = db.Column(db.Text)
    status = db.Column(db.String(20), nullable=False, default='active')  # active, cancelled
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship
    instructor = db.relationship('User', backref='classes_taught')

    def __repr__(self):
        return f'<ClassSchedule {self.class_name} - {self.date}>'

    @property
    def available_spots(self):
        from src.models.booking import Booking
        booked_count = Booking.query.filter_by(
            class_id=self.id,
            status='confirmed'
        ).count()
        return max(0, self.capacity - booked_count)

    def to_dict(self):
        return {
            'id': self.id,
            'class_name': self.class_name,
            'instructor_id': self.instructor_id,
            'instructor_name': f"{self.instructor.first_name} {self.instructor.last_name}" if self.instructor else None,
            'date': self.date.isoformat() if self.date else None,
            'start_time': self.start_time.strftime('%H:%M:%S') if self.start_time else None,
            'end_time': self.end_time.strftime('%H:%M:%S') if self.end_time else None,
            'capacity': self.capacity,
            'available_spots': self.available_spots,
            'price': self.price,
            'description': self.description,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

