from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify
from flask_login import login_required, current_user
from models import db, Product, Transaction, logger
from routes.auth import admin_required, staff_or_admin_required
from config import Config

# Create stock blueprint
stock_bp = Blueprint('stock', __name__)


def log_stock_transaction(product_id, user_id, action_type, quantity_changed, notes=None):
    """
    Log a stock transaction.
    
    Args:
        product_id: ID of the product
        user_id: ID of the user
        action_type: Type of action (STOCK_IN, STOCK_OUT)
        quantity_changed: Quantity changed
        notes: Additional notes
    """
    try:
        transaction = Transaction(
            product_id=product_id,
            user_id=user_id,
            action_type=action_type,
            quantity_changed=quantity_changed,
            notes=notes
        )
        db.session.add(transaction)
        db.session.commit()
        return True
    except Exception as e:
        logger.error(f"Error logging stock transaction: {e}")
        db.session.rollback()
        return False


@stock_bp.route('/')
@login_required
def index():
    """
    Display stock management page with stock level filters.
    """
    # Get filter parameter
    filter_type = request.args.get('filter', 'all')
    
    # Build query
    query = Product.query.filter_by(is_active=True)
    
    if filter_type == 'out_of_stock':
        query = query.filter(Product.quantity == 0)
    elif filter_type == 'low_stock':
        query = query.filter(Product.quantity > 0, Product.quantity < 5)
    elif filter_type == 'in_stock':
        query = query.filter(Product.quantity >= 5)
    
    products = query.order_by(Product.quantity.asc()).all()
    
    # Get counts
    out_of_stock_count = Product.query.filter_by(is_active=True, quantity=0).count()
    low_stock_count = Product.query.filter(
        Product.is_active == True,
        Product.quantity > 0,
        Product.quantity < 5
    ).count()
    in_stock_count = Product.query.filter(Product.is_active == True, Product.quantity >= 5).count()
    
    return render_template(
        'stock.html',
        products=products,
        filter_type=filter_type,
        out_of_stock_count=out_of_stock_count,
        low_stock_count=low_stock_count,
        in_stock_count=in_stock_count,
        threshold=Config.LOW_STOCK_THRESHOLD
    )


@stock_bp.route('/adjust', methods=['POST'])
@login_required
@staff_or_admin_required
def adjust():
    """
    Adjust product stock quantity with reason field.
    
    POST Parameters:
    - product_id: ID of product to adjust
    - action: 'increase' or 'decrease'
    - quantity: Amount to add or remove
    - reason: Reason for stock adjustment
    """
    product_id = request.form.get('product_id', type=int)
    action = request.form.get('action', '')
    quantity = request.form.get('quantity', 0, type=int)
    reason = request.form.get('reason', '').strip()
    
    # Validate input
    if not product_id or not action or quantity <= 0:
        flash('Invalid stock adjustment parameters.', 'danger')
        return redirect(url_for('stock.index'))
    
    # Get product
    product = Product.query.get_or_404(product_id)
    
    # Perform stock adjustment
    if action == 'increase':
        product.quantity += quantity
        action_type = 'STOCK_IN'
        flash_message = f'Added {quantity} units to {product.name}.'
    elif action == 'decrease':
        # Check if we have enough stock - prevent negative stock
        if product.quantity < quantity:
            flash(f'Cannot remove {quantity} units. Only {product.quantity} available.', 'danger')
            return redirect(url_for('stock.index'))
        product.quantity -= quantity
        action_type = 'STOCK_OUT'
        flash_message = f'Removed {quantity} units from {product.name}.'
    else:
        flash('Invalid action type.', 'danger')
        return redirect(url_for('stock.index'))
    
    # Update low stock status
    product.update_low_stock_status(Config.LOW_STOCK_THRESHOLD)
    
    # Prepare notes
    notes = f'Reason: {reason}' if reason else f'Stock {action_type.lower().replace("_", " ")}'
    
    # Record transaction
    success = log_stock_transaction(
        product_id=product.id,
        user_id=current_user.id,
        action_type=action_type,
        quantity_changed=quantity if action == 'increase' else -quantity,
        notes=notes
    )
    
    if success:
        logger.info(f"Stock {action_type} for product '{product.name}': {quantity} units by {current_user.username}")
        flash(flash_message, 'success')
    else:
        flash('Error recording stock transaction.', 'danger')
    
    return redirect(url_for('stock.index'))


@stock_bp.route('/api/adjust', methods=['POST'])
@login_required
@staff_or_admin_required
def api_adjust():
    """
    API endpoint to adjust stock via JSON.
    
    Request JSON:
    {
        "product_id": 1,
        "action": "increase" or "decrease",
        "quantity": 10,
        "reason": "Optional reason"
    }
    """
    try:
        data = request.get_json()
        
        product_id = data.get('product_id')
        action = data.get('action', '')
        quantity = data.get('quantity', 0)
        reason = data.get('reason', '')
        
        # Validate input
        if not product_id or not action or quantity <= 0:
            return jsonify({
                'success': False,
                'message': 'Invalid parameters'
            }), 400
        
        # Get product
        product = Product.query.get(product_id)
        if not product or not product.is_active:
            return jsonify({
                'success': False,
                'message': 'Product not found'
            }), 404
        
        # Perform stock adjustment
        if action == 'increase':
            product.quantity += quantity
            action_type = 'STOCK_IN'
        elif action == 'decrease':
            if product.quantity < quantity:
                return jsonify({
                    'success': False,
                    'message': f'Insufficient stock. Available: {product.quantity}'
                }), 400
            product.quantity -= quantity
            action_type = 'STOCK_OUT'
        else:
            return jsonify({
                'success': False,
                'message': 'Invalid action type'
            }), 400
        
        # Update low stock status
        product.update_low_stock_status(Config.LOW_STOCK_THRESHOLD)
        
        # Prepare notes
        notes = f'API: Reason: {reason}' if reason else f'API: Stock {action_type.lower().replace("_", " ")}'
        
        # Record transaction
        log_stock_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type=action_type,
            quantity_changed=quantity if action == 'increase' else -quantity,
            notes=notes
        )
        
        logger.info(f"API: Stock {action_type} for product '{product.name}': {quantity} units by {current_user.username}")
        
        return jsonify({
            'success': True,
            'message': f'Stock {action_type.lower().replace("_", " ")}d successfully',
            'data': {
                'new_quantity': product.quantity,
                'is_low_stock': product.is_low_stock,
                'stock_status': product.get_stock_status()
            }
        })
        
    except Exception as e:
        logger.error(f"Error in API adjust: {e}")
        return jsonify({
            'success': False,
            'message': 'An error occurred'
        }), 500


@stock_bp.route('/history')
@login_required
def history():
    """
    Display stock transaction history with filters.
    """
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    product_id = request.args.get('product_id', type=int)
    action_type = request.args.get('action_type', '')
    date_from = request.args.get('date_from', '')
    date_to = request.args.get('date_to', '')
    
    # Build query
    query = Transaction.query
    
    # Apply filters
    if product_id:
        query = query.filter(Transaction.product_id == product_id)
    
    if action_type:
        query = query.filter(Transaction.action_type == action_type)
    
    if date_from:
        from datetime import datetime
        try:
            date_from_obj = datetime.strptime(date_from, '%Y-%m-%d')
            query = query.filter(Transaction.timestamp >= date_from_obj)
        except ValueError:
            pass
    
    if date_to:
        from datetime import datetime
        try:
            date_to_obj = datetime.strptime(date_to, '%Y-%m-%d')
            date_to_obj = date_to_obj.replace(hour=23, minute=59, second=59)
            query = query.filter(Transaction.timestamp <= date_to_obj)
        except ValueError:
            pass
    
    # Order by date descending
    query = query.order_by(Transaction.timestamp.desc())
    
    # Paginate
    pagination = query.paginate(
        page=page,
        per_page=20,
        error_out=False
    )
    
    # Get all products for filter dropdown
    products = Product.query.filter_by(is_active=True).order_by(Product.name).all()
    
    return render_template(
        'stock/history.html',
        transactions=pagination.items,
        pagination=pagination,
        products=products,
        selected_product=product_id,
        selected_action=action_type,
        date_from=date_from,
        date_to=date_to
    )


@stock_bp.route('/set/<int:product_id>', methods=['POST'])
@login_required
@staff_or_admin_required
def set_quantity(product_id):
    """
    Set absolute stock quantity for a product.
    
    POST Parameters:
    - quantity: New quantity value
    - reason: Reason for setting quantity
    """
    product = Product.query.get_or_404(product_id)
    new_quantity = request.form.get('quantity', 0, type=int)
    reason = request.form.get('reason', '').strip()
    
    if new_quantity < 0:
        flash('Quantity cannot be negative.', 'danger')
        return redirect(url_for('stock.index'))
    
    # Calculate the difference
    difference = new_quantity - product.quantity
    
    # Update quantity
    product.quantity = new_quantity
    
    # Update low stock status
    product.update_low_stock_status(Config.LOW_STOCK_THRESHOLD)
    
    # Record transaction
    if difference != 0:
        action_type = 'STOCK_IN' if difference > 0 else 'STOCK_OUT'
        notes = f'Set quantity: {product.quantity - difference} -> {new_quantity}'
        if reason:
            notes += f'. Reason: {reason}'
        
        log_stock_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type=action_type,
            quantity_changed=difference,
            notes=notes
        )
    
    db.session.commit()
    
    action_word = 'increased to' if difference > 0 else 'decreased to' if difference < 0 else 'set to'
    flash(f'Stock for {product.name} {action_word} {new_quantity}.', 'success')
    return redirect(url_for('stock.index'))


@stock_bp.route('/api/history')
@login_required
def api_history():
    """API endpoint to get transaction history."""
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        
        pagination = Transaction.query.order_by(
            Transaction.timestamp.desc()
        ).paginate(page=page, per_page=per_page, error_out=False)
        
        return jsonify({
            'success': True,
            'data': [t.to_dict() for t in pagination.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages
            }
        })
    except Exception as e:
        logger.error(f"Error in API history: {e}")
        return jsonify({'success': False, 'error': 'Failed to fetch history'}), 500
