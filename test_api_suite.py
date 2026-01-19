import requests
import time
import json

BASE_URL = "http://localhost:8000/api/v1"

def print_step(msg):
    print(f"\n{'='*50}")
    print(f"STEP: {msg}")
    print(f"{'='*50}")

def print_result(response, expected_status=[200, 201, 204]):
    if response.status_code in expected_status:
        print(f"✅ SUCCESS ({response.status_code})")
        if response.status_code != 204:
            try:
                print(json.dumps(response.json(), indent=2))
            except:
                print(response.text)
    else:
        print(f"❌ FAILED ({response.status_code})")
        print(response.text)
    return response

def main():
    # 1. Register Admin
    print_step("Registering Admin User")
    admin_data = {
        "email": f"admin_{int(time.time())}@example.com",
        "name": "Admin User",
        "password": "StrongPassword123",
        "role": "admin"
    }
    res = requests.post(f"{BASE_URL}/auth/register", json=admin_data)
    print_result(res)
    if res.status_code != 201: return

    # 2. Login Admin
    print_step("Logging in Admin")
    login_data = {
        "email": admin_data["email"],
        "password": admin_data["password"]
    }
    res = requests.post(f"{BASE_URL}/auth/login", json=login_data)
    print_result(res)
    if res.status_code != 200: return
    admin_token = res.json()["access_token"]
    admin_headers = {"Authorization": f"Bearer {admin_token}"}

    # 3. Register Regular User
    print_step("Registering Regular User")
    user_data = {
        "email": f"user_{int(time.time())}@example.com",
        "name": "Regular User",
        "password": "StrongPassword123",
        "role": "user"
    }
    res = requests.post(f"{BASE_URL}/auth/register", json=user_data)
    print_result(res)
    if res.status_code != 201: return

    # 4. Login Regular User
    print_step("Logging in Regular User")
    login_data_user = {
        "email": user_data["email"],
        "password": user_data["password"]
    }
    res = requests.post(f"{BASE_URL}/auth/login", json=login_data_user)
    print_result(res)
    if res.status_code != 200: return
    user_token = res.json()["access_token"]
    user_headers = {"Authorization": f"Bearer {user_token}"}

    # 5. Get Me (User)
    print_step("Get Current User Profile")
    res = requests.get(f"{BASE_URL}/auth/me", headers=user_headers)
    print_result(res)

    # 6. Create Task (User)
    print_step("Creating a Task (User)")
    task_data = {
        "title": "Complete Project API",
        "description": "Implement all endpoints and tests",
        "priority": "high",
        "status": "pending"
        # assignee_id defaults to null or we can set it
    }
    res = requests.post(f"{BASE_URL}/tasks/", json=task_data, headers=user_headers)
    print_result(res)
    if res.status_code != 201: return
    task_id = res.json()["id"]

    # 7. Get Tasks (User)
    print_step("Getting Tasks (User)")
    res = requests.get(f"{BASE_URL}/tasks/", headers=user_headers)
    print_result(res)

    # 8. Update Task (User)
    print_step("Updating Task (User)")
    update_data = {
        "status": "in_progress",
        "description": "Implementation in progress..."
    }
    res = requests.patch(f"{BASE_URL}/tasks/{task_id}", json=update_data, headers=user_headers)
    print_result(res)

    # 9. Get Stats (User)
    print_step("Getting Stats (User)")
    res = requests.get(f"{BASE_URL}/tasks/stats", headers=user_headers)
    print_result(res)

    # 10. Admin: Get All Users
    print_step("Admin: Get All Users")
    res = requests.get(f"{BASE_URL}/admin/users", headers=admin_headers)
    print_result(res)

    # 11. Delete Task (User)
    print_step("Deleting Task (User)")
    res = requests.delete(f"{BASE_URL}/tasks/{task_id}", headers=user_headers)
    print_result(res, expected_status=[204])

    # 12. Verify Deletion
    print_step("Verifying Deletion")
    res = requests.get(f"{BASE_URL}/tasks/{task_id}", headers=user_headers)
    if res.status_code == 404:
        print("✅ Task successfully deleted (404 Not Found)")
    else:
        print(f"❌ Task still exists ({res.status_code})")

if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"Test Execution Failed: {e}")
