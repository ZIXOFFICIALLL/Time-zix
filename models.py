from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
import secrets

db = SQLAlchemy()

class ActivationCode(db.Model):
    __tablename__ = 'activation_codes'
    
    id = db.Column(db.Integer, primary_key=True)
    code = db.Column(db.String(50), unique=True, nullable=False)
    username = db.Column(db.String(100), nullable=False)
    password = db.Column(db.String(100), nullable=False)
    associated_name = db.Column(db.String(100), nullable=True)
    expiration_date = db.Column(db.DateTime, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    def to_dict(self):
        return {
            'id': self.id,
            'code': self.code,
            'username': self.username,
            'associated_name': self.associated_name,
            'expiration_date': self.expiration_date.isoformat(),
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat()
        }
    
    def is_expired(self):
        return datetime.utcnow() > self.expiration_date