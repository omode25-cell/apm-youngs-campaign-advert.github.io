"""Staging-only API load profile. Creates registration rows; use a disposable DB."""
import os, uuid
from locust import HttpUser, between, task
RUN_ID=os.getenv("LOAD_TEST_RUN_ID",uuid.uuid4().hex[:10])
class CommunityHubUser(HttpUser):
    wait_time=between(1,4)
    @task(8)
    def check_service(self):
        self.client.get("/api/v1/status",name="GET /api/v1/status")
    @task(2)
    def submit_test_registration(self):
        serial=uuid.uuid4().hex
        payload={"name":f"Staging Load User {serial[:10]}","email":f"load-{RUN_ID}-{serial}@example.invalid","lga":"Staging test","interest":"Community learning and volunteering","message":"Automated staging capacity test; safe to delete.","consent":True,"privacy_notice_version":"load-test","website":""}
        with self.client.post("/api/v1/participants",json=payload,name="POST /api/v1/participants",catch_response=True) as response:
            if response.status_code != 201: response.failure(f"HTTP {response.status_code}")
            else:
                try:
                    if response.json().get("accepted") is True: response.success()
                    else: response.failure("API did not confirm acceptance")
                except Exception: response.failure("Invalid JSON response")
