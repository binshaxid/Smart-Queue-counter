from datetime import datetime
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class Admin(db.Model, UserMixin):
    """Administrator model for managing queue system and counters."""
    __tablename__ = "admins"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    username = db.Column(db.String(50), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    full_name = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.now)

    def set_password(self, password: str):
        self.password_hash = generate_password_hash(password)

    def check_password(self, password: str) -> bool:
        return check_password_hash(self.password_hash, password)

    def to_dict(self):
        return {
            "id": self.id,
            "username": self.username,
            "full_name": self.full_name,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None
        }


class Customer(db.Model):
    """Customer requesting a queue token."""
    __tablename__ = "customers"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    name = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    # Relationships
    tokens = db.relationship("Token", backref="customer", lazy=True, cascade="all, delete-orphan")

    def to_dict(self):
        return {
            "id": self.id,
            "name": self.name,
            "phone": self.phone or "",
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None
        }


class ServiceCategory(db.Model):
    """Service departments or categories (e.g., Accounts, Enquiries)."""
    __tablename__ = "service_categories"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    category_code = db.Column(db.String(10), unique=True, nullable=False)
    category_name = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=True)
    avg_service_time_mins = db.Column(db.Integer, default=5)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    # Relationships
    counters = db.relationship("ServiceCounter", backref="service_category", lazy=True)
    tokens = db.relationship("Token", backref="service_category", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "category_code": self.category_code,
            "category_name": self.category_name,
            "description": self.description or "",
            "avg_service_time_mins": self.avg_service_time_mins,
            "is_active": self.is_active,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None
        }


class ServiceCounter(db.Model):
    """Physical counter desk where tokens are served."""
    __tablename__ = "service_counters"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    counter_name = db.Column(db.String(50), nullable=False)
    service_category_id = db.Column(db.Integer, db.ForeignKey("service_categories.id", ondelete="SET NULL"), nullable=True)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.now)

    # Relationships
    tokens = db.relationship("Token", backref="assigned_counter", lazy=True)

    def to_dict(self):
        return {
            "id": self.id,
            "counter_name": self.counter_name,
            "service_category_id": self.service_category_id,
            "category_name": self.service_category.category_name if self.service_category else "All Categories",
            "is_active": self.is_active
        }


class Token(db.Model):
    """Queue Token issued to a customer."""
    __tablename__ = "tokens"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    token_number = db.Column(db.String(20), nullable=False, index=True)
    customer_id = db.Column(db.Integer, db.ForeignKey("customers.id", ondelete="CASCADE"), nullable=False)
    service_category_id = db.Column(db.Integer, db.ForeignKey("service_categories.id", ondelete="CASCADE"), nullable=False)
    counter_id = db.Column(db.Integer, db.ForeignKey("service_counters.id", ondelete="SET NULL"), nullable=True)
    
    # Status can be: 'waiting', 'serving', 'completed', 'skipped', 'cancelled'
    status = db.Column(db.String(20), default="waiting", nullable=False, index=True)
    
    created_at = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    called_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)

    # Relationships
    history_entries = db.relationship("QueueHistory", backref="token", lazy=True, cascade="all, delete-orphan")

    def to_dict(self, position=None, wait_time=None):
        return {
            "id": self.id,
            "token_number": self.token_number,
            "customer_id": self.customer_id,
            "customer_name": self.customer.name if self.customer else "Unknown",
            "service_category_id": self.service_category_id,
            "category_name": self.service_category.category_name if self.service_category else "General",
            "category_code": self.service_category.category_code if self.service_category else "GEN",
            "counter_id": self.counter_id,
            "counter_name": self.assigned_counter.counter_name if self.assigned_counter else "Unassigned",
            "status": self.status,
            "created_at": self.created_at.strftime("%Y-%m-%d %H:%M:%S") if self.created_at else None,
            "created_time": self.created_at.strftime("%I:%M %p") if self.created_at else None,
            "called_at": self.called_at.strftime("%Y-%m-%d %H:%M:%S") if self.called_at else None,
            "completed_at": self.completed_at.strftime("%Y-%m-%d %H:%M:%S") if self.completed_at else None,
            "position": position,
            "estimated_wait_time": wait_time
        }


class QueueHistory(db.Model):
    """Audit log tracking every action performed on tokens."""
    __tablename__ = "queue_history"

    id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    token_id = db.Column(db.Integer, db.ForeignKey("tokens.id", ondelete="CASCADE"), nullable=False, index=True)
    action = db.Column(db.String(50), nullable=False) # GENERATED, CALLED, RECALLED, COMPLETED, SKIPPED, CANCELLED, RESET
    action_time = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    performed_by = db.Column(db.String(50), default="System")
    description = db.Column(db.String(255), nullable=True)

    def to_dict(self):
        return {
            "id": self.id,
            "token_id": self.token_id,
            "action": self.action,
            "action_time": self.action_time.strftime("%Y-%m-%d %H:%M:%S") if self.action_time else None,
            "performed_by": self.performed_by,
            "description": self.description or ""
        }
