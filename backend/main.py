from fastapi import FastAPI, HTTPException, Depends, UploadFile, File, BackgroundTasks
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, EmailStr
from typing import List, Optional, Dict
from datetime import datetime, timedelta, date
import asyncpg
import pandas as pd
import os
import io
from contextlib import asynccontextmanager
from dotenv import load_dotenv
import asyncio
from concurrent.futures import ThreadPoolExecutor
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Load environment variables from .env file
load_dotenv(os.path.join(os.path.dirname(__file__), '.env'))

# Import service functions
from backend.services.forecast_service import forecast_demand, get_forecast_summary
from backend.services.cross_sell_service import analyze_cross_sell_opportunities
from backend.services.inventory_optimization import (
    calculate_reorder_point,
    calculate_expiry_risk_score,
    calculate_economic_order_quantity,
    batch_expiry_risk_analysis
)
from backend.services.email_service import (
    send_inventory_alerts_email,
    get_email_preview_html,
    runtime_email_settings,
    EmailConfig
)

# Database connection pool
db_pool = None

# In-memory cache for analysis results
analysis_cache = {
    'data': None,
    'timestamp': None,
    'ttl': 60  # Cache for 1 minute
}

# Comprehensive response caching system
response_cache = {}
CACHE_TTL = {
    'alerts': 30,  # 30 seconds
    'inventory': 60,  # 60 seconds
    'suggestions': 45,  # 45 seconds
    'forecast': 120,  # 120 seconds
    'analysis': 60  # 60 seconds
}

def get_cached_response(cache_key: str) -> Optional[Dict]:
    """Get cached response if still valid"""
    if cache_key in response_cache:
        data, timestamp = response_cache[cache_key]
        age = (datetime.now() - timestamp).total_seconds()
        ttl = CACHE_TTL.get(cache_key.split(':')[0], 60)
        if age < ttl:
            logger.info(f"✅ Cache hit: {cache_key}")
            return data
        else:
            # Expired, remove from cache
            del response_cache[cache_key]
    return None

def set_cached_response(cache_key: str, data: Dict):
    """Store response in cache"""
    response_cache[cache_key] = (data, datetime.now())
    logger.info(f"⚡ Cache stored: {cache_key}")

def invalidate_cache_by_prefix(prefix: str):
    """Invalidate all cache entries with a specific prefix"""
    keys_to_delete = [k for k in response_cache.keys() if k.startswith(prefix)]
    for key in keys_to_delete:
        del response_cache[key]
    if keys_to_delete:
        logger.info(f"🔄 Invalidated {len(keys_to_delete)} cache entries with prefix: {prefix}")

def get_cached_analysis():
    """Get cached analysis if still valid"""
    if analysis_cache['data'] and analysis_cache['timestamp']:
        age = (datetime.now() - analysis_cache['timestamp']).total_seconds()
        if age < analysis_cache['ttl']:
            return analysis_cache['data']
    return None

def set_cached_analysis(data):
    """Store analysis in cache"""
    analysis_cache['data'] = data
    analysis_cache['timestamp'] = datetime.now()

def invalidate_analysis_cache():
    """Invalidate analysis cache when source data changes"""
    analysis_cache['data'] = None
    analysis_cache['timestamp'] = None
    invalidate_cache_by_prefix('alerts')
    invalidate_cache_by_prefix('suggestions')

# Database configuration
DATABASE_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", "5432")),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", "postgres"),
    "database": os.getenv("DB_NAME", "inventory_db")
}

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Manage database connection pool lifecycle"""
    global db_pool
    # Startup: Create connection pool
    try:
        db_pool = await asyncpg.create_pool(**DATABASE_CONFIG)
        print("✅ Database connection pool created")
    except Exception as e:
        print(f"❌ Failed to connect to database: {e}")
    
    yield
    
    # Shutdown: Close connection pool
    if db_pool:
        await db_pool.close()
        print("✅ Database connection pool closed")

app = FastAPI(
    title="Retail Inventory System API",
    description="A local retail inventory management system with financial optimization",
    version="1.0.0",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Pydantic Models
class InventoryItem(BaseModel):
    id: Optional[int] = None
    name: str
    sku: str
    category: str
    quantity: int
    unit_price: float
    reorder_level: int
    supplier: Optional[str] = None
    created_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

class HealthCheck(BaseModel):
    status: str
    database: str
    timestamp: datetime

class Alert(BaseModel):
    alert_type: str
    severity: str
    sku: str
    item_name: str
    message: str
    current_quantity: int
    recommended_action: str

class ForecastResponse(BaseModel):
    sku: str
    item_name: str
    forecast_data: List[Dict]
    summary: Dict

class PurchaseOrderSuggestion(BaseModel):
    sku: str
    item_name: str
    current_quantity: int
    reorder_point: float
    suggested_order_quantity: float
    estimated_cost: float
    urgency: str
    reason: str
    unit_price: Optional[float] = None
    supplier: Optional[str] = None

class ComprehensiveAnalysisResponse(BaseModel):
    timestamp: datetime
    inventory_summary: Dict
    demand_forecasts: List[Dict]
    cross_sell_recommendations: Dict
    expiry_risks: List[Dict]
    reorder_suggestions: List[Dict]
    alerts_summary: Dict

class UploadResponse(BaseModel):
    message: str
    rows_processed: int
    validation_errors: Optional[List[str]] = None

class AnalysisStatusResponse(BaseModel):
    message: str
    status: str

# Email-related models
class EmailSettingsRequest(BaseModel):
    smtp_host: Optional[str] = None
    smtp_port: Optional[int] = None
    smtp_username: Optional[str] = None
    smtp_password: Optional[str] = None
    from_email: Optional[str] = None
    from_name: Optional[str] = None
    enabled: Optional[bool] = None

class EmailSettingsResponse(BaseModel):
    smtp_host: str
    smtp_port: int
    from_email: str
    from_name: str
    enabled: bool
    is_configured: bool

class SendEmailRequest(BaseModel):
    recipient_email: str
    alert_types: Optional[List[str]] = None  # Filter: ['expiry_risk', 'low_stock', 'out_of_stock']
    severity_filter: Optional[List[str]] = None  # Filter: ['critical', 'high', 'medium', 'low']

class SendEmailResponse(BaseModel):
    success: bool
    message: str
    alerts_sent: Optional[int] = None

class TestEmailRequest(BaseModel):
    recipient_email: str

# Dependency to get database connection
async def get_db():
    """Get database connection from pool"""
    if not db_pool:
        raise HTTPException(status_code=503, detail="Database connection not available")
    async with db_pool.acquire() as connection:
        yield connection

# Endpoints
@app.get("/")
async def root():
    """Root endpoint"""
    return {
        "message": "Retail Inventory System API",
        "version": "1.0.0",
        "docs": "/docs"
    }

@app.get("/health", response_model=HealthCheck)
async def health_check():
    """Health check endpoint to verify API and database status"""
    db_status = "disconnected"
    
    if db_pool:
        try:
            async with db_pool.acquire() as conn:
                await conn.fetchval("SELECT 1")
                db_status = "connected"
        except Exception as e:
            db_status = f"error: {str(e)}"
    
    return HealthCheck(
        status="healthy" if db_status == "connected" else "degraded",
        database=db_status,
        timestamp=datetime.now()
    )

@app.post("/api/upload-sales", response_model=UploadResponse)
async def upload_sales_csv(file: UploadFile = File(...), db=Depends(get_db)):
    """
    Upload sales transactions from CSV file.
    Required columns: date, sku, quantity
    Optional columns: transaction_id, price
    """
    try:
        # Read CSV file
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        
        # Validate required columns (minimal set)
        required_columns = ['date', 'sku', 'quantity']
        missing_columns = [col for col in required_columns if col not in df.columns]
        if missing_columns:
            raise HTTPException(
                status_code=400,
                detail=f"Missing required columns: {', '.join(missing_columns)}"
            )
        
        # Add optional columns with defaults if missing
        if 'transaction_id' not in df.columns:
            df['transaction_id'] = [f"TXN-AUTO-{i}" for i in range(len(df))]
        if 'price' not in df.columns:
            df['price'] = 0.0  # Default price, can be updated later
        
        # Validate data
        validation_errors = []
        
        # Convert date column to datetime
        try:
            df['date'] = pd.to_datetime(df['date'])
        except Exception as e:
            validation_errors.append(f"Invalid date format: {str(e)}")
        
        # Check for future dates
        if not validation_errors:
            future_dates = df[df['date'] > pd.Timestamp.now()]
            if not future_dates.empty:
                validation_errors.append(
                    f"Found {len(future_dates)} transactions with future dates"
                )
        
        # Check for negative quantities
        negative_qty = df[df['quantity'] < 0]
        if not negative_qty.empty:
            validation_errors.append(
                f"Found {len(negative_qty)} transactions with negative quantities"
            )
        
        if validation_errors:
            return UploadResponse(
                message="Validation failed",
                rows_processed=0,
                validation_errors=validation_errors
            )
        
        # Filter out future dates and invalid data
        df = df[
            (df['date'] <= pd.Timestamp.now()) &
            (df['quantity'] >= 0)
        ]
        
        # Bulk insert using executemany (much faster than row-by-row)
        rows_inserted = 0
        if len(df) > 0:
            # Prepare data as list of tuples
            data_tuples = [
                (str(row['transaction_id']), row['date'].date(), str(row['sku']), int(row['quantity']), float(row['price']))
                for _, row in df.iterrows()
            ]
            
            async with db.transaction():
                query = """
                    INSERT INTO sales_transactions (transaction_id, date, sku, quantity, price)
                    VALUES ($1, $2, $3, $4, $5)
                """
                await db.executemany(query, data_tuples)
                rows_inserted = len(data_tuples)
        
        if rows_inserted > 0:
            invalidate_analysis_cache()

        return UploadResponse(
            message="Sales data uploaded successfully",
            rows_processed=rows_inserted,
            validation_errors=None
        )
        
        
    except pd.errors.EmptyDataError:
        raise HTTPException(status_code=400, detail="CSV file is empty")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing CSV: {str(e)}")

@app.post("/api/upload-inventory", response_model=UploadResponse)
async def upload_inventory_csv(file: UploadFile = File(...), db=Depends(get_db)):
    """
    Upload inventory status from CSV file.
    Required columns: sku, stock (or current_stock)
    Optional columns: product_name, expiry_date, lead_time
    """
    try:
        # Read CSV file
        contents = await file.read()
        df = pd.read_csv(io.BytesIO(contents))
        
        # Normalize column names (accept different formats)
        if 'stock' in df.columns and 'current_stock' not in df.columns:
            df['current_stock'] = df['stock']
        
        # Validate required columns (minimal set)
        required_columns = ['sku']
        if 'current_stock' not in df.columns and 'stock' not in df.columns:
            required_columns.append('current_stock or stock')
        
        missing_columns = [col for col in required_columns if col not in df.columns]
        if 'current_stock' not in df.columns and 'stock' not in df.columns:
            raise HTTPException(
                status_code=400,
                detail="Missing required column: 'stock' or 'current_stock'"
            )
        
        # Add optional columns with defaults if missing
        if 'lead_time' not in df.columns:
            df['lead_time'] = 7  # Default 7 days lead time
        if 'expiry_date' not in df.columns:
            df['expiry_date'] = None
        
        # Validate data
        validation_errors = []
        
        # Convert expiry_date to datetime if present
        if df['expiry_date'].notna().any():
            try:
                df['expiry_date'] = pd.to_datetime(df['expiry_date'], errors='coerce')
            except Exception as e:
                validation_errors.append(f"Invalid expiry_date format: {str(e)}")
        
        # Check for negative stock
        negative_stock = df[df['current_stock'] < 0]
        if not negative_stock.empty:
            validation_errors.append(
                f"Found {len(negative_stock)} items with negative stock"
            )
        
        if validation_errors:
            return UploadResponse(
                message="Validation failed",
                rows_processed=0,
                validation_errors=validation_errors
            )
        
        # Filter valid data
        df = df[df['current_stock'] >= 0]
        
        # Batch upsert into database (much faster than row-by-row)
        rows_processed = 0
        if len(df) > 0:
            async with db.transaction():
                # Prepare inventory_status data
                inventory_status_data = [
                    (str(row['sku']), int(row['current_stock']), 
                     row['expiry_date'].date() if pd.notna(row['expiry_date']) else None, 
                     int(row['lead_time']))
                    for _, row in df.iterrows()
                ]
                
                inventory_status_query = """
                    INSERT INTO inventory_status (sku, current_stock, expiry_date, lead_time)
                    VALUES ($1, $2, $3, $4)
                    ON CONFLICT (sku)
                    DO UPDATE SET
                        current_stock = EXCLUDED.current_stock,
                        expiry_date = EXCLUDED.expiry_date,
                        lead_time = EXCLUDED.lead_time,
                        last_updated = CURRENT_TIMESTAMP
                """
                await db.executemany(inventory_status_query, inventory_status_data)
                rows_processed = len(inventory_status_data)
                
                # Also update main inventory table in batch
                inventory_update_data = [
                    (int(row['current_stock']), str(row['sku']))
                    for _, row in df.iterrows()
                ]
                
                inventory_update_query = """
                    UPDATE inventory
                    SET quantity = $1, updated_at = CURRENT_TIMESTAMP
                    WHERE sku = $2
                """
                # Use executemany for batch updates
                await db.executemany(inventory_update_query, inventory_update_data)
        
        if rows_processed > 0:
            invalidate_analysis_cache()

        return UploadResponse(
            message="Inventory status updated successfully",
            rows_processed=rows_processed,
            validation_errors=None
        )
        
    except pd.errors.EmptyDataError:
        raise HTTPException(status_code=400, detail="CSV file is empty")
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error processing CSV: {str(e)}")

@app.get("/api/inventory", response_model=List[InventoryItem])
async def get_inventory(db=Depends(get_db)):
    """Get all inventory items - with caching"""
    cache_key = "inventory:all"
    
    # Check cache first
    cached = get_cached_response(cache_key)
    if cached:
        return cached
    
    query = """
        SELECT id, name, sku, category, quantity, unit_price, 
               reorder_level, supplier, created_at, updated_at
        FROM inventory
        ORDER BY created_at DESC
    """
    try:
        rows = await db.fetch(query)
        result = [dict(row) for row in rows]
        
        # Cache the result
        set_cached_response(cache_key, result)
        
        return result
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.post("/api/inventory", response_model=InventoryItem)
async def create_inventory_item(item: InventoryItem, db=Depends(get_db)):
    """Create a new inventory item"""
    query = """
        INSERT INTO inventory (name, sku, category, quantity, unit_price, reorder_level, supplier)
        VALUES ($1, $2, $3, $4, $5, $6, $7)
        RETURNING id, name, sku, category, quantity, unit_price, reorder_level, supplier, created_at, updated_at
    """
    try:
        row = await db.fetchrow(
            query, item.name, item.sku, item.category, item.quantity, 
            item.unit_price, item.reorder_level, item.supplier
        )
        invalidate_analysis_cache()
        return dict(row)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/api/inventory/{item_id}", response_model=InventoryItem)
async def get_inventory_item(item_id: int, db=Depends(get_db)):
    """Get a specific inventory item"""
    query = """
        SELECT id, name, sku, category, quantity, unit_price, 
               reorder_level, supplier, created_at, updated_at
        FROM inventory
        WHERE id = $1
    """
    try:
        row = await db.fetchrow(query, item_id)
        if not row:
            raise HTTPException(status_code=404, detail="Item not found")
        return dict(row)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.put("/api/inventory/{item_id}", response_model=InventoryItem)
async def update_inventory_item(item_id: int, item: InventoryItem, db=Depends(get_db)):
    """Update an inventory item"""
    query = """
        UPDATE inventory
        SET name = $1, sku = $2, category = $3, quantity = $4, 
            unit_price = $5, reorder_level = $6, supplier = $7, updated_at = NOW()
        WHERE id = $8
        RETURNING id, name, sku, category, quantity, unit_price, reorder_level, supplier, created_at, updated_at
    """
    try:
        row = await db.fetchrow(
            query, item.name, item.sku, item.category, item.quantity,
            item.unit_price, item.reorder_level, item.supplier, item_id
        )
        if not row:
            raise HTTPException(status_code=404, detail="Item not found")
        invalidate_analysis_cache()
        return dict(row)
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.delete("/api/inventory/{item_id}")
async def delete_inventory_item(item_id: int, db=Depends(get_db)):
    """Delete an inventory item"""
    query = "DELETE FROM inventory WHERE id = $1 RETURNING id"
    try:
        row = await db.fetchrow(query, item_id)
        if not row:
            raise HTTPException(status_code=404, detail="Item not found")
        invalidate_analysis_cache()
        return {"message": "Item deleted successfully", "id": item_id}
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Database error: {str(e)}")

@app.get("/api/alerts", response_model=List[Alert])
async def get_alerts(db=Depends(get_db)):
    """Get inventory alerts (low stock, expiring items, etc.) - optimized with caching"""
    cache_key = "alerts:all"
    
    # Check cache first
    cached = get_cached_response(cache_key)
    if cached:
        return cached
    
    try:
        # Optimized: Get all inventory with expiry data in single query
        query = """
            SELECT i.id, i.name, i.sku, i.category, i.quantity, i.unit_price, 
                   i.reorder_level, i.supplier, i.created_at, i.updated_at,
                   s.expiry_date,
                   (s.expiry_date - CURRENT_DATE) AS days_to_expiry
            FROM inventory i
            LEFT JOIN inventory_status s ON i.sku = s.sku
            ORDER BY i.quantity ASC
        """
        rows = await db.fetch(query)
        
        alerts = []
        
        for row in rows:
            item = dict(row)
            
            # Alert 1: Low stock (below reorder level)
            if item['quantity'] <= item['reorder_level']:
                alerts.append(Alert(
                    alert_type="low_stock",
                    severity="high" if item['quantity'] == 0 else "medium",
                    sku=item['sku'],
                    item_name=item['name'],
                    message=f"Stock level ({item['quantity']}) is at or below reorder point ({item['reorder_level']})",
                    current_quantity=item['quantity'],
                    recommended_action="Create purchase order immediately" if item['quantity'] == 0 else "Reorder soon"
                ))

            # Alert 1b: Near reorder threshold (early warning)
            elif item['quantity'] <= int(item['reorder_level'] * 1.2):
                alerts.append(Alert(
                    alert_type="near_reorder",
                    severity="low",
                    sku=item['sku'],
                    item_name=item['name'],
                    message=f"Stock level ({item['quantity']}) is approaching reorder point ({item['reorder_level']})",
                    current_quantity=item['quantity'],
                    recommended_action="Monitor demand and plan next replenishment"
                ))
            
            # Alert 2: Out of stock
            if item['quantity'] == 0:
                alerts.append(Alert(
                    alert_type="out_of_stock",
                    severity="critical",
                    sku=item['sku'],
                    item_name=item['name'],
                    message=f"Item is completely out of stock",
                    current_quantity=0,
                    recommended_action="URGENT: Place emergency order"
                ))
            
            # Alert 3: Overstock (quantity > 5x reorder level)
            if item['quantity'] > item['reorder_level'] * 5:
                alerts.append(Alert(
                    alert_type="overstock",
                    severity="low",
                    sku=item['sku'],
                    item_name=item['name'],
                    message=f"Stock level ({item['quantity']}) significantly exceeds reorder point",
                    current_quantity=item['quantity'],
                    recommended_action="Consider reducing future orders or running promotion"
                ))
            
            # Alert 4: Expiry risk alerts (from same query result)
            if item['expiry_date'] is not None:
                raw_days = item['days_to_expiry']
                if raw_days is None:
                    days_to_expiry = None
                elif isinstance(raw_days, int):
                    days_to_expiry = raw_days
                else:
                    days_to_expiry = raw_days.days if hasattr(raw_days, 'days') else raw_days
                
                if days_to_expiry is not None and days_to_expiry <= 45:
                    if days_to_expiry <= 7:
                        severity = "critical"
                        action = "Prioritize clearance sales or immediate redistribution"
                    elif days_to_expiry <= 21:
                        severity = "high"
                        action = "Run promotion and reduce restocking for this SKU"
                    else:
                        severity = "medium"
                        action = "Monitor sell-through and prepare markdown plan"

                    alerts.append(Alert(
                        alert_type="expiry_risk",
                        severity=severity,
                        sku=item['sku'],
                        item_name=item['name'],
                        message=f"Product expires in {days_to_expiry} day(s)",
                        current_quantity=item['quantity'],
                        recommended_action=action
                    ))
        
        # Cache the result
        set_cached_response(cache_key, alerts)
        
        return alerts
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating alerts: {str(e)}")

@app.get("/api/forecast/{sku}", response_model=ForecastResponse)
async def get_demand_forecast(sku: str, days: int = 30, db=Depends(get_db)):
    """Get demand forecast for a specific SKU"""
    try:
        # Get item details
        item_query = "SELECT id, name, sku FROM inventory WHERE sku = $1"
        item = await db.fetchrow(item_query, sku)
        
        if not item:
            raise HTTPException(status_code=404, detail=f"SKU {sku} not found")
        
        # Get historical sales data from database
        sales_query = """
            SELECT date, SUM(quantity) as quantity
            FROM sales_transactions
            WHERE sku = $1
            GROUP BY date
            ORDER BY date ASC
        """
        sales_rows = await db.fetch(sales_query, sku)
        if sales_rows and len(sales_rows) >= 2:
            historical_data = pd.DataFrame([
                {'date': row['date'], 'quantity': float(row['quantity'])}
                for row in sales_rows
            ])
        else:
            # Fallback historical data if insufficient sales records for this SKU
            stock_qty = item['quantity'] if item.get('quantity') is not None else 20
            base_demand = max(5, int(stock_qty * 0.1))
            historical_data = pd.DataFrame({
                'date': pd.date_range(end=datetime.now(), periods=60, freq='D'),
                'quantity': [base_demand + (i % 7) for i in range(60)]
            })
        
        # Generate forecast
        forecast_df = forecast_demand(
            historical_data=historical_data,
            periods=days,
            sku=sku
        )
        
        # Get summary
        summary = get_forecast_summary(forecast_df)
        
        # Convert forecast to list of dicts
        forecast_data = forecast_df.to_dict('records')
        
        return ForecastResponse(
            sku=sku,
            item_name=item['name'],
            forecast_data=forecast_data,
            summary=summary
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating forecast: {str(e)}")

@app.get("/api/purchase-orders/suggestions", response_model=List[PurchaseOrderSuggestion])
async def get_purchase_order_suggestions(db=Depends(get_db)):
    """Get purchase order suggestions based on inventory levels and forecasts - optimized with caching"""
    cache_key = "suggestions:all"
    
    # Check cache first
    cached = get_cached_response(cache_key)
    if cached:
        return cached
    
    try:
        # Optimized: Get inventory with sales history in single query
        query = """
            SELECT i.id, i.name, i.sku, i.category, i.quantity, i.unit_price, 
                   i.reorder_level, i.supplier, i.created_at, i.updated_at,
                   COALESCE(AVG(s.quantity), 30) as avg_daily_demand
            FROM inventory i
            LEFT JOIN sales_transactions s ON i.sku = s.sku
                AND s.date >= CURRENT_DATE - INTERVAL '90 days'
            GROUP BY i.id, i.name, i.sku, i.category, i.quantity, i.unit_price, 
                     i.reorder_level, i.supplier, i.created_at, i.updated_at
            ORDER BY i.quantity ASC
        """
        rows = await db.fetch(query)
        
        suggestions = []
        
        for row in rows:
            item = dict(row)
            
            # Convert Decimal to float for calculations
            unit_price = float(item['unit_price'])
            avg_daily_demand = float(item['avg_daily_demand']) if item['avg_daily_demand'] else 30.0
            annual_demand = avg_daily_demand * 365
            
            # Calculate reorder point
            rop_data = calculate_reorder_point(
                avg_daily_demand=avg_daily_demand,
                lead_time_days=7,  # Assume 7-day lead time
                service_level=0.95
            )
            
            # Determine if order is needed FIRST (avoid calculation for non-urgent items)
            needs_order = item['quantity'] <= rop_data['reorder_point']
            
            if needs_order:
                # Only calculate EOQ for items that need orders
                eoq_data = calculate_economic_order_quantity(
                    annual_demand=annual_demand,
                    ordering_cost=50.0,
                    holding_cost_per_unit=unit_price * 0.25
                )
                
                # Calculate urgency
                if item['quantity'] == 0:
                    urgency = "critical"
                    reason = "Out of stock"
                elif item['quantity'] < rop_data['safety_stock']:
                    urgency = "high"
                    reason = "Below safety stock level"
                elif item['quantity'] <= item['reorder_level']:
                    urgency = "medium"
                    reason = "At or below reorder point"
                else:
                    urgency = "low"
                    reason = "Approaching reorder point"
                
                # Suggested order quantity (use EOQ)
                suggested_qty = eoq_data['eoq']
                estimated_cost = suggested_qty * unit_price
                
                suggestions.append(PurchaseOrderSuggestion(
                    sku=item['sku'],
                    item_name=item['name'],
                    current_quantity=item['quantity'],
                    reorder_point=rop_data['reorder_point'],
                    suggested_order_quantity=suggested_qty,
                    estimated_cost=round(estimated_cost, 2),
                    urgency=urgency,
                    reason=reason,
                    unit_price=round(unit_price, 2),
                    supplier=item.get('supplier')
                ))
        
        # Sort by urgency (critical first)
        urgency_order = {"critical": 0, "high": 1, "medium": 2, "low": 3}
        suggestions.sort(key=lambda x: urgency_order.get(x.urgency, 4))
        
        # Cache the result
        set_cached_response(cache_key, suggestions)
        
        return suggestions
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating purchase order suggestions: {str(e)}")

async def full_analysis_engine():
    """Background task to run comprehensive analysis with parallel processing"""
    global db_pool
    if not db_pool:
        logger.error("Database pool not available")
        return
    
    async with db_pool.acquire() as db:
        try:
            # Load inventory data
            inventory_query = """
                SELECT id, name, sku, category, quantity, unit_price, 
                       reorder_level, supplier, created_at, updated_at
                FROM inventory
                ORDER BY created_at DESC
            """
            inventory_rows = await db.fetch(inventory_query)
            inventory_items = [dict(row) for row in inventory_rows]
            
            if not inventory_items:
                logger.info("No inventory items found")
                return
            
            # Clear old results
            await db.execute("DELETE FROM results_summary WHERE analysis_date < CURRENT_DATE - INTERVAL '7 days'")
            
            # Create thread pool for CPU-intensive operations
            with ThreadPoolExecutor(max_workers=4) as executor:
                loop = asyncio.get_event_loop()
                
                # Process items in batches with concurrency
                results_batch = []
                
                for item in inventory_items:
                    # Get historical sales for this SKU
                    sales_query = """
                        SELECT date, SUM(quantity) as quantity
                        FROM sales_transactions
                        WHERE sku = $1
                        GROUP BY date
                        ORDER BY date DESC
                        LIMIT 90
                    """
                    sales_rows = await db.fetch(sales_query, item['sku'])
                    
                    if sales_rows:
                        # Create historical data DataFrame
                        historical_data = pd.DataFrame([
                            {'date': row['date'], 'quantity': row['quantity']}
                            for row in sales_rows
                        ])
                        
                        try:
                            # Run forecast in thread pool (CPU-intensive)
                            forecast_df = await loop.run_in_executor(
                                executor,
                                forecast_demand,
                                historical_data,
                                30,
                                item['sku']
                            )
                            
                            avg_daily_demand = historical_data['quantity'].mean()
                            forecasted_demand = forecast_df['predicted_demand'].mean()
                            
                            # Calculate reorder point
                            rop_data = calculate_reorder_point(
                                avg_daily_demand=avg_daily_demand,
                                lead_time_days=7,
                                service_level=0.95
                            )
                            
                            # Calculate EOQ
                            eoq_data = calculate_economic_order_quantity(
                                annual_demand=avg_daily_demand * 365,
                                ordering_cost=50.0,
                                holding_cost_per_unit=float(item['unit_price']) * 0.25
                            )
                            
                            # Get expiry risk if available
                            expiry_query = "SELECT expiry_date FROM inventory_status WHERE sku = $1"
                            expiry_row = await db.fetchrow(expiry_query, item['sku'])
                            expiry_risk_score = 0
                            
                            if expiry_row and expiry_row['expiry_date']:
                                risk_data = calculate_expiry_risk_score(
                                    expiry_date=expiry_row['expiry_date'],
                                    current_quantity=item['quantity'],
                                    avg_daily_demand=avg_daily_demand,
                                    shelf_life_days=60
                                )
                                expiry_risk_score = risk_data['risk_score']
                            
                            # Accumulate results for batch insert
                            results_batch.append((
                                item['sku'],
                                forecasted_demand,
                                rop_data['reorder_point'],
                                rop_data['safety_stock'],
                                expiry_risk_score,
                                eoq_data['eoq']
                            ))
                            
                        except Exception as e:
                            logger.error(f"Analysis error for {item['sku']}: {e}")
                            continue
                
                # Batch insert all results at once (much faster)
                if results_batch:
                    insert_query = """
                        INSERT INTO results_summary 
                        (sku, forecasted_demand, reorder_point, safety_stock, 
                         expiry_risk_score, suggested_order_quantity)
                        VALUES ($1, $2, $3, $4, $5, $6)
                    """
                    await db.executemany(insert_query, results_batch)
                    logger.info(f"Analysis completed and stored for {len(results_batch)} items")
            
        except Exception as e:
            logger.error(f"Background analysis error: {e}")

@app.post("/api/run-analysis", response_model=AnalysisStatusResponse)
async def run_comprehensive_analysis(background_tasks: BackgroundTasks):
    """
    Trigger comprehensive inventory analysis in background.
    This runs:
    - Demand forecasting (Prophet)
    - Cross-selling analysis (Apriori)
    - Expiry risk detection
    - Reorder point calculations
    
    Results are saved to database and can be retrieved via /api/alerts and /api/purchase-orders/suggestions
    """
    try:
        # Add background task
        background_tasks.add_task(full_analysis_engine)
        
        return AnalysisStatusResponse(
            message="Optimization started. Check /api/alerts and /api/purchase-orders/suggestions in a few moments.",
            status="processing"
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error starting analysis: {str(e)}")

@app.get("/api/analysis-results", response_model=List[Dict])
async def get_analysis_results(db=Depends(get_db)):
    """
    Get the latest analysis results from the database.
    """
    try:
        query = """
            SELECT r.sku, i.name, r.forecasted_demand, r.reorder_point, 
                   r.safety_stock, r.expiry_risk_score, r.suggested_order_quantity,
                   r.analysis_date
            FROM results_summary r
            JOIN inventory i ON r.sku = i.sku
            WHERE r.analysis_date >= CURRENT_DATE
            ORDER BY r.analysis_date DESC, r.sku
        """
        rows = await db.fetch(query)
        
        results = []
        for row in rows:
            results.append({
                'sku': row['sku'],
                'name': row['name'],
                'forecasted_demand': float(row['forecasted_demand']) if row['forecasted_demand'] else 0,
                'reorder_point': float(row['reorder_point']) if row['reorder_point'] else 0,
                'safety_stock': float(row['safety_stock']) if row['safety_stock'] else 0,
                'expiry_risk_score': row['expiry_risk_score'] or 0,
                'suggested_order_quantity': float(row['suggested_order_quantity']) if row['suggested_order_quantity'] else 0,
                'analysis_date': row['analysis_date']
            })
        
        return results
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error fetching results: {str(e)}")

@app.get("/api/run-analysis-sync", response_model=ComprehensiveAnalysisResponse)
async def run_comprehensive_analysis_sync(db=Depends(get_db), force_refresh: bool = False):
    """
    Synchronous comprehensive analysis with caching.
    Set force_refresh=true to bypass cache.
    """
    # Check cache first (unless force refresh requested)
    if not force_refresh:
        cached = get_cached_analysis()
        if cached:
            print("✅ Returning cached analysis")
            return cached
    
    try:
        # 1. Load inventory data
        inventory_query = """
            SELECT id, name, sku, category, quantity, unit_price, 
                   reorder_level, supplier, created_at, updated_at
            FROM inventory
            ORDER BY created_at DESC
        """
        inventory_rows = await db.fetch(inventory_query)
        inventory_items = [dict(row) for row in inventory_rows]
        
        if not inventory_items:
            raise HTTPException(status_code=404, detail="No inventory items found")
        
        # Inventory summary
        total_items = len(inventory_items)
        total_value = sum(item['quantity'] * item['unit_price'] for item in inventory_items)
        low_stock_count = sum(1 for item in inventory_items if item['quantity'] <= item['reorder_level'])
        out_of_stock_count = sum(1 for item in inventory_items if item['quantity'] == 0)
        
        inventory_summary = {
            'total_items': total_items,
            'total_inventory_value': round(total_value, 2),
            'low_stock_items': low_stock_count,
            'out_of_stock_items': out_of_stock_count,
            'categories': list(set(item['category'] for item in inventory_items))
        }
        
        # 2. Run demand forecasting for top SKUs using real sales history (PARALLEL)
        demand_forecasts = []

        # Choose SKUs with highest sold quantity so chart reflects active products.
        top_skus_query = """
            SELECT i.sku, i.name, COALESCE(SUM(s.quantity), 0) AS sold_qty
            FROM inventory i
            LEFT JOIN sales_transactions s ON s.sku = i.sku
            GROUP BY i.sku, i.name
            ORDER BY sold_qty DESC, i.sku
            LIMIT 10
        """
        top_sku_rows = await db.fetch(top_skus_query)

        # Collect data for all SKUs first
        sku_data_list = []
        for row in top_sku_rows:
            sku = row['sku']
            item_name = row['name']

            history_query = """
                SELECT date, SUM(quantity) AS quantity
                FROM sales_transactions
                WHERE sku = $1
                GROUP BY date
                ORDER BY date
            """
            history_rows = await db.fetch(history_query, sku)

            if history_rows and len(history_rows) >= 2:
                raw_history = pd.DataFrame([
                    {'date': r['date'], 'quantity': int(r['quantity'])}
                    for r in history_rows
                ])

                # Keep recent history and fill missing dates with zero demand.
                raw_history['date'] = pd.to_datetime(raw_history['date'])
                last_date = raw_history['date'].max()
                start_date = max(raw_history['date'].min(), last_date - pd.Timedelta(days=119))

                dense_dates = pd.DataFrame({
                    'date': pd.date_range(start=start_date, end=last_date, freq='D')
                })
                historical_data = dense_dates.merge(raw_history, on='date', how='left').fillna({'quantity': 0})

                # Clip extreme spikes so averages stay realistic for dashboard consumption.
                if len(historical_data) >= 7:
                    q99 = historical_data['quantity'].quantile(0.99)
                    if pd.notna(q99):
                        historical_data['quantity'] = historical_data['quantity'].clip(lower=0, upper=q99)
            else:
                # Fallback only when SKU has insufficient history.
                base = max(1, int(row['sold_qty']) // 10)
                historical_data = pd.DataFrame({
                    'date': pd.date_range(end=datetime.now(), periods=30, freq='D'),
                    'quantity': [base + (i % 7) for i in range(30)]
                })

            sku_data_list.append({
                'sku': sku,
                'item_name': item_name,
                'historical_data': historical_data
            })

        # Process forecasts in parallel using ThreadPoolExecutor
        def process_forecast(data):
            """Helper function for parallel forecast processing"""
            try:
                forecast_df = forecast_demand(
                    historical_data=data['historical_data'],
                    periods=30,
                    sku=data['sku']
                )
                
                summary = get_forecast_summary(forecast_df)
                recent_actual_avg = round(float(data['historical_data']['quantity'].tail(30).mean()), 2)
                blended_avg = round((summary['avg_predicted_demand'] * 0.7) + (recent_actual_avg * 0.3), 2)
                
                return {
                    'sku': data['sku'],
                    'item_name': data['item_name'],
                    'avg_predicted_demand': blended_avg,
                    'total_predicted_demand': summary['total_predicted_demand'],
                    'forecast_period_days': summary['forecast_period_days']
                }
            except Exception as e:
                print(f"Forecast error for {data['sku']}: {e}")
                return None

        # Use ThreadPoolExecutor for parallel forecasting (4 workers)
        loop = asyncio.get_event_loop()
        with ThreadPoolExecutor(max_workers=4) as executor:
            results = await asyncio.gather(*[
                loop.run_in_executor(executor, process_forecast, data)
                for data in sku_data_list
            ])
            
            # Filter out None results (failed forecasts) and extend demand_forecasts
            demand_forecasts.extend([r for r in results if r is not None])
        
        # 3. Run cross-selling analysis
        # Fetch real transaction data from database grouped by transaction_id
        basket_query = """
            SELECT transaction_id, ARRAY_AGG(sku) as items
            FROM sales_transactions
            GROUP BY transaction_id
            HAVING COUNT(DISTINCT sku) >= 2
        """
        basket_rows = await db.fetch(basket_query)
        
        # Convert to list of lists for Apriori
        real_transactions = [list(row['items']) for row in basket_rows]
        
        # If not enough real basket data, generate sample transactions for demo
        if len(real_transactions) < 3:
            sample_transactions = [
                [item['sku'] for item in inventory_items[:3]],
                [item['sku'] for item in inventory_items[1:4]],
                [item['sku'] for item in inventory_items[0:2]],
                [item['sku'] for item in inventory_items[2:5]] if len(inventory_items) >= 5 else [item['sku'] for item in inventory_items[:2]],
                [inventory_items[0]['sku'], inventory_items[-1]['sku']],  # First and last
            ]
            transactions_to_use = sample_transactions
            transaction_source = 'sample_data'
        else:
            transactions_to_use = real_transactions
            transaction_source = 'real_data'
        
        cross_sell_results = {'status': 'no_data', 'source': transaction_source}
        try:
            if len(transactions_to_use) >= 3:
                cross_sell_analysis = analyze_cross_sell_opportunities(
                    transactions=transactions_to_use,
                    min_support=0.15,  # Lower threshold for small datasets
                    min_confidence=0.4,
                    top_n=5
                )
                
                # Convert top rules to JSON-serializable format
                top_rules = []
                if not cross_sell_analysis['top_rules'].empty:
                    for _, rule in cross_sell_analysis['top_rules'].iterrows():
                        top_rules.append({
                            'if_items': list(rule['antecedents']),
                            'then_items': list(rule['consequents']),
                            'confidence': round(rule['confidence'], 3),
                            'lift': round(rule['lift'], 3),
                            'support': round(rule['support'], 3)
                        })
                
                cross_sell_results = {
                    'status': 'success',
                    'source': transaction_source,
                    'summary': cross_sell_analysis['summary'],
                    'top_rules': top_rules
                }
        except Exception as e:
            cross_sell_results = {'status': 'error', 'source': transaction_source, 'message': str(e)}
        
        # 4. Detect expiry risks using real expiry data from inventory_status
        expiry_risks = []
        for item in inventory_items:
            # Get real expiry date from inventory_status table
            expiry_query = "SELECT expiry_date, lead_time FROM inventory_status WHERE sku = $1"
            expiry_row = await db.fetchrow(expiry_query, item['sku'])
            
            if expiry_row and expiry_row['expiry_date']:
                expiry_date = expiry_row['expiry_date']
                if isinstance(expiry_date, date) and not isinstance(expiry_date, datetime):
                    expiry_date = datetime.combine(expiry_date, datetime.min.time())
                
                # Calculate average daily demand from sales data
                demand_query = """
                    SELECT AVG(quantity) as avg_demand
                    FROM sales_transactions
                    WHERE sku = $1
                """
                demand_row = await db.fetchrow(demand_query, item['sku'])
                avg_daily_demand = float(demand_row['avg_demand']) if demand_row and demand_row['avg_demand'] else 5.0
                
                shelf_life_days = 60  # Default shelf life
            else:
                # Fallback: use creation date + shelf life
                days_since_created = (datetime.now() - item['created_at']).days
                shelf_life_days = 60
                expiry_date = item['created_at'] + timedelta(days=shelf_life_days)
                avg_daily_demand = 5 + (item['quantity'] % 10)
            
            try:
                risk_data = calculate_expiry_risk_score(
                    expiry_date=expiry_date,
                    current_quantity=item['quantity'],
                    avg_daily_demand=avg_daily_demand,
                    shelf_life_days=shelf_life_days
                )
                
                # Only include items with medium or higher risk
                if risk_data['risk_score'] >= 21:
                    expiry_risks.append({
                        'sku': item['sku'],
                        'item_name': item['name'],
                        'risk_score': risk_data['risk_score'],
                        'risk_level': risk_data['risk_level'],
                        'days_until_expiry': risk_data['days_until_expiry'],
                        'recommended_action': risk_data['recommended_action']
                    })
            except Exception as e:
                print(f"Expiry risk error for {item['sku']}: {e}")
        
        # 5. Calculate reorder points and suggestions
        reorder_suggestions = []
        for item in inventory_items:
            # Generate sample historical demand
            avg_daily_demand = 30 + (item['quantity'] % 15)
            demand_std_dev = avg_daily_demand * 0.2
            annual_demand = avg_daily_demand * 365
            
            try:
                # Calculate reorder point
                rop_data = calculate_reorder_point(
                    avg_daily_demand=avg_daily_demand,
                    lead_time_days=7,
                    service_level=0.95,
                    demand_std_dev=demand_std_dev
                )
                
                # Calculate EOQ
                eoq_data = calculate_economic_order_quantity(
                    annual_demand=annual_demand,
                    ordering_cost=50.0,
                    holding_cost_per_unit=item['unit_price'] * 0.25
                )
                
                # Check if reorder is needed
                if item['quantity'] <= rop_data['reorder_point']:
                    reorder_suggestions.append({
                        'sku': item['sku'],
                        'item_name': item['name'],
                        'current_quantity': item['quantity'],
                        'reorder_point': rop_data['reorder_point'],
                        'safety_stock': rop_data['safety_stock'],
                        'suggested_order_quantity': eoq_data['eoq'],
                        'estimated_cost': round(eoq_data['eoq'] * item['unit_price'], 2),
                        'urgency': 'critical' if item['quantity'] == 0 else 'high' if item['quantity'] < rop_data['safety_stock'] else 'medium'
                    })
            except Exception as e:
                print(f"Reorder calculation error for {item['sku']}: {e}")
        
        # Alerts summary
        alerts_summary = {
            'total_alerts': low_stock_count + out_of_stock_count + len(expiry_risks),
            'critical_alerts': out_of_stock_count,
            'high_risk_expiry': len([r for r in expiry_risks if r['risk_level'] in ['High', 'Critical']]),
            'reorder_needed': len(reorder_suggestions)
        }
        
        response = ComprehensiveAnalysisResponse(
            timestamp=datetime.now(),
            inventory_summary=inventory_summary,
            demand_forecasts=demand_forecasts,
            cross_sell_recommendations=cross_sell_results,
            expiry_risks=expiry_risks,
            reorder_suggestions=reorder_suggestions,
            alerts_summary=alerts_summary
        )
        
        # Store in cache for subsequent requests
        set_cached_analysis(response)
        print("✅ Analysis cached for 5 minutes")
        
        return response
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error running comprehensive analysis: {str(e)}")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000, reload=True)

# ============ FAST LIGHTWEIGHT ENDPOINTS ============

@app.get("/api/dashboard-summary")
async def get_dashboard_summary(db=Depends(get_db)):
    """
    Fast dashboard summary without heavy ML analysis.
    Returns inventory counts, values, and basic stats.
    """
    try:
        # Quick inventory summary
        summary_query = """
            SELECT 
                COUNT(*) as total_items,
                COALESCE(SUM(quantity * unit_price), 0) as total_value,
                COUNT(DISTINCT category) as category_count,
                SUM(CASE WHEN quantity <= reorder_level THEN 1 ELSE 0 END) as low_stock,
                SUM(CASE WHEN quantity = 0 THEN 1 ELSE 0 END) as out_of_stock
            FROM inventory
        """
        summary = await db.fetchrow(summary_query)
        
        # Get categories
        cat_query = "SELECT DISTINCT category FROM inventory ORDER BY category"
        categories = [row['category'] for row in await db.fetch(cat_query)]
        
        # Count expiry risks (items expiring in 30 days)
        expiry_query = """
            SELECT COUNT(*) as expiry_count
            FROM inventory_status
            WHERE expiry_date <= CURRENT_DATE + INTERVAL '30 days'
        """
        expiry_row = await db.fetchrow(expiry_query)
        expiry_count = expiry_row['expiry_count'] if expiry_row else 0
        
        return {
            'inventory_summary': {
                'total_items': summary['total_items'],
                'total_inventory_value': round(float(summary['total_value']), 2),
                'low_stock_items': summary['low_stock'],
                'out_of_stock_items': summary['out_of_stock'],
                'categories': categories
            },
            'alerts_summary': {
                'total_alerts': summary['low_stock'] + expiry_count,
                'critical_alerts': summary['out_of_stock'],
                'high_risk_expiry': expiry_count,
                'reorder_needed': summary['low_stock']
            }
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/cross-sell-cached")
async def get_cross_sell_cached():
    """Return cached cross-sell results without re-running analysis"""
    cached = get_cached_analysis()
    if cached:
        return cached.cross_sell_recommendations
    return {'status': 'no_cache', 'message': 'Run analysis first to see cross-sell data'}

@app.get("/api/forecasts-cached")
async def get_forecasts_cached():
    """Return cached forecast results without re-running analysis"""
    cached = get_cached_analysis()
    if cached:
        return cached.demand_forecasts
    return []

@app.get("/api/expiry-risks-cached")
async def get_expiry_risks_cached():
    """Return cached expiry risk results"""
    cached = get_cached_analysis()
    if cached:
        return cached.expiry_risks
    return []


# ============================================================================
# EMAIL NOTIFICATION ENDPOINTS
# ============================================================================

@app.get("/api/email/settings", response_model=EmailSettingsResponse)
async def get_email_settings():
    """Get current email configuration (passwords are not returned)"""
    is_configured = bool(
        runtime_email_settings.smtp_username and 
        runtime_email_settings.smtp_password and 
        runtime_email_settings.from_email
    )
    
    return EmailSettingsResponse(
        smtp_host=runtime_email_settings.smtp_host,
        smtp_port=runtime_email_settings.smtp_port,
        from_email=runtime_email_settings.from_email or "",
        from_name=runtime_email_settings.from_name,
        enabled=runtime_email_settings.enabled,
        is_configured=is_configured
    )


@app.put("/api/email/settings", response_model=EmailSettingsResponse)
async def update_email_settings(settings: EmailSettingsRequest):
    """Update email configuration settings"""
    if settings.smtp_host is not None:
        runtime_email_settings.smtp_host = settings.smtp_host
    if settings.smtp_port is not None:
        runtime_email_settings.smtp_port = settings.smtp_port
    if settings.smtp_username is not None:
        runtime_email_settings.smtp_username = settings.smtp_username
    if settings.smtp_password is not None:
        runtime_email_settings.smtp_password = settings.smtp_password
    if settings.from_email is not None:
        runtime_email_settings.from_email = settings.from_email
    if settings.from_name is not None:
        runtime_email_settings.from_name = settings.from_name
    if settings.enabled is not None:
        runtime_email_settings.enabled = settings.enabled
    
    is_configured = bool(
        runtime_email_settings.smtp_username and 
        runtime_email_settings.smtp_password and 
        runtime_email_settings.from_email
    )
    
    return EmailSettingsResponse(
        smtp_host=runtime_email_settings.smtp_host,
        smtp_port=runtime_email_settings.smtp_port,
        from_email=runtime_email_settings.from_email or "",
        from_name=runtime_email_settings.from_name,
        enabled=runtime_email_settings.enabled,
        is_configured=is_configured
    )


@app.post("/api/email/send-alerts", response_model=SendEmailResponse)
async def send_alert_email(request: SendEmailRequest, db=Depends(get_db)):
    """
    Send inventory alerts via email with professional HTML template.
    Optionally filter by alert_types or severity levels.
    """
    try:
        # Get all current alerts
        query = """
            SELECT id, name, sku, category, quantity, unit_price, 
                   reorder_level, supplier, created_at, updated_at
            FROM inventory
            ORDER BY quantity ASC
        """
        rows = await db.fetch(query)
        
        alerts = []
        
        for row in rows:
            item = dict(row)
            
            # Low stock alert
            if item['quantity'] <= item['reorder_level']:
                alerts.append({
                    'alert_type': 'low_stock',
                    'severity': 'high' if item['quantity'] == 0 else 'medium',
                    'sku': item['sku'],
                    'item_name': item['name'],
                    'message': f"Stock level ({item['quantity']}) is at or below reorder point ({item['reorder_level']})",
                    'current_quantity': item['quantity'],
                    'reorder_level': item['reorder_level'],
                    'recommended_action': "Create purchase order immediately" if item['quantity'] == 0 else "Reorder soon"
                })
            
            # Near reorder threshold
            elif item['quantity'] <= int(item['reorder_level'] * 1.2):
                alerts.append({
                    'alert_type': 'near_reorder',
                    'severity': 'low',
                    'sku': item['sku'],
                    'item_name': item['name'],
                    'message': f"Stock level ({item['quantity']}) is approaching reorder point ({item['reorder_level']})",
                    'current_quantity': item['quantity'],
                    'reorder_level': item['reorder_level'],
                    'recommended_action': "Monitor demand and plan next replenishment"
                })
            
            # Out of stock
            if item['quantity'] == 0:
                alerts.append({
                    'alert_type': 'out_of_stock',
                    'severity': 'critical',
                    'sku': item['sku'],
                    'item_name': item['name'],
                    'message': "Item is completely out of stock",
                    'current_quantity': 0,
                    'reorder_level': item['reorder_level'],
                    'recommended_action': "URGENT: Place emergency order"
                })
        
        # Expiry risk alerts
        expiry_query = """
            SELECT i.sku, i.name, i.quantity, i.reorder_level, s.expiry_date,
                   (s.expiry_date - CURRENT_DATE) AS days_to_expiry
            FROM inventory_status s
            JOIN inventory i ON i.sku = s.sku
            WHERE s.expiry_date IS NOT NULL
              AND s.expiry_date <= CURRENT_DATE + INTERVAL '45 days'
            ORDER BY s.expiry_date ASC
        """
        expiry_rows = await db.fetch(expiry_query)
        
        for row in expiry_rows:
            raw_days = row['days_to_expiry']
            if raw_days is None:
                continue
            days_to_expiry = raw_days if isinstance(raw_days, int) else raw_days.days
            if days_to_expiry is None:
                continue
            
            if days_to_expiry <= 7:
                severity = "critical"
                action = "Prioritize clearance sales or immediate redistribution"
            elif days_to_expiry <= 21:
                severity = "high"
                action = "Run promotion and reduce restocking for this SKU"
            else:
                severity = "medium"
                action = "Monitor sell-through and prepare markdown plan"
            
            alerts.append({
                'alert_type': 'expiry_risk',
                'severity': severity,
                'sku': row['sku'],
                'item_name': row['name'],
                'message': f"Product expires in {days_to_expiry} day(s)",
                'current_quantity': row['quantity'],
                'reorder_level': row.get('reorder_level', 0),
                'days_to_expiry': days_to_expiry,
                'recommended_action': action
            })
        
        # Apply filters if provided
        if request.alert_types:
            alerts = [a for a in alerts if a['alert_type'] in request.alert_types]
        
        if request.severity_filter:
            alerts = [a for a in alerts if a['severity'] in request.severity_filter]
        
        if not alerts:
            return SendEmailResponse(
                success=False,
                message="No alerts matching the specified criteria to send",
                alerts_sent=0
            )
        
        # Send the email
        config = runtime_email_settings.to_config()
        result = await send_inventory_alerts_email(
            alerts=alerts,
            recipient_email=request.recipient_email,
            config=config
        )
        
        return SendEmailResponse(
            success=result['success'],
            message=result['message'],
            alerts_sent=len(alerts) if result['success'] else 0
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error sending email: {str(e)}")


@app.post("/api/email/test", response_model=SendEmailResponse)
async def send_test_email(request: TestEmailRequest):
    """Send a test email to verify configuration"""
    # Create sample test alerts
    test_alerts = [
        {
            'alert_type': 'expiry_risk',
            'severity': 'critical',
            'sku': 'TEST-001',
            'item_name': 'Sample Product A (Test)',
            'message': 'Product expires in 5 day(s)',
            'current_quantity': 50,
            'days_to_expiry': 5,
            'recommended_action': 'This is a TEST email - no action required'
        },
        {
            'alert_type': 'low_stock',
            'severity': 'high',
            'sku': 'TEST-002',
            'item_name': 'Sample Product B (Test)',
            'message': 'Stock level (8) is below reorder point (15)',
            'current_quantity': 8,
            'reorder_level': 15,
            'recommended_action': 'This is a TEST email - no action required'
        },
        {
            'alert_type': 'out_of_stock',
            'severity': 'critical',
            'sku': 'TEST-003',
            'item_name': 'Sample Product C (Test)',
            'message': 'Item is completely out of stock',
            'current_quantity': 0,
            'reorder_level': 10,
            'recommended_action': 'This is a TEST email - no action required'
        }
    ]
    
    config = runtime_email_settings.to_config()
    result = await send_inventory_alerts_email(
        alerts=test_alerts,
        recipient_email=request.recipient_email,
        config=config
    )
    
    return SendEmailResponse(
        success=result['success'],
        message=result['message'],
        alerts_sent=3 if result['success'] else 0
    )


@app.get("/api/email/preview", response_class=HTMLResponse)
async def preview_alert_email(db=Depends(get_db)):
    """
    Preview the email template with current alerts (returns HTML).
    Useful for testing the email layout without actually sending.
    """
    try:
        # Get current alerts (similar to send_alert_email)
        query = """
            SELECT id, name, sku, category, quantity, unit_price, 
                   reorder_level, supplier
            FROM inventory
            WHERE quantity <= reorder_level * 1.2
            ORDER BY quantity ASC
            LIMIT 10
        """
        rows = await db.fetch(query)
        
        alerts = []
        for row in rows:
            item = dict(row)
            if item['quantity'] == 0:
                alerts.append({
                    'alert_type': 'out_of_stock',
                    'severity': 'critical',
                    'sku': item['sku'],
                    'item_name': item['name'],
                    'message': "Item is completely out of stock",
                    'current_quantity': 0,
                    'reorder_level': item['reorder_level'],
                    'recommended_action': "URGENT: Place emergency order"
                })
            elif item['quantity'] <= item['reorder_level']:
                alerts.append({
                    'alert_type': 'low_stock',
                    'severity': 'high' if item['quantity'] <= item['reorder_level'] * 0.5 else 'medium',
                    'sku': item['sku'],
                    'item_name': item['name'],
                    'message': f"Stock level ({item['quantity']}) is at or below reorder point ({item['reorder_level']})",
                    'current_quantity': item['quantity'],
                    'reorder_level': item['reorder_level'],
                    'recommended_action': "Create purchase order soon"
                })
        
        # Add expiry alerts
        expiry_query = """
            SELECT i.sku, i.name, i.quantity, i.reorder_level, s.expiry_date,
                   (s.expiry_date - CURRENT_DATE) AS days_to_expiry
            FROM inventory_status s
            JOIN inventory i ON i.sku = s.sku
            WHERE s.expiry_date IS NOT NULL
              AND s.expiry_date <= CURRENT_DATE + INTERVAL '45 days'
            ORDER BY s.expiry_date ASC
            LIMIT 5
        """
        expiry_rows = await db.fetch(expiry_query)
        
        for row in expiry_rows:
            raw_days = row['days_to_expiry']
            if raw_days is None:
                continue
            days_to_expiry = raw_days if isinstance(raw_days, int) else raw_days.days
            
            severity = "critical" if days_to_expiry <= 7 else ("high" if days_to_expiry <= 21 else "medium")
            
            alerts.append({
                'alert_type': 'expiry_risk',
                'severity': severity,
                'sku': row['sku'],
                'item_name': row['name'],
                'message': f"Product expires in {days_to_expiry} day(s)",
                'current_quantity': row['quantity'],
                'days_to_expiry': days_to_expiry,
                'recommended_action': "Review expiry management options"
            })
        
        # If no real alerts, use sample data
        if not alerts:
            alerts = [
                {
                    'alert_type': 'expiry_risk',
                    'severity': 'critical',
                    'sku': 'SAMPLE-001',
                    'item_name': 'Sample Expiring Product',
                    'message': 'Product expires in 3 day(s)',
                    'current_quantity': 25,
                    'days_to_expiry': 3,
                    'recommended_action': 'Prioritize clearance sales'
                },
                {
                    'alert_type': 'low_stock',
                    'severity': 'high',
                    'sku': 'SAMPLE-002',
                    'item_name': 'Sample Low Stock Product',
                    'message': 'Stock level (5) is below reorder point (20)',
                    'current_quantity': 5,
                    'reorder_level': 20,
                    'recommended_action': 'Create purchase order'
                },
                {
                    'alert_type': 'out_of_stock',
                    'severity': 'critical',
                    'sku': 'SAMPLE-003',
                    'item_name': 'Sample Out of Stock Product',
                    'message': 'Item is completely out of stock',
                    'current_quantity': 0,
                    'reorder_level': 15,
                    'recommended_action': 'URGENT: Place emergency order'
                }
            ]
        
        # Generate preview HTML
        html_content = get_email_preview_html(alerts)
        return HTMLResponse(content=html_content)
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error generating preview: {str(e)}")


@app.post("/api/email/send-expiry-alerts", response_model=SendEmailResponse)
async def send_expiry_alerts_only(request: SendEmailRequest, db=Depends(get_db)):
    """Send only near-expiry stock alerts via email"""
    request.alert_types = ['expiry_risk']
    return await send_alert_email(request, db)


@app.post("/api/email/send-reorder-alerts", response_model=SendEmailResponse)
async def send_reorder_alerts_only(request: SendEmailRequest, db=Depends(get_db)):
    """Send only low stock and reorder alerts via email"""
    request.alert_types = ['low_stock', 'near_reorder', 'out_of_stock']
    return await send_alert_email(request, db)

