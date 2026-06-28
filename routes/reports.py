from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, make_response
from flask_login import login_required, current_user
from models import db, Product, Transaction
from routes.auth import admin_required
from sqlalchemy import func
from datetime import datetime, timedelta
import csv
import io

# Create reports blueprint
reports_bp = Blueprint('reports', __name__)


@reports_bp.route('/')
@login_required
def index():
    """
    Display reports page with various inventory reports.
    """
    # Get report types
    low_stock = Product.query.filter(
        Product.quantity > 0,
        Product.quantity < 5
    ).order_by(Product.quantity.asc()).all()
    
    out_of_stock = Product.query.filter(
        Product.quantity == 0
    ).order_by(Product.name.asc()).all()
    
    # Get category summary
    category_summary = db.session.query(
        Product.category,
        func.count(Product.id).label('product_count'),
        func.sum(Product.quantity).label('total_quantity'),
        func.avg(Product.price).label('avg_price')
    ).group_by(Product.category).all()
    
    # Get stock value summary
    total_products = Product.query.count()
    total_quantity = db.session.query(func.sum(Product.quantity)).scalar() or 0
    total_value = db.session.query(func.sum(Product.price * Product.quantity)).scalar() or 0
    
    # Get recent transactions summary
    today = datetime.utcnow().date()
    week_ago = today - timedelta(days=7)
    
    weekly_transactions = Transaction.query.filter(
        func.date(Transaction.timestamp) >= week_ago
    ).count()
    
    return render_template(
        'reports.html',
        low_stock=low_stock,
        out_of_stock=out_of_stock,
        category_summary=category_summary,
        total_products=total_products,
        total_quantity=total_quantity,
        total_value=total_value,
        weekly_transactions=weekly_transactions
    )


@reports_bp.route('/low-stock')
@login_required
def low_stock():
    """
    Display low stock report (quantity < 5 and > 0).
    """
    low_stock = Product.query.filter(
        Product.quantity > 0,
        Product.quantity < 5
    ).order_by(Product.quantity.asc()).all()
    
    return render_template(
        'reports/low_stock.html',
        products=low_stock,
        title='Low Stock Report'
    )


@reports_bp.route('/out-of-stock')
@login_required
def out_of_stock():
    """
    Display out of stock report (quantity = 0).
    """
    out_of_stock = Product.query.filter(
        Product.quantity == 0
    ).order_by(Product.name.asc()).all()
    
    return render_template(
        'reports/out_of_stock.html',
        products=out_of_stock,
        title='Out of Stock Report'
    )


@reports_bp.route('/category')
@login_required
def category():
    """
    Display category-wise inventory summary.
    """
    category_summary = db.session.query(
        Product.category,
        func.count(Product.id).label('product_count'),
        func.sum(Product.quantity).label('total_quantity'),
        func.avg(Product.price).label('avg_price'),
        func.min(Product.price).label('min_price'),
        func.max(Product.price).label('max_price')
    ).group_by(Product.category).order_by(func.sum(Product.quantity).desc()).all()
    
    return render_template(
        'reports/category.html',
        category_summary=category_summary,
        title='Category Report'
    )


@reports_bp.route('/download/<report_type>')
@login_required
def download_csv(report_type):
    """
    Download report as CSV file.
    
    Parameters:
    - report_type: Type of report ('low-stock', 'out-of-stock', 'category')
    """
    # Create CSV in memory
    output = io.StringIO()
    writer = csv.writer(output)
    
    # Write header
    if report_type == 'low-stock':
        writer.writerow(['ID', 'Name', 'SKU', 'Category', 'Price', 'Quantity', 'Supplier'])
        products = Product.query.filter(
            Product.quantity > 0,
            Product.quantity < 5
        ).order_by(Product.quantity.asc()).all()
        
        for product in products:
            writer.writerow([
                product.id,
                product.name,
                product.sku,
                product.category,
                float(product.price),
                product.quantity,
                product.supplier or ''
            ])
        
        filename = f'low_stock_report_{datetime.utcnow().strftime("%Y%m%d")}.csv'
        
    elif report_type == 'out-of-stock':
        writer.writerow(['ID', 'Name', 'SKU', 'Category', 'Price', 'Supplier'])
        products = Product.query.filter(
            Product.quantity == 0
        ).order_by(Product.name.asc()).all()
        
        for product in products:
            writer.writerow([
                product.id,
                product.name,
                product.sku,
                product.category,
                float(product.price),
                product.supplier or ''
            ])
        
        filename = f'out_of_stock_report_{datetime.utcnow().strftime("%Y%m%d")}.csv'
        
    elif report_type == 'category':
        writer.writerow(['Category', 'Product Count', 'Total Quantity', 'Average Price', 'Min Price', 'Max Price'])
        summary = db.session.query(
            Product.category,
            func.count(Product.id).label('product_count'),
            func.sum(Product.quantity).label('total_quantity'),
            func.avg(Product.price).label('avg_price'),
            func.min(Product.price).label('min_price'),
            func.max(Product.price).label('max_price')
        ).group_by(Product.category).order_by(func.sum(Product.quantity).desc()).all()
        
        for row in summary:
            writer.writerow([
                row.category,
                row.product_count,
                row.total_quantity or 0,
                float(row.avg_price or 0),
                float(row.min_price or 0),
                float(row.max_price or 0)
            ])
        
        filename = f'category_report_{datetime.utcnow().strftime("%Y%m%d")}.csv'
        
    elif report_type == 'full-inventory':
        writer.writerow(['ID', 'Name', 'SKU', 'Category', 'Price', 'Quantity', 'Supplier', 'Low Stock Status'])
        products = Product.query.order_by(Product.name.asc()).all()
        
        for product in products:
            writer.writerow([
                product.id,
                product.name,
                product.sku,
                product.category,
                float(product.price),
                product.quantity,
                product.supplier or '',
                'Yes' if product.is_low_stock else 'No'
            ])
        
        filename = f'full_inventory_report_{datetime.utcnow().strftime("%Y%m%d")}.csv'
        
    else:
        flash('Invalid report type.', 'danger')
        return redirect(url_for('reports.index'))
    
    # Create response
    output.seek(0)
    response = make_response(output.getvalue())
    response.headers['Content-Type'] = 'text/csv'
    response.headers['Content-Disposition'] = f'attachment; filename={filename}'
    
    return response


@reports_bp.route('/api/chart-data')
@login_required
def chart_data():
    """
    API endpoint to get chart data as JSON.
    
    Returns data for:
    - Stock level distribution (pie chart)
    - Category distribution (bar chart)
    - Stock value by category (bar chart)
    """
    # Stock level distribution
    in_stock = Product.query.filter(Product.quantity >= 5).count()
    low_stock = Product.query.filter(Product.quantity > 0, Product.quantity < 5).count()
    out_of_stock = Product.query.filter(Product.quantity == 0).count()
    
    stock_distribution = {
        'labels': ['In Stock', 'Low Stock', 'Out of Stock'],
        'data': [in_stock, low_stock, out_of_stock],
        'colors': ['#22C55E', '#F59E0B', '#EF4444']
    }
    
    # Category distribution
    category_data = db.session.query(
        Product.category,
        func.count(Product.id).label('count')
    ).group_by(Product.category).all()
    
    category_distribution = {
        'labels': [c[0] for c in category_data],
        'data': [c[1] for c in category_data]
    }
    
    # Stock value by category
    value_by_category = db.session.query(
        Product.category,
        func.sum(Product.price * Product.quantity).label('value')
    ).group_by(Product.category).all()
    
    stock_value = {
        'labels': [v[0] for v in value_by_category],
        'data': [float(v[1] or 0) for v in value_by_category]
    }
    
    return jsonify({
        'stock_distribution': stock_distribution,
        'category_distribution': category_distribution,
        'stock_value': stock_value
    })
