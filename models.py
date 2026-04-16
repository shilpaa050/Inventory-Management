from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from datetime import datetime
import logging

# Initialize SQLAlchemy
db = SQLAlchemy()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('inventory.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class User(UserMixin, db.Model):
    """
    User model for authentication and authorization.
    
    Attributes:
        id: Primary key
        username: Unique username for login
        email: Unique email address
        password_hash: Hashed password (never stored plain text)
        role: User role ('admin' or 'staff')
        created_at: Account creation timestamp
        is_active: Soft delete flag
    """
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.String(20), nullable=False, default='staff')  # 'admin' or 'staff'
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='user', lazy=True)
    
    def set_password(self, password):
        """Hash and set the user's password."""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Verify the user's password."""
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        """Check if user has admin role."""
        return self.role == 'admin'
    
    def is_staff(self):
        """Check if user has staff role."""
        return self.role == 'staff'
    
    def __repr__(self):
        return f'<User {self.username}>'


class Product(db.Model):
    """
    Product model for inventory items with soft delete support.
    
    Attributes:
        id: Primary key
        name: Product name
        sku: Unique Stock Keeping Unit
        category: Product category
        price: Product price
        quantity: Current stock quantity
        supplier: Supplier name
        description: Product description
        is_active: Soft delete flag
        is_low_stock: Auto-calculated flag for low stock
        created_at: Product creation timestamp
        updated_at: Last update timestamp
    """
    __tablename__ = 'products'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False, index=True)
    sku = db.Column(db.String(50), unique=True, nullable=False, index=True)
    category = db.Column(db.String(100), nullable=False, index=True)
    price = db.Column(db.Numeric(10, 2), nullable=False, default=0.00)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    supplier = db.Column(db.String(200))
    description = db.Column(db.Text)
    is_active = db.Column(db.Boolean, default=True)  # Soft delete
    is_low_stock = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    transactions = db.relationship('Transaction', backref='product', lazy=True)
    
    def update_low_stock_status(self, threshold=5):
        """Update the low stock status based on quantity."""
        self.is_low_stock = self.quantity < threshold
    
    def get_stock_status(self):
        """Get stock status string."""
        if self.quantity == 0:
            return 'Out of Stock'
        elif self.quantity < 5:
            return 'Low Stock'
        return 'In Stock'
    
    def __repr__(self):
        return f'<Product {self.name}>'
    
    def to_dict(self):
        """Convert product to dictionary."""
        return {
            'id': self.id,
            'name': self.name,
            'sku': self.sku,
            'category': self.category,
            'price': float(self.price),
            'quantity': self.quantity,
            'supplier': self.supplier,
            'description': self.description,
            'is_active': self.is_active,
            'is_low_stock': self.is_low_stock,
            'stock_status': self.get_stock_status(),
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None
        }


class Transaction(db.Model):
    """
    Transaction model for tracking all inventory changes.
    
    Action Types:
        - CREATE: Product created
        - UPDATE: Product details updated
        - DELETE: Product deleted (soft delete)
        - STOCK_IN: Stock increased
        - STOCK_OUT: Stock decreased
    
    Attributes:
        id: Primary key
        product_id: Foreign key to Product
        user_id: Foreign key to User who made the change
        action_type: Type of action (CREATE, UPDATE, DELETE, STOCK_IN, STOCK_OUT)
        quantity_changed: Number of items changed (positive or negative)
        timestamp: Transaction timestamp
        notes: Additional notes about the transaction
    """
    __tablename__ = 'transactions'
    
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    action_type = db.Column(db.String(20), nullable=False)  # CREATE, UPDATE, DELETE, STOCK_IN, STOCK_OUT
    quantity_changed = db.Column(db.Integer, nullable=False, default=0)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, index=True)
    notes = db.Column(db.Text)  # Additional notes for stock changes
    
    def __repr__(self):
        return f'<Transaction {self.id}: {self.action_type}>'
    
    def to_dict(self):
        """Convert transaction to dictionary."""
        return {
            'id': self.id,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'user_id': self.user_id,
            'username': self.user.username if self.user else None,
            'action_type': self.action_type,
            'quantity_changed': self.quantity_changed,
            'timestamp': self.timestamp.isoformat() if self.timestamp else None,
            'notes': self.notes
        }
