"""
Live end-to-end integration verification script for QueueFlow
Tests HTTP endpoints on the live running server at http://127.0.0.1:5000
"""

import requests
import json
import sys

BASE_URL = "http://127.0.0.1:5000"

def test_endpoints():
    session = requests.Session()
    print("🧪 Starting live end-to-end integration tests...\n")

    # 1. Test Homepage
    r = session.get(f"{BASE_URL}/")
    assert r.status_code == 200, f"Homepage failed with {r.status_code}"
    print("  ✅ GET / (Landing Page) -> 200 OK")

    # 2. Test Customer Portal
    r = session.get(f"{BASE_URL}/customer")
    assert r.status_code == 200, f"Customer portal failed with {r.status_code}"
    print("  ✅ GET /customer (Customer Portal) -> 200 OK")

    # 3. Test Public Display Screen
    r = session.get(f"{BASE_URL}/display")
    assert r.status_code == 200, f"Public display failed with {r.status_code}"
    print("  ✅ GET /display (Public TV Screen) -> 200 OK")

    # 4. Test Categories API
    r = session.get(f"{BASE_URL}/api/customer/categories")
    assert r.status_code == 200, f"Categories API failed with {r.status_code}"
    categories = r.json().get("categories", [])
    assert len(categories) > 0, "No categories returned"
    cat_id = categories[0]["id"]
    print(f"  ✅ GET /api/customer/categories -> {len(categories)} categories loaded")

    # 5. Customer Generates Token
    customer_payload = {
        "name": "Live Test Customer",
        "category_id": cat_id,
        "phone": "9998887776"
    }
    r = session.post(f"{BASE_URL}/api/customer/generate", json=customer_payload)
    assert r.status_code == 201, f"Token generation failed: {r.text}"
    token_data = r.json().get("token", {})
    token_number = token_data.get("token_number")
    token_id = token_data.get("id")
    print(f"  ✅ POST /api/customer/generate -> Token {token_number} issued for '{customer_payload['name']}'")

    # 6. Customer Checks Token Status
    r = session.get(f"{BASE_URL}/api/customer/status/{token_number}")
    assert r.status_code == 200, f"Status check failed: {r.text}"
    status_data = r.json()
    assert status_data["token"]["token_number"] == token_number
    print(f"  ✅ GET /api/customer/status/{token_number} -> Position: {status_data['token']['position']}, Status: {status_data['token']['status']}")

    # 7. Customer Printable Token Slip
    r = session.get(f"{BASE_URL}/customer/token/{token_number}")
    assert r.status_code == 200, f"Token slip view failed: {r.status_code}"
    print(f"  ✅ GET /customer/token/{token_number} -> Printable Slip View 200 OK")

    # 8. Admin Login
    login_payload = {"username": "admin", "password": "admin123"}
    r = session.post(f"{BASE_URL}/admin/login", json=login_payload)
    assert r.status_code == 200 and r.json().get("success"), f"Admin login failed: {r.text}"
    print("  ✅ POST /admin/login -> Successfully authenticated as 'admin'")

    # 9. Admin Dashboard Access
    r = session.get(f"{BASE_URL}/admin")
    assert r.status_code == 200, f"Admin dashboard failed: {r.status_code}"
    print("  ✅ GET /admin -> Dashboard loaded successfully")

    # 10. Admin Stats API
    r = session.get(f"{BASE_URL}/api/admin/stats")
    assert r.status_code == 200, f"Admin stats failed: {r.status_code}"
    stats = r.json().get("stats", {})
    print(f"  ✅ GET /api/admin/stats -> Total: {stats.get('total_generated')}, Waiting: {stats.get('currently_waiting')}, Serving: {stats.get('currently_serving')}")

    # 11. Admin Calls Next Token
    r = session.post(f"{BASE_URL}/api/queue/call-next", json={"token_id": token_id})
    assert r.status_code == 200, f"Call next failed: {r.text}"
    call_res = r.json()
    print(f"  ✅ POST /api/queue/call-next -> {call_res.get('message')}")

    # 12. Check Public Display Live Data
    r = session.get(f"{BASE_URL}/api/queue/public-display")
    assert r.status_code == 200, f"Public display API failed: {r.text}"
    display_data = r.json().get("data", {})
    assert display_data["current_serving"]["token_number"] == token_number
    print(f"  ✅ GET /api/queue/public-display -> Live TV Hero Serving Token: {display_data['current_serving']['token_number']}")

    # 13. Admin Recalls Token
    r = session.post(f"{BASE_URL}/api/queue/recall", json={"token_id": token_id})
    assert r.status_code == 200, f"Recall failed: {r.text}"
    print(f"  ✅ POST /api/queue/recall -> Re-announcement & chime triggered")

    # 14. Admin Completes Token
    r = session.post(f"{BASE_URL}/api/queue/complete", json={"token_id": token_id})
    assert r.status_code == 200, f"Complete failed: {r.text}"
    print(f"  ✅ POST /api/queue/complete -> Service completed for {token_number}")

    # 15. Check Audit Trail History
    r = session.get(f"{BASE_URL}/api/admin/token/{token_id}/history")
    assert r.status_code == 200, f"History audit failed: {r.text}"
    history_logs = r.json().get("history", [])
    actions = [h["action"] for h in history_logs]
    print(f"  ✅ GET /api/admin/token/{token_id}/history -> Complete audit trail: {' -> '.join(actions)}")

    print("\n🎉 ALL LIVE END-TO-END INTEGRATION TESTS PASSED PERFECTLY!\n")

if __name__ == "__main__":
    test_endpoints()

