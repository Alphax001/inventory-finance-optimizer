"""
System Test Script for Inventory Finance Optimizer
Verifies all main functions are working correctly.
"""

import sys
import os

# Ensure UTF-8 output encoding on Windows consoles
if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

# Add the project to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

def test_imports():
    """Test that all required modules can be imported"""
    print("\n" + "="*60)
    print("1. TESTING IMPORTS")
    print("="*60)
    
    errors = []
    
    # Test FastAPI and core imports
    try:
        from fastapi import FastAPI
        print("✅ FastAPI imported successfully")
    except ImportError as e:
        errors.append(f"❌ FastAPI: {e}")
    
    try:
        import asyncpg
        print("✅ asyncpg imported successfully")
    except ImportError as e:
        errors.append(f"❌ asyncpg: {e}")
    
    try:
        import pandas as pd
        print("✅ pandas imported successfully")
    except ImportError as e:
        errors.append(f"❌ pandas: {e}")
    
    try:
        from prophet import Prophet
        print("✅ Prophet (forecasting) imported successfully")
    except ImportError as e:
        errors.append(f"❌ Prophet: {e}")
    
    try:
        from mlxtend.frequent_patterns import apriori
        print("✅ mlxtend (cross-sell analysis) imported successfully")
    except ImportError as e:
        errors.append(f"❌ mlxtend: {e}")
    
    # Test our custom services
    try:
        from backend.services.forecast_service import forecast_demand
        print("✅ Forecast service imported successfully")
    except ImportError as e:
        errors.append(f"❌ Forecast service: {e}")
    
    try:
        from backend.services.inventory_optimization import calculate_reorder_point, calculate_expiry_risk_score
        print("✅ Inventory optimization service imported successfully")
    except ImportError as e:
        errors.append(f"❌ Inventory optimization: {e}")
    
    try:
        from backend.services.cross_sell_service import analyze_cross_sell_opportunities
        print("✅ Cross-sell service imported successfully")
    except ImportError as e:
        errors.append(f"❌ Cross-sell service: {e}")
    
    try:
        from backend.services.email_service import send_inventory_alerts_email, get_email_preview_html
        print("✅ Email service imported successfully")
    except ImportError as e:
        errors.append(f"❌ Email service: {e}")
    
    if errors:
        print("\n⚠️ Import Errors:")
        for err in errors:
            print(f"   {err}")
        return False
    return True


def test_forecast_service():
    """Test the forecast service with sample data"""
    print("\n" + "="*60)
    print("2. TESTING FORECAST SERVICE")
    print("="*60)
    
    try:
        import pandas as pd
        from datetime import datetime, timedelta
        from backend.services.forecast_service import forecast_demand
        
        # Create sample sales history
        dates = pd.date_range(end=datetime.now(), periods=60, freq='D')
        quantities = [10, 12, 8, 15, 11, 9, 14, 16, 10, 13] * 6  # 60 days of data
        
        history = pd.DataFrame({
            'date': dates,
            'quantity': quantities[:60]
        })
        
        # Run forecast
        forecast_result = forecast_demand(history, periods=7)
        
        if forecast_result is not None and len(forecast_result) > 0:
            print(f"✅ Forecast generated: {len(forecast_result)} days predicted")
            val = forecast_result.iloc[0].get('predicted_demand', forecast_result.iloc[0].get('yhat'))
            print(f"   Sample forecast: Day 1 = {val:.1f} units")
            return True
        else:
            print("❌ Forecast returned empty result")
            return False
            
    except Exception as e:
        print(f"❌ Forecast service error: {e}")
        return False


def test_inventory_optimization():
    """Test inventory optimization calculations"""
    print("\n" + "="*60)
    print("3. TESTING INVENTORY OPTIMIZATION")
    print("="*60)
    
    try:
        from datetime import datetime, timedelta
        from backend.services.inventory_optimization import (
            calculate_reorder_point,
            calculate_expiry_risk_score,
            calculate_economic_order_quantity
        )
        
        # Test reorder point calculation
        reorder = calculate_reorder_point(
            avg_daily_demand=10.0,
            lead_time_days=7,
            safety_stock=20.0
        )
        rop_val = reorder['reorder_point'] if isinstance(reorder, dict) else reorder
        print(f"✅ Reorder point calculated: {rop_val:.1f} units")
        
        # Test EOQ calculation
        eoq = calculate_economic_order_quantity(
            annual_demand=3650.0,  # 10 units/day
            ordering_cost=50.0,
            holding_cost_per_unit=2.0
        )
        eoq_val = eoq['eoq'] if isinstance(eoq, dict) else eoq
        print(f"✅ EOQ calculated: {eoq_val:.1f} units")
        
        # Test expiry risk score
        expiry_date = datetime.now() + timedelta(days=10)
        risk_result = calculate_expiry_risk_score(
            expiry_date=expiry_date,
            current_quantity=100,
            avg_daily_demand=5.0
        )
        print(f"✅ Expiry risk score: {risk_result['risk_score']} ({risk_result['risk_level']})")
        
        return True
        
    except Exception as e:
        print(f"❌ Inventory optimization error: {e}")
        return False


def test_email_service():
    """Test email template generation (not actual sending)"""
    print("\n" + "="*60)
    print("4. TESTING EMAIL SERVICE")
    print("="*60)
    
    try:
        from backend.services.email_service import (
            create_inventory_alert_email,
            get_email_preview_html
        )
        
        # Sample alerts
        test_alerts = [
            {
                'alert_type': 'expiry_risk',
                'severity': 'critical',
                'sku': 'TEST-001',
                'item_name': 'Test Product A',
                'message': 'Product expires in 5 days',
                'current_quantity': 50,
                'days_to_expiry': 5,
                'recommended_action': 'Run clearance sale'
            },
            {
                'alert_type': 'low_stock',
                'severity': 'high',
                'sku': 'TEST-002',
                'item_name': 'Test Product B',
                'message': 'Stock level (8) below reorder point (15)',
                'current_quantity': 8,
                'reorder_level': 15,
                'recommended_action': 'Create purchase order'
            }
        ]
        
        # Test email creation
        email_data = create_inventory_alert_email(test_alerts, "test@example.com")
        
        if email_data and 'subject' in email_data and 'html_body' in email_data:
            print(f"✅ Email template generated")
            print(f"   Subject: {email_data['subject'][:50]}...")
            print(f"   HTML length: {len(email_data['html_body'])} characters")
            
            # Verify HTML contains key elements
            html = email_data['html_body']
            checks = [
                ('Header' if 'Inventory Alert Report' in html else None),
                ('Expiry section' if 'expiry' in html.lower() else None),
                ('Severity badges' if 'critical' in html.lower() else None),
            ]
            valid_checks = [c for c in checks if c]
            print(f"   Template elements found: {', '.join(valid_checks)}")
            
            return True
        else:
            print("❌ Email template generation failed")
            return False
            
    except Exception as e:
        print(f"❌ Email service error: {e}")
        return False


def test_api_routes():
    """Verify all API routes are registered"""
    print("\n" + "="*60)
    print("5. TESTING API ROUTE REGISTRATION")
    print("="*60)
    
    try:
        from backend.main import app
        
        # Get all routes
        routes = [route.path for route in app.routes]
        
        required_routes = [
            '/health',
            '/api/inventory',
            '/api/alerts',
            '/api/forecast/{sku}',
            '/api/email/settings',
            '/api/email/send-alerts',
            '/api/email/preview',
            '/api/run-analysis-sync',
            '/api/purchase-orders/suggestions'
        ]
        
        found = 0
        missing = []
        for route in required_routes:
            if route in routes:
                found += 1
                print(f"✅ {route}")
            else:
                missing.append(route)
                print(f"❌ {route} - MISSING")
        
        print(f"\n   Found {found}/{len(required_routes)} required routes")
        
        if missing:
            print(f"   Missing routes: {missing}")
            return False
        return True
        
    except Exception as e:
        print(f"❌ API routes error: {e}")
        return False


def main():
    print("\n" + "="*60)
    print("  INVENTORY FINANCE OPTIMIZER - SYSTEM TEST")
    print("="*60)
    
    results = {
        'imports': test_imports(),
        'forecast': test_forecast_service(),
        'optimization': test_inventory_optimization(),
        'email': test_email_service(),
        'api_routes': test_api_routes()
    }
    
    print("\n" + "="*60)
    print("  TEST SUMMARY")
    print("="*60)
    
    all_passed = True
    for test_name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"   {test_name.upper()}: {status}")
        if not passed:
            all_passed = False
    
    print("\n" + "="*60)
    if all_passed:
        print("  🎉 ALL TESTS PASSED! System is ready.")
    else:
        print("  ⚠️ SOME TESTS FAILED. Check errors above.")
    print("="*60 + "\n")
    
    return 0 if all_passed else 1


if __name__ == "__main__":
    sys.exit(main())
