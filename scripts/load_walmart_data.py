"""
Data Processing Script: Load Walmart Dataset into Inventory Finance Optimizer
This script transforms Walmart retail data into our inventory system format.
"""

import pandas as pd
import asyncio
import asyncpg
import os
from datetime import datetime, timedelta
import random

# Database configuration
DATABASE_CONFIG = {
    "host": "localhost",
    "port": 5432,
    "user": "postgres",
    "password": "postgres",
    "database": "inventory_db"
}

# Department name mapping (Walmart departments to readable names)
DEPT_NAMES = {
    1: "Grocery - Dairy",
    2: "Grocery - Bakery", 
    3: "Grocery - Frozen Foods",
    4: "Grocery - Deli",
    5: "Grocery - Meat",
    7: "Grocery - Produce",
    9: "Grocery - Beverages",
    16: "Electronics - TV & Video",
    17: "Electronics - Audio",
    19: "Electronics - Cameras",
    23: "Home - Furniture",
    26: "Home - Bedding",
    27: "Home - Bath",
    28: "Home - Kitchen",
    29: "Home - Decor",
    34: "Apparel - Men",
    38: "Apparel - Women",
    45: "Apparel - Kids",
    52: "Health & Beauty",
    55: "Pharmacy",
    56: "Baby Products",
    58: "Pet Supplies",
    74: "Toys & Games",
    79: "Sports & Outdoors",
    80: "Garden & Patio",
    83: "Auto & Hardware",
    87: "Office Supplies",
    93: "Seasonal Items",
    95: "School Supplies"
}

# Category mapping for departments
DEPT_CATEGORIES = {
    1: "Grocery", 2: "Grocery", 3: "Grocery", 4: "Grocery", 5: "Grocery",
    7: "Grocery", 9: "Grocery",
    16: "Electronics", 17: "Electronics", 19: "Electronics",
    23: "Home", 26: "Home", 27: "Home", 28: "Home", 29: "Home",
    34: "Apparel", 38: "Apparel", 45: "Apparel",
    52: "Health", 55: "Health", 56: "Baby",
    58: "Pet", 74: "Toys", 79: "Sports", 80: "Garden",
    83: "Hardware", 87: "Office", 93: "Seasonal", 95: "Office"
}

# Shelf life in days by category (for expiry risk)
SHELF_LIFE = {
    "Grocery": 30,
    "Electronics": 365,
    "Home": 365,
    "Apparel": 365,
    "Health": 180,
    "Baby": 180,
    "Pet": 90,
    "Toys": 365,
    "Sports": 365,
    "Garden": 180,
    "Hardware": 365,
    "Office": 365,
    "Seasonal": 90
}


async def clear_existing_data(conn):
    """Clear existing data from tables"""
    print("🗑️  Clearing existing data...")
    await conn.execute("DELETE FROM results_summary")
    await conn.execute("DELETE FROM inventory_status")
    await conn.execute("DELETE FROM sales_transactions")
    await conn.execute("DELETE FROM inventory")
    print("✅ Existing data cleared")


async def load_walmart_data():
    """Main function to load Walmart data"""
    
    # Path to Walmart data
    walmart_path = r"C:\Users\nimsa\Desktop\DATASET\Master Data\train.csv"
    stores_path = r"C:\Users\nimsa\Desktop\DATASET\Master Data\stores.csv"
    
    print("📂 Loading Walmart dataset...")
    
    # Load the data
    train_df = pd.read_csv(walmart_path)
    stores_df = pd.read_csv(stores_path)
    
    print(f"   Loaded {len(train_df):,} sales records")
    print(f"   Loaded {len(stores_df)} stores")
    
    # Filter to Store 1 for manageable data size (can expand later)
    # Using multiple stores would create too much data
    selected_stores = [1, 2, 4]  # Select 3 stores
    train_df = train_df[train_df['Store'].isin(selected_stores)]
    
    print(f"   Filtered to stores {selected_stores}: {len(train_df):,} records")
    
    # Get unique store-department combinations
    unique_items = train_df[['Store', 'Dept']].drop_duplicates()
    print(f"   Found {len(unique_items)} unique store-department combinations")
    
    # Connect to database
    print("\n🔗 Connecting to database...")
    conn = await asyncpg.connect(**DATABASE_CONFIG)
    
    try:
        await clear_existing_data(conn)
        
        # 1. Create inventory items from departments
        print("\n📦 Creating inventory items...")
        inventory_items = []
        
        for _, row in unique_items.iterrows():
            store_id = int(row['Store'])
            dept_id = int(row['Dept'])
            
            # Create SKU
            sku = f"S{store_id:02d}-D{dept_id:02d}"
            
            # Get department name
            dept_name = DEPT_NAMES.get(dept_id, f"Department {dept_id}")
            name = f"{dept_name} (Store {store_id})"
            
            # Get category
            category = DEPT_CATEGORIES.get(dept_id, "General")
            
            # Calculate average weekly sales for this item
            item_sales = train_df[(train_df['Store'] == store_id) & (train_df['Dept'] == dept_id)]
            avg_weekly_sales = item_sales['Weekly_Sales'].mean()
            
            # Set unit price based on category (simulated)
            base_prices = {
                "Grocery": 5.99, "Electronics": 199.99, "Home": 49.99,
                "Apparel": 29.99, "Health": 12.99, "Baby": 19.99,
                "Pet": 24.99, "Toys": 34.99, "Sports": 59.99,
                "Garden": 39.99, "Hardware": 29.99, "Office": 14.99,
                "Seasonal": 24.99, "General": 19.99
            }
            unit_price = base_prices.get(category, 19.99) * (1 + random.uniform(-0.3, 0.3))
            
            # Calculate quantity based on avg sales (stock = ~2 weeks of sales in units)
            # Assume avg transaction is $50 worth of items
            estimated_units_per_week = avg_weekly_sales / unit_price
            quantity = int(estimated_units_per_week * 2)  # 2 weeks stock
            quantity = max(10, min(quantity, 500))  # Clamp between 10-500
            
            # Reorder level = 1 week of stock
            reorder_level = max(5, int(quantity / 2))
            
            inventory_items.append({
                'sku': sku,
                'name': name,
                'category': category,
                'quantity': quantity,
                'unit_price': round(unit_price, 2),
                'reorder_level': reorder_level,
                'supplier': f"{category} Supplier Co.",
                'dept_id': dept_id,
                'store_id': store_id
            })
        
        # Insert inventory items
        for item in inventory_items:
            await conn.execute("""
                INSERT INTO inventory (name, sku, category, quantity, unit_price, reorder_level, supplier)
                VALUES ($1, $2, $3, $4, $5, $6, $7)
            """, item['name'], item['sku'], item['category'], item['quantity'],
                item['unit_price'], item['reorder_level'], item['supplier'])
        
        print(f"✅ Created {len(inventory_items)} inventory items")
        
        # 2. Create inventory_status with expiry dates
        print("\n📅 Creating inventory status with expiry dates...")
        
        today = datetime.now().date()
        for item in inventory_items:
            category = item['category']
            shelf_life = SHELF_LIFE.get(category, 180)
            
            # Random expiry between 20% and 100% of shelf life remaining
            days_until_expiry = int(shelf_life * random.uniform(0.2, 1.0))
            expiry_date = today + timedelta(days=days_until_expiry)
            
            # Lead time varies by category
            lead_times = {
                "Grocery": 3, "Electronics": 14, "Home": 10,
                "Apparel": 7, "Health": 5, "Baby": 5,
                "Pet": 5, "Toys": 10, "Sports": 10,
                "Garden": 7, "Hardware": 7, "Office": 5,
                "Seasonal": 14, "General": 7
            }
            lead_time = lead_times.get(category, 7)
            
            await conn.execute("""
                INSERT INTO inventory_status (sku, current_stock, expiry_date, lead_time, last_updated)
                VALUES ($1, $2, $3, $4, $5)
            """, item['sku'], item['quantity'], expiry_date, lead_time, datetime.now())
        
        print(f"✅ Created inventory status for {len(inventory_items)} items")
        
        # 3. Convert sales data to transactions
        print("\n💰 Processing sales transactions...")
        
        # Group by date and create transactions
        # We'll sample to keep it manageable (last 6 months of data)
        train_df['Date'] = pd.to_datetime(train_df['Date'])
        
        # Get last 6 months of data
        max_date = train_df['Date'].max()
        min_date = max_date - timedelta(days=180)
        recent_sales = train_df[train_df['Date'] >= min_date]
        
        print(f"   Processing {len(recent_sales):,} recent sales records...")
        
        # Create transaction records
        transaction_count = 0
        batch_size = 1000
        values_batch = []
        
        for _, row in recent_sales.iterrows():
            store_id = int(row['Store'])
            dept_id = int(row['Dept'])
            sku = f"S{store_id:02d}-D{dept_id:02d}"
            
            # Find the item to get unit price
            item = next((i for i in inventory_items if i['sku'] == sku), None)
            if not item:
                continue
                
            # Convert weekly sales to quantity
            weekly_sales = row['Weekly_Sales']
            quantity = max(1, int(weekly_sales / item['unit_price']))
            
            # Generate transaction ID
            txn_id = f"TXN-{row['Date'].strftime('%Y%m%d')}-{store_id:02d}-{dept_id:02d}"
            
            values_batch.append((
                txn_id,
                row['Date'].date(),
                sku,
                quantity,
                item['unit_price']
            ))
            
            transaction_count += 1
            
            # Insert in batches
            if len(values_batch) >= batch_size:
                await conn.executemany("""
                    INSERT INTO sales_transactions (transaction_id, date, sku, quantity, price)
                    VALUES ($1, $2, $3, $4, $5)
                """, values_batch)
                values_batch = []
                print(f"   Inserted {transaction_count:,} transactions...")
        
        # Insert remaining
        if values_batch:
            await conn.executemany("""
                INSERT INTO sales_transactions (transaction_id, date, sku, quantity, price)
                VALUES ($1, $2, $3, $4, $5)
            """, values_batch)
        
        print(f"✅ Created {transaction_count:,} sales transactions")
        
        # 4. Summary
        print("\n" + "="*60)
        print("📊 DATA LOADING COMPLETE!")
        print("="*60)
        
        # Get counts
        inv_count = await conn.fetchval("SELECT COUNT(*) FROM inventory")
        sales_count = await conn.fetchval("SELECT COUNT(*) FROM sales_transactions")
        status_count = await conn.fetchval("SELECT COUNT(*) FROM inventory_status")
        
        print(f"""
✅ Inventory Items:     {inv_count}
✅ Sales Transactions:  {sales_count:,}
✅ Inventory Status:    {status_count}

📈 Data is ready for:
   • Demand Forecasting (Prophet) - {sales_count:,} historical sales
   • Cross-Sell Analysis (Apriori) - Transaction baskets available
   • Expiry Risk Detection - {status_count} items with expiry dates
   • Reorder Point Calculation - Lead times configured

🚀 Run analysis at: http://127.0.0.1:8000/api/run-analysis-sync
        """)
        
    finally:
        await conn.close()


if __name__ == "__main__":
    asyncio.run(load_walmart_data())
