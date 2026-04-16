"""
Demo Data Generator
Run this script to populate the database with sample data

Usage: python demo_data.py
"""

from app import app
from models import db, User, Product, Transaction
from datetime import datetime, timedelta
import random


def create_demo_data():
    """Create demo data for the inventory management system."""
    
    with app.app_context():
        # Clear existing data
        Transaction.query.delete()
        Product.query.delete()
        User.query.delete()
        db.session.commit()
        
        print("Creating demo data...")
        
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
        
        print("✓ Created 3 users (1 admin, 2 staff)")
        
        # Create products
        products_data = [
            # Electronics
            {'name': 'Wireless Mouse', 'sku': 'ELEC-001', 'category': 'Electronics', 'price': 29.99, 'quantity': 50, 'supplier': 'TechSupply Co'},
            {'name': 'USB-C Cable', 'sku': 'ELEC-002', 'category': 'Electronics', 'price': 12.99, 'quantity': 100, 'supplier': 'TechSupply Co'},
            {'name': 'Bluetooth Headphones', 'sku': 'ELEC-003', 'category': 'Electronics', 'price': 79.99, 'quantity': 25, 'supplier': 'AudioWorld'},
            {'name': 'Laptop Stand', 'sku': 'ELEC-004', 'category': 'Electronics', 'price': 34.99, 'quantity': 3, 'supplier': 'ErgoTech'},
            {'name': 'Webcam HD', 'sku': 'ELEC-005', 'category': 'Electronics', 'price': 59.99, 'quantity': 0, 'supplier': 'TechSupply Co'},
            
            # Office Supplies
            {'name': 'A4 Paper Ream', 'sku': 'OFFC-001', 'category': 'Office Supplies', 'price': 8.99, 'quantity': 200, 'supplier': 'OfficeDepot'},
            {'name': 'Ballpoint Pens (Box)', 'sku': 'OFFC-002', 'category': 'Office Supplies', 'price': 5.99, 'quantity': 150, 'supplier': 'OfficeDepot'},
            {'name': 'Sticky Notes', 'sku': 'OFFC-003', 'category': 'Office Supplies', 'price': 3.99, 'quantity': 4, 'supplier': 'OfficeDepot'},
            {'name': 'Desk Organizer', 'sku': 'OFFC-004', 'category': 'Office Supplies', 'price': 19.99, 'quantity': 30, 'supplier': 'ErgoTech'},
            {'name': 'Whiteboard Marker Set', 'sku': 'OFFC-005', 'category': 'Office Supplies', 'price': 7.99, 'quantity': 0, 'supplier': 'OfficeDepot'},
            
            # Furniture
            {'name': 'Office Chair', 'sku': 'FURN-001', 'category': 'Furniture', 'price': 199.99, 'quantity': 15, 'supplier': 'FurniturePlus'},
            {'name': 'Standing Desk', 'sku': 'FURN-002', 'category': 'Furniture', 'price': 349.99, 'quantity': 8, 'supplier': 'FurniturePlus'},
            {'name': 'Filing Cabinet', 'sku': 'FURN-003', 'category': 'Furniture', 'price': 89.99, 'quantity': 2, 'supplier': 'FurniturePlus'},
            {'name': 'Bookshelf', 'sku': 'FURN-004', 'category': 'Furniture', 'price': 129.99, 'quantity': 0, 'supplier': 'FurniturePlus'},
            
            # Accessories
            {'name': 'Laptop Bag', 'sku': 'ACCS-001', 'category': 'Accessories', 'price': 39.99, 'quantity': 45, 'supplier': 'BagWorld'},
            {'name': 'Phone Stand', 'sku': 'ACCS-002', 'category': 'Accessories', 'price': 15.99, 'quantity': 60, 'supplier': 'ErgoTech'},
            {'name': 'Cable Organizer', 'sku': 'ACCS-003', 'category': 'Accessories', 'price': 9.99, 'quantity': 75, 'supplier': 'TechSupply Co'},
            
            # Software
            {'name': 'Antivirus License (1 Year)', 'sku': 'SOFT-001', 'category': 'Software', 'price': 49.99, 'quantity': 100, 'supplier': 'SoftwareHub'},
            {'name': 'Office Suite (Annual)', 'sku': 'SOFT-002', 'category': 'Software', 'price': 99.99, 'quantity': 50, 'supplier': 'SoftwareHub'},
        ]
        
        products = []
        for pdata in products_data:
            product = Product(**pdata)
            product.update_low_stock_status(5)
            products.append(product)
        
        db.session.add_all(products)
        db.session.commit()
        
        print(f"✓ Created {len(products)} products")
        
        # Create transactions
        users = [admin, staff1, staff2]
        
        transactions = []
        for product in products:
            # Initial stock transaction
            trans = Transaction(
                product_id=product.id,
                user_id=admin.id,
                quantity_changed=product.quantity,
                action_type='initial'
            )
            transactions.append(trans)
            
            # Random additional transactions
            for _ in range(random.randint(0, 3)):
                action = random.choice(['increase', 'decrease'])
                qty = random.randint(1, 20)
                
                if action == 'decrease' and product.quantity < qty:
                    continue
                
                trans = Transaction(
                    product_id=product.id,
                    user_id=random.choice(users).id,
                    quantity_changed=qty if action == 'increase' else -qty,
                    action_type=action,
                    created_at=datetime.utcnow() - timedelta(days=random.randint(0, 30))
                )
                transactions.append(trans)
        
        db.session.add_all(transactions)
        db.session.commit()
        
        print(f"✓ Created {len(transactions)} transactions")
        
        print("\n" + "="*50)
        print("Demo data created successfully!")
        print("="*50)
        print("\nLogin credentials:")
        print("  Admin:   admin@inventory.com / admin123")
        print("  Staff:   john@inventory.com / staff123")
        print("  Staff:   jane@inventory.com / staff123")
        print("="*50)


if __name__ == '__main__':
    create_demo_data()
