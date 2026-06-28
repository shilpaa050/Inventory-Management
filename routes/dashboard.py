from flask import Blueprint, render_template, jsonify
from flask_login import login_required, current_user
from models import db, Product, Transaction
from sqlalchemy import func
from datetime import datetime, timedelta

# Create dashboard blueprint
dashboard_bp = Blueprint('dashboard', __name__)


@dashboard_bp.route('/')
@login_required
def index():
    """
    Main dashboard view.
    
    Displays:
    - Total products count
    - Low stock items count
    - Out of stock items count
    - Recently added products
    - Stock level data for charts
    """
    # Get counts for dashboard cards
    total_products = Product.query.count()
    low_stock_count = Product.query.filter(Product.quantity < 5, Product.quantity > 0).count()
    out_of_stock_count = Product.query.filter(Product.quantity == 0).count()
    
    # Get recently added products (last 10)
    recent_products = Product.query.order_by(Product.created_at.desc()).limit(10).all()
    
    # Get stock data for charts
    # Category distribution
    category_data = db.session.query(
        Product.category,
        func.count(Product.id).label('count'),
        func.sum(Product.quantity).label('total_quantity')
    ).group_by(Product.category).all()
    
    # Stock level distribution
    in_stock = Product.query.filter(Product.quantity > 5).count()
    low_stock = low_stock_count
    out_stock = out_of_stock_count
    
    # Get recent transactions
    recent_transactions = Transaction.query.order_by(
        Transaction.timestamp.desc()
    ).limit(10).all()
    
    # Get top products by quantity
    top_products = Product.query.order_by(Product.quantity.desc()).limit(5).all()
    
    return render_template(
        'dashboard.html',
        total_products=total_products,
        low_stock_count=low_stock_count,
        out_of_stock_count=out_of_stock_count,
        recent_products=recent_products,
        category_data=category_data,
        in_stock=in_stock,
        low_stock=low_stock,
        out_stock=out_stock,
        recent_transactions=recent_transactions,
        top_products=top_products
    )


@dashboard_bp.route('/stats')
@login_required
def stats():
    """
    API endpoint to get dashboard statistics as JSON.
    
    Returns:
    - JSON data with dashboard metrics
    """
    total_products = Product.query.count()
    low_stock_count = Product.query.filter(Product.quantity < 5, Product.quantity > 0).count()
    out_of_stock_count = Product.query.filter(Product.quantity == 0).count()
    total_value = db.session.query(func.sum(Product.price * Product.quantity)).scalar() or 0
    
    return jsonify({
        'total_products': total_products,
        'low_stock_count': low_stock_count,
        'out_of_stock_count': out_of_stock_count,
        'total_value': float(total_value)
    })
