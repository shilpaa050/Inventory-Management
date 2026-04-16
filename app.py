from flask import Flask
from flask_login import LoginManager
from flask_wtf import CSRFProtect
from models import db, User, Product, logger
from config import config
import os


def create_app(config_name='default'):
    """
    Application factory for creating Flask app instance.
    
    Args:
        config_name: Configuration name ('development', 'production', 'testing')
    
    Returns:
        Flask application instance
    """
    # Create Flask app
    app = Flask(__name__)
    app.config.from_object(config[config_name])
    
    # Initialize database
    db.init_app(app)
    
    # Initialize Flask-Login
    login_manager = LoginManager()
    login_manager.init_app(app)
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        """Load user by ID for Flask-Login."""
        return db.session.get(User, int(user_id))
    
    # Initialize CSRF protection
    csrf = CSRFProtect()
    csrf.init_app(app)
    
    # Register blueprints
    from routes.auth import auth_bp
    from routes.dashboard import dashboard_bp
    from routes.products import products_bp
    from routes.stock import stock_bp
    from routes.reports import reports_bp
    
    app.register_blueprint(auth_bp)
    app.register_blueprint(dashboard_bp)
    app.register_blueprint(products_bp)
    app.register_blueprint(stock_bp)
    app.register_blueprint(reports_bp)
    
    # Create database tables
    with app.app_context():
        # Create tables if they don't exist
        db.create_all()
        
        # Create default admin user if not exists
        if not User.query.filter_by(email='admin@inventory.com').first():
            admin = User(
                username='admin',
                email='admin@inventory.com',
                role='admin'
            )
            admin.set_password('admin123')
            db.session.add(admin)
            
            # Create default staff user
            staff = User(
                username='john',
                email='john@inventory.com',
                role='staff'
            )
            staff.set_password('staff123')
            db.session.add(staff)
            
            db.session.commit()
            logger.info("Default users created")
        
        # Create sample products if none exist
        if Product.query.count() == 0:
            sample_products = [
                # Electronics
                Product(name='Laptop Pro 15', sku='ELEC-001', category='Electronics', price=1299.99, quantity=25, supplier='TechSupply Co'),
                Product(name='Wireless Mouse', sku='ELEC-002', category='Electronics', price=29.99, quantity=150, supplier='TechSupply Co'),
                Product(name='USB-C Hub', sku='ELEC-003', category='Electronics', price=49.99, quantity=3, supplier='TechSupply Co'),  # Low stock
                Product(name='Mechanical Keyboard', sku='ELEC-004', category='Electronics', price=89.99, quantity=0, supplier='TechSupply Co'),  # Out of stock
                Product(name='Monitor 27inch', sku='ELEC-005', category='Electronics', price=349.99, quantity=12, supplier='TechSupply Co'),
                
                # Office Supplies
                Product(name='A4 Paper Ream', sku='OFFC-001', category='Office Supplies', price=8.99, quantity=500, supplier='OfficePlus'),
                Product(name='Ballpoint Pens (Box)', sku='OFFC-002', category='Office Supplies', price=5.99, quantity=200, supplier='OfficePlus'),
                Product(name='Stapler', sku='OFFC-003', category='Office Supplies', price=12.99, quantity=45, supplier='OfficePlus'),
                Product(name='Sticky Notes', sku='OFFC-004', category='Office Supplies', price=3.99, quantity=4, supplier='OfficePlus'),  # Low stock
                Product(name='File Folders (Pack)', sku='OFFC-005', category='Office Supplies', price=15.99, quantity=80, supplier='OfficePlus'),
                
                # Furniture
                Product(name='Office Chair', sku='FURN-001', category='Furniture', price=199.99, quantity=15, supplier='ComfortSeating'),
                Product(name='Standing Desk', sku='FURN-002', category='Furniture', price=449.99, quantity=8, supplier='ComfortSeating'),
                Product(name='Bookshelf', sku='FURN-003', category='Furniture', price=129.99, quantity=2, supplier='ComfortSeating'),  # Low stock
                Product(name='Filing Cabinet', sku='FURN-004', category='Furniture', price=89.99, quantity=0, supplier='ComfortSeating'),  # Out of stock
                
                # Accessories
                Product(name='Laptop Bag', sku='ACCS-001', category='Accessories', price=39.99, quantity=60, supplier='BagWorld'),
                Product(name='Phone Stand', sku='ACCS-002', category='Accessories', price=19.99, quantity=5, supplier='BagWorld'),  # Low stock
                Product(name='Cable Organizer', sku='ACCS-003', category='Accessories', price=9.99, quantity=120, supplier='BagWorld'),
                Product(name='Webcam HD', sku='ACCS-004', category='Accessories', price=79.99, quantity=18, supplier='BagWorld'),
                Product(name='Headphone Stand', sku='ACCS-005', category='Accessories', price=24.99, quantity=35, supplier='BagWorld'),
            ]
            
            for product in sample_products:
                product.update_low_stock_status(5)
                db.session.add(product)
            
            db.session.commit()
            logger.info(f"Created {len(sample_products)} sample products")
        
        logger.info("Application started successfully with fresh database")
    
    return app


# Create app instance
app = create_app(os.environ.get('FLASK_ENV', 'development'))


# Main entry point
if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
