"""20k-user staging profile. Use only with an approved disposable database."""
import os
import uuid
from locust import HttpUser, between, task

RUN_ID = os.getenv("LOAD_TEST_RUN_ID", uuid.uuid4().hex[:10])
SEND_FEEDBACK = os.getenv("LOAD_TEST_FEEDBACK", "0") == "1"


class CommunityHubUser(HttpUser):
    wait_time = between(5, 15)

    def on_start(self):
        serial = uuid.uuid4().hex
        self.serial = serial
        payload = {
            "name": f"Staging Load User {serial[:10]}",
            "email": f"load-{RUN_ID}-{serial}@example.invalid",
            "lga": "Staging test",
            "interest": "Community learning and volunteering",
            "message": "Automated staging capacity test; safe to delete.",
            "consent": True,
            "privacy_notice_version": "load-test",
            "website": "",
        }
        with self.client.post("/api/v1/participants", json=payload,
                              name="POST /api/v1/participants [one per virtual user]",
                              catch_response=True) as response:
            if response.status_code != 201:
                response.failure(f"HTTP {response.status_code}")
            else:
                try:
                    if response.json().get("accepted") is True:
                        response.success()
                    else:
                        response.failure("API did not confirm acceptance")
                except Exception:
                    response.failure("Invalid JSON response")

    @task(9)
    def check_service(self):
        with self.client.get("/api/v1/status", name="GET /api/v1/status",
                             catch_response=True) as response:
            if response.status_code == 200:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")

    @task(1)
    def submit_feedback_when_enabled(self):
        if not SEND_FEEDBACK:
            return
        payload = {"category": "load-test",
                   "message": f"Automated staging feedback {RUN_ID}-{self.serial}",
                   "consent": True, "website": ""}
        with self.client.post("/api/v1/feedback", json=payload,
                              name="POST /api/v1/feedback [optional]",
                              catch_response=True) as response:
            if response.status_code == 201:
                response.success()
            else:
                response.failure(f"HTTP {response.status_code}")
