# Routes package initialization
from flask import Blueprint

# Create blueprints for each module - import directly from files
def register_blueprints(app):
    """Register all blueprints with the Flask app."""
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
