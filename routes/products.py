from flask import Blueprint, render_template, redirect, url_for, flash, request, jsonify, make_response
from flask_login import login_required, current_user
from models import db, Product, Transaction, logger
from routes.auth import admin_required, staff_or_admin_required
from sqlalchemy import or_, func
from config import Config
import uuid

# Create products blueprint
products_bp = Blueprint('products', __name__)


# ========================
# Validation Functions
# ========================

def validate_product_data(data, is_update=False, exclude_id=None):
    """
    Validate product data.
    
    Args:
        data: Dictionary of product data
        is_update: Whether this is an update operation
        exclude_id: Product ID to exclude from duplicate check
    
    Returns:
        tuple: (is_valid, errors)
    """
    errors = []
    
    # Validate name
    name = data.get('name', '').strip()
    if not name:
        errors.append('Product name is required.')
    elif len(name) > 200:
        errors.append('Product name must be less than 200 characters.')
    
    # Validate SKU
    sku = data.get('sku', '').strip()
    if not sku:
        # Auto-generate SKU if not provided
        sku = f"SKU-{uuid.uuid4().hex[:8].upper()}"
    elif len(sku) > 50:
        errors.append('SKU must be less than 50 characters.')
    else:
        # Check for duplicate SKU
        query = Product.query.filter_by(sku=sku)
        if exclude_id:
            query = query.filter(Product.id != exclude_id)
        if query.first():
            errors.append(f'Product with SKU "{sku}" already exists.')
    
    # Validate price
    try:
        price = float(data.get('price', 0))
        if price <= 0:
            errors.append('Price must be greater than 0.')
    except (ValueError, TypeError):
        errors.append('Invalid price value.')
    
    # Validate quantity
    try:
        quantity = int(data.get('quantity', 0))
        if quantity < 0:
            errors.append('Quantity cannot be negative.')
    except (ValueError, TypeError):
        errors.append('Invalid quantity value.')
    
    # Validate category
    category = data.get('category', '').strip()
    if not category:
        category = 'General'
    
    return len(errors) == 0, errors, {'name': name, 'sku': sku, 'price': price, 'quantity': quantity, 'category': category}


def log_transaction(product_id, user_id, action_type, quantity_changed=0, notes=None):
    """
    Log a transaction record.
    
    Args:
        product_id: ID of the product
        user_id: ID of the user
        action_type: Type of action
        quantity_changed: Quantity changed (for stock transactions)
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
    except Exception as e:
        logger.error(f"Error logging transaction: {e}")
        db.session.rollback()


# ========================
# Web Routes
# ========================

@products_bp.route('/')
@login_required
def list():
    """
    Display list of products with search and filter functionality.
    
    Query Parameters:
    - page: Page number for pagination
    - search: Search term for name/SKU
    - category: Filter by category
    - stock_level: Filter by stock level (in_stock, low_stock, out_of_stock)
    - sort: Sort field
    - order: Sort order (asc/desc)
    """
    # Get query parameters
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '').strip()
    category = request.args.get('category', '').strip()
    stock_level = request.args.get('stock_level', '').strip()
    sort = request.args.get('sort', 'created_at')
    order = request.args.get('order', 'desc')
    
    # Build query - only show active products by default
    query = Product.query.filter_by(is_active=True)
    
    # Apply search filter
    if search:
        query = query.filter(
            or_(
                Product.name.ilike(f'%{search}%'),
                Product.sku.ilike(f'%{search}%')
            )
        )
    
    # Apply category filter
    if category:
        query = query.filter(Product.category == category)
    
    # Apply stock level filter
    if stock_level == 'out_of_stock':
        query = query.filter(Product.quantity == 0)
    elif stock_level == 'low_stock':
        query = query.filter(Product.quantity > 0, Product.quantity < 5)
    elif stock_level == 'in_stock':
        query = query.filter(Product.quantity >= 5)
    
    # Apply sorting
    sort_columns = {
        'name': Product.name,
        'sku': Product.sku,
        'category': Product.category,
        'price': Product.price,
        'quantity': Product.quantity,
        'created_at': Product.created_at
    }
    sort_column = sort_columns.get(sort, Product.created_at)
    
    if order == 'desc':
        query = query.order_by(sort_column.desc())
    else:
        query = query.order_by(sort_column.asc())
    
    # Paginate results
    pagination = query.paginate(
        page=page,
        per_page=Config.ITEMS_PER_PAGE,
        error_out=False
    )
    
    # Get all categories for filter dropdown
    categories = db.session.query(Product.category).filter_by(is_active=True).distinct().all()
    categories = [c[0] for c in categories]
    
    return render_template(
        'products/list.html',
        products=pagination.items,
        pagination=pagination,
        search=search,
        selected_category=category,
        selected_stock_level=stock_level,
        categories=categories,
        sort=sort,
        order=order
    )


@products_bp.route('/add', methods=['POST'])
@login_required
@admin_required
def add():
    """
    Add a new product with validation.
    
    POST Parameters:
    - name: Product name (required)
    - sku: Stock Keeping Unit (optional, auto-generated if not provided)
    - category: Product category
    - price: Product price (must be > 0)
    - quantity: Initial quantity (must be >= 0)
    - supplier: Supplier name
    - description: Product description
    """
    try:
        # Get form data
        data = {
            'name': request.form.get('name', ''),
            'sku': request.form.get('sku', ''),
            'category': request.form.get('category', ''),
            'price': request.form.get('price', 0),
            'quantity': request.form.get('quantity', 0),
            'supplier': request.form.get('supplier', ''),
            'description': request.form.get('description', '')
        }
        
        # Validate data
        is_valid, errors, validated_data = validate_product_data(data)
        
        if not is_valid:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('products.list'))
        
        # Create new product
        product = Product(
            name=validated_data['name'],
            sku=validated_data['sku'],
            category=validated_data['category'],
            price=validated_data['price'],
            quantity=validated_data['quantity'],
            supplier=data.get('supplier', '').strip(),
            description=data.get('description', '').strip()
        )
        
        # Set low stock status
        product.update_low_stock_status(Config.LOW_STOCK_THRESHOLD)
        
        # Save to database
        db.session.add(product)
        db.session.commit()
        
        # Log transaction
        log_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type='CREATE',
            quantity_changed=validated_data['quantity'],
            notes=f'Product created with initial quantity: {validated_data["quantity"]}'
        )
        
        logger.info(f"Product '{product.name}' (ID: {product.id}) created by user {current_user.username}")
        flash(f'Product "{product.name}" has been added successfully!', 'success')
        
    except Exception as e:
        logger.error(f"Error creating product: {e}")
        db.session.rollback()
        flash('An error occurred while creating the product. Please try again.', 'danger')
    
    return redirect(url_for('products.list'))


@products_bp.route('/edit/<int:product_id>', methods=['POST'])
@login_required
@admin_required
def edit(product_id):
    """
    Edit an existing product with validation and transaction logging.
    
    POST Parameters:
    - name: Product name
    - sku: Stock Keeping Unit
    - category: Product category
    - price: Product price
    - supplier: Supplier name
    - description: Product description
    """
    try:
        product = Product.query.get_or_404(product_id)
        
        # Get form data
        data = {
            'name': request.form.get('name', ''),
            'sku': request.form.get('sku', ''),
            'category': request.form.get('category', ''),
            'price': request.form.get('price', 0),
            'quantity': request.form.get('quantity', product.quantity),  # Keep existing quantity
            'supplier': request.form.get('supplier', ''),
            'description': request.form.get('description', '')
        }
        
        # Validate data
        is_valid, errors, validated_data = validate_product_data(data, is_update=True, exclude_id=product_id)
        
        if not is_valid:
            for error in errors:
                flash(error, 'danger')
            return redirect(url_for('products.list'))
        
        # Track changes for logging
        changes = []
        if product.name != validated_data['name']:
            changes.append(f'name: "{product.name}" -> "{validated_data["name"]}"')
        if product.sku != validated_data['sku']:
            changes.append(f'SKU: "{product.sku}" -> "{validated_data["sku"]}"')
        if str(product.price) != str(validated_data['price']):
            changes.append(f'price: {product.price} -> {validated_data["price"]}')
        if product.category != validated_data['category']:
            changes.append(f'category: "{product.category}" -> "{validated_data["category"]}"')
        
        # Update product
        product.name = validated_data['name']
        product.sku = validated_data['sku']
        product.category = validated_data['category']
        product.price = validated_data['price']
        product.supplier = data.get('supplier', '').strip()
        product.description = data.get('description', '').strip()
        
        # Update low stock status
        product.update_low_stock_status(Config.LOW_STOCK_THRESHOLD)
        
        # Save to database
        db.session.commit()
        
        # Log transaction
        log_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type='UPDATE',
            notes=f'Updated: {", ".join(changes)}' if changes else 'No changes made'
        )
        
        logger.info(f"Product '{product.name}' (ID: {product.id}) updated by user {current_user.username}")
        flash(f'Product "{product.name}" has been updated successfully!', 'success')
        
    except Exception as e:
        logger.error(f"Error updating product: {e}")
        db.session.rollback()
        flash('An error occurred while updating the product. Please try again.', 'danger')
    
    return redirect(url_for('products.list'))


@products_bp.route('/delete/<int:product_id>', methods=['POST'])
@login_required
@admin_required
def delete(product_id):
    """
    Soft delete a product with confirmation.
    
    POST Parameters:
    - product_id: ID of product to delete
    """
    try:
        product = Product.query.get_or_404(product_id)
        product_name = product.name
        
        # Soft delete - set is_active to False
        product.is_active = False
        db.session.commit()
        
        # Log transaction
        log_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type='DELETE',
            notes=f'Product soft deleted'
        )
        
        logger.info(f"Product '{product_name}' (ID: {product_id}) deleted by user {current_user.username}")
        flash(f'Product "{product_name}" has been deleted successfully!', 'success')
        
    except Exception as e:
        logger.error(f"Error deleting product: {e}")
        db.session.rollback()
        flash('An error occurred while deleting the product. Please try again.', 'danger')
    
    return redirect(url_for('products.list'))


@products_bp.route('/<int:product_id>')
@login_required
def view(product_id):
    """
    View product details.
    """
    product = Product.query.get_or_404(product_id)
    
    # Get product transactions
    transactions = Transaction.query.filter_by(
        product_id=product_id
    ).order_by(Transaction.timestamp.desc()).limit(20).all()
    
    return render_template(
        'products/view.html',
        product=product,
        transactions=transactions
    )


@products_bp.route('/api/categories')
@login_required
def get_categories():
    """API endpoint to get all unique categories."""
    try:
        categories = db.session.query(Product.category).filter_by(is_active=True).distinct().all()
        return jsonify([c[0] for c in categories])
    except Exception as e:
        logger.error(f"Error fetching categories: {e}")
        return jsonify({'error': 'Failed to fetch categories'}), 500


# ========================
# API Routes
# ========================

@products_bp.route('/api/products', methods=['GET'])
@login_required
def api_list():
    """
    API endpoint to get all products.
    
    Query Parameters:
    - page: Page number
    - per_page: Items per page
    - search: Search term
    - category: Filter by category
    """
    try:
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 10, type=int)
        search = request.args.get('search', '').strip()
        category = request.args.get('category', '').strip()
        
        # Build query
        query = Product.query.filter_by(is_active=True)
        
        if search:
            query = query.filter(
                or_(
                    Product.name.ilike(f'%{search}%'),
                    Product.sku.ilike(f'%{search}%')
                )
            )
        
        if category:
            query = query.filter(Product.category == category)
        
        # Paginate
        pagination = query.order_by(Product.name).paginate(
            page=page,
            per_page=per_page,
            error_out=False
        )
        
        return jsonify({
            'success': True,
            'data': [p.to_dict() for p in pagination.items],
            'pagination': {
                'page': page,
                'per_page': per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        })
        
    except Exception as e:
        logger.error(f"Error in API list: {e}")
        return jsonify({'success': False, 'error': 'Failed to fetch products'}), 500


@products_bp.route('/api/products', methods=['POST'])
@login_required
@admin_required
def api_create():
    """API endpoint to create a new product."""
    try:
        data = request.get_json()
        
        # Validate data
        is_valid, errors, validated_data = validate_product_data(data)
        
        if not is_valid:
            return jsonify({'success': False, 'errors': errors}), 400
        
        # Create product
        product = Product(
            name=validated_data['name'],
            sku=validated_data['sku'],
            category=validated_data['category'],
            price=validated_data['price'],
            quantity=validated_data['quantity'],
            supplier=data.get('supplier', ''),
            description=data.get('description', '')
        )
        
        product.update_low_stock_status(Config.LOW_STOCK_THRESHOLD)
        
        db.session.add(product)
        db.session.commit()
        
        # Log transaction
        log_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type='CREATE',
            quantity_changed=validated_data['quantity']
        )
        
        logger.info(f"API: Product '{product.name}' created by {current_user.username}")
        
        return jsonify({
            'success': True,
            'message': 'Product created successfully',
            'data': product.to_dict()
        }), 201
        
    except Exception as e:
        logger.error(f"Error in API create: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Failed to create product'}), 500


@products_bp.route('/api/products/<int:product_id>', methods=['GET'])
@login_required
def api_get(product_id):
    """API endpoint to get a single product."""
    try:
        product = Product.query.get(product_id)
        
        if not product or not product.is_active:
            return jsonify({'success': False, 'error': 'Product not found'}), 404
        
        return jsonify({
            'success': True,
            'data': product.to_dict()
        })
        
    except Exception as e:
        logger.error(f"Error in API get: {e}")
        return jsonify({'success': False, 'error': 'Failed to fetch product'}), 500


@products_bp.route('/api/products/<int:product_id>', methods=['PUT'])
@login_required
@admin_required
def api_update(product_id):
    """API endpoint to update a product."""
    try:
        product = Product.query.get(product_id)
        
        if not product or not product.is_active:
            return jsonify({'success': False, 'error': 'Product not found'}), 404
        
        data = request.get_json()
        
        # Validate data
        is_valid, errors, validated_data = validate_product_data(data, is_update=True, exclude_id=product_id)
        
        if not is_valid:
            return jsonify({'success': False, 'errors': errors}), 400
        
        # Update product
        product.name = validated_data['name']
        product.sku = validated_data['sku']
        product.category = validated_data['category']
        product.price = validated_data['price']
        product.supplier = data.get('supplier', product.supplier)
        product.description = data.get('description', product.description)
        
        product.update_low_stock_status(Config.LOW_STOCK_THRESHOLD)
        
        db.session.commit()
        
        # Log transaction
        log_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type='UPDATE',
            notes='Product updated via API'
        )
        
        logger.info(f"API: Product '{product.name}' updated by {current_user.username}")
        
        return jsonify({
            'success': True,
            'message': 'Product updated successfully',
            'data': product.to_dict()
        })
        
    except Exception as e:
        logger.error(f"Error in API update: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Failed to update product'}), 500


@products_bp.route('/api/products/<int:product_id>', methods=['DELETE'])
@login_required
@admin_required
def api_delete(product_id):
    """API endpoint to delete a product (soft delete)."""
    try:
        product = Product.query.get(product_id)
        
        if not product or not product.is_active:
            return jsonify({'success': False, 'error': 'Product not found'}), 404
        
        # Soft delete
        product.is_active = False
        db.session.commit()
        
        # Log transaction
        log_transaction(
            product_id=product.id,
            user_id=current_user.id,
            action_type='DELETE',
            notes='Product deleted via API'
        )
        
        logger.info(f"API: Product '{product.name}' deleted by {current_user.username}")
        
        return jsonify({
            'success': True,
            'message': 'Product deleted successfully'
        })
        
    except Exception as e:
        logger.error(f"Error in API delete: {e}")
        db.session.rollback()
        return jsonify({'success': False, 'error': 'Failed to delete product'}), 500
