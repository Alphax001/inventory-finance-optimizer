#!/usr/bin/env python
"""Test script for FastAPI endpoints"""

import sys
import time

if hasattr(sys.stdout, 'reconfigure'):
    sys.stdout.reconfigure(encoding='utf-8')

try:
    import requests
except ImportError:
    print("ERROR: requests library not found. Installing...")
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests"])
    import requests

def test_endpoints():
    """Test all API endpoints"""
    base_url = "http://127.0.0.1:8000"
    
    endpoints = [
        ("GET", "/health"),
        ("GET", "/api/alerts"),
        ("GET", "/api/inventory"),
        ("GET", "/api/email/settings"),
        ("GET", "/api/email/preview"),
    ]
    
    print("\n" + "="*60)
    print("TESTING FASTAPI BACKEND ENDPOINTS")
    print("="*60)
    
    # First check if server is reachable
    try:
        response = requests.head(base_url, timeout=2)
        print(f"\n✓ Server is responding at {base_url}")
    except requests.exceptions.ConnectionError:
        print(f"\n✗ CRITICAL: Server is NOT running at {base_url}")
        print("  Please start the backend server first with: uvicorn backend.main:app --host 127.0.0.1 --port 8000")
        return False
    except Exception as e:
        print(f"\n✗ Error connecting to server: {e}")
        return False
    
    print("\nTesting individual endpoints:\n")
    
    results = []
    for method, endpoint in endpoints:
        url = f"{base_url}{endpoint}"
        try:
            if method == "GET":
                response = requests.get(url, timeout=5)
            else:
                response = requests.request(method, url, timeout=5)
            
            status = response.status_code
            success = 200 <= status < 300
            
            symbol = "✓" if success else "✗"
            results.append((endpoint, success))
            
            print(f"{symbol} {method:6} {endpoint:30} → Status {status}")
            
            # Show first 100 chars of response for debugging
            if response.text and len(response.text) > 0:
                preview = response.text[:100].replace('\n', ' ')
                print(f"    Response preview: {preview}...")
        
        except requests.exceptions.Timeout:
            print(f"✗ {method:6} {endpoint:30} → TIMEOUT (>5s)")
            results.append((endpoint, False))
        except requests.exceptions.ConnectionError as e:
            print(f"✗ {method:6} {endpoint:30} → CONNECTION ERROR")
            results.append((endpoint, False))
        except Exception as e:
            print(f"✗ {method:6} {endpoint:30} → ERROR: {str(e)[:50]}")
            results.append((endpoint, False))
    
    # Summary
    print("\n" + "="*60)
    passed = sum(1 for _, success in results if success)
    total = len(results)
    print(f"SUMMARY: {passed}/{total} endpoints working")
    
    if passed == total:
        print("✓ All endpoints are operational!")
    else:
        print("✗ Some endpoints failed. See details above.")
    print("="*60 + "\n")
    
    return passed == total

if __name__ == "__main__":
    success = test_endpoints()
    sys.exit(0 if success else 1)
