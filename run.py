#!/usr/bin/env python3
"""
Application entry point for the Inventory Management System.

Run this file to start the Flask development server.
"""
import os
from app import app, db
from models import User, Product, Transaction
from datetime import datetime, timedelta
import random


def init_database():
    """Initialize database with sample data."""
    with app.app_context():
        # Create all tables
        db.create_all()
        
        # Check if data already exists
        if User.query.first():
            print("Database already contains data. Skipping initialization.")
            return
        
        print("Creating sample data...")
        
        # Create users
        admin = User(
            username='admin',
            email='admin@inventory.com',
            role='admin'
        )
        admin.set_password('admin123')
        
        staff1 = User(
            username='john_doe',
            email='john@inventory.com',
            role='staff'
        )
        staff1.set_password('staff123')
        
        staff2 = User(
            username='jane_smith',
            email='jane@inventory.com',
            role='staff'
        )
        staff2.set_password('staff123')
        
        db.session.add_all([admin, staff1, staff2])
        db.session.commit()
        
        # Create products
        products_data = [
            # Electronics
            {'name': 'Wireless Mouse', 'sku': 'ELEC-001', 'category': 'Electronics', 'price': 29.99, 'quantity': 50, 'supplier': 'TechSupply Co'},
            {'name': 'USB-C Cable', 'sku': 'ELEC-002', 'category': 'Electronics', 'price': 12.99, 'quantity': 100, 'supplier': 'TechSupply Co'},
            {'name': 'Bluetooth Speaker', 'sku': 'ELEC-003', 'category': 'Electronics', 'price': 79.99, 'quantity': 25, 'supplier': 'AudioWorld'},
            {'name': 'Laptop Stand', 'sku': 'ELEC-004', 'category': 'Electronics', 'price': 45.00, 'quantity': 3, 'supplier': 'ErgoTech'},
            {'name': 'Webcam HD', 'sku': 'ELEC-005', 'category': 'Electronics', 'price': 89.99, 'quantity': 0, 'supplier': 'TechSupply Co'},
            
            # Office Supplies
            {'name': 'A4 Paper (500 sheets)', 'sku': 'OFFC-001', 'category': 'Office Supplies', 'price': 8.99, 'quantity': 200, 'supplier': 'PaperPlus'},
            {'name': 'Ballpoint Pens (12 pack)', 'sku': 'OFFC-002', 'category': 'Office Supplies', 'price': 5.99, 'quantity': 150, 'supplier': 'Office Depot'},
            {'name': 'Sticky Notes', 'sku': 'OFFC-003', 'category': 'Office Supplies', 'price': 3.49, 'quantity': 4, 'supplier': 'Office Depot'},
            {'name': 'Stapler', 'sku': 'OFFC-004', 'category': 'Office Supplies', 'price': 12.99, 'quantity': 30, 'supplier': 'Office Depot'},
            {'name': 'File Folders', 'sku': 'OFFC-005', 'category': 'Office Supplies', 'price': 7.99, 'quantity': 0, 'supplier': 'PaperPlus'},
            
            # Furniture
            {'name': 'Office Chair', 'sku': 'FURN-001', 'category': 'Furniture', 'price': 199.99, 'quantity': 15, 'supplier': 'ComfortSeating'},
            {'name': 'Standing Desk', 'sku': 'FURN-002', 'category': 'Furniture', 'price': 449.99, 'quantity': 8, 'supplier': 'ComfortSeating'},
            {'name': 'Bookshelf', 'sku': 'FURN-003', 'category': 'Furniture', 'price': 89.99, 'quantity': 2, 'supplier': 'HomeOffice'},
            {'name': 'Monitor Arm', 'sku': 'FURN-004', 'category': 'Furniture', 'price': 59.99, 'quantity': 20, 'supplier': 'ErgoTech'},
            
            # Accessories
            {'name': 'Laptop Bag', 'sku': 'ACC-001', 'category': 'Accessories', 'price': 34.99, 'quantity': 45, 'supplier': 'BagWorld'},
            {'name': 'Phone Holder', 'sku': 'ACC-002', 'category': 'Accessories', 'price': 15.99, 'quantity': 60, 'supplier': 'GadgetPro'},
            {'name': 'Cable Organizer', 'sku': 'ACC-003', 'category': 'Accessories', 'price': 9.99, 'quantity': 0, 'supplier': 'OrganizeIt'},
            {'name': 'Screen Cleaner', 'sku': 'ACC-004', 'category': 'Accessories', 'price': 7.99, 'quantity': 80, 'supplier': 'CleanCo'},
            
            # Software
            {'name': 'Antivirus License (1 Year)', 'sku': 'SOFT-001', 'category': 'Software', 'price': 49.99, 'quantity': 100, 'supplier': 'SecureSoft'},
            {'name': 'Office Suite License', 'sku': 'SOFT-002', 'category': 'Software', 'price': 129.99, 'quantity': 25, 'supplier': 'ProductivityInc'},
            {'name': 'Cloud Storage (100GB)', 'sku': 'SOFT-003', 'category': 'Software', 'price': 19.99, 'quantity': 50, 'supplier': 'CloudServices'},
        ]
        
        products = []
        for data in products_data:
            product = Product(**data)
            product.update_low_stock_status(5)
            products.append(product)
        
        db.session.add_all(products)
        db.session.commit()
        
        # Create sample transactions
        transaction_types = ['initial', 'increase', 'decrease']
        
        for product in products:
            # Initial stock transaction
            trans = Transaction(
                product_id=product.id,
                user_id=admin.id,
                quantity_changed=product.quantity,
                action_type='initial'
            )
            db.session.add(trans)
            
            # Add some random transactions
            if product.quantity > 10:
                # Random increase
                increase = Transaction(
                    product_id=product.id,
                    user_id=random.choice([admin.id, staff1.id]),
                    quantity_changed=random.randint(5, 20),
                    action_type='increase'
                )
                increase.created_at = datetime.utcnow() - timedelta(days=random.randint(1, 30))
                db.session.add(increase)
                
                # Random decrease (simulating sales)
                if product.quantity > 5:
                    decrease = Transaction(
                        product_id=product.id,
                        user_id=random.choice([staff1.id, staff2.id]),
                        quantity_changed=-random.randint(1, 5),
                        action_type='decrease'
                    )
                    decrease.created_at = datetime.utcnow() - timedelta(days=random.randint(1, 15))
                    db.session.add(decrease)
        
        db.session.commit()
        
        print("Sample data created successfully!")
        print("\n" + "="*60)
        print("DEFAULT USER ACCOUNTS:")
        print("="*60)
        print("Admin User:")
        print("  Email: admin@inventory.com")
        print("  Password: admin123")
        print("\nStaff User:")
        print("  Email: john@inventory.com")
        print("  Password: staff123")
        print("="*60)


if __name__ == '__main__':
    # Initialize database with sample data
    init_database()
    
    # Run the application
    print("\nStarting Inventory Management System...")
    print("Access the application at: http://localhost:5000")
    print("Press CTRL+C to stop the server\n")
    
    app.run(debug=True, host='0.0.0.0', port=5000)
