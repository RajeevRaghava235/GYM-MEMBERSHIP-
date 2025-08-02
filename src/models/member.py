from datetime import datetime
from src.models.user import db

class Member(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    membership_type = db.Column(db.String(50), nullable=False, default='basic')  # basic, premium, vip
    membership_start = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    membership_end = db.Column(db.DateTime, nullable=False)
    phone = db.Column(db.String(20))
    emergency_contact = db.Column(db.String(100))
    status = db.Column(db.String(20), nullable=False, default='active')  # active, inactive, suspended
    created_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationship
    user = db.relationship('User', backref=db.backref('member', uselist=False))

    def __repr__(self):
        return f'<Member {self.id} - {self.membership_type}>'

    def to_dict(self):
        return {
            'id': self.id,
            'user_id': self.user_id,
            'membership_type': self.membership_type,
            'membership_start': self.membership_start.isoformat() if self.membership_start else None,
            'membership_end': self.membership_end.isoformat() if self.membership_end else None,
            'phone': self.phone,
            'emergency_contact': self.emergency_contact,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }

