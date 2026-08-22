import uuid

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from accounts.models import StaffProfile
from sites.models import Site
from clients.models import Client
from services.models import ServiceLog


class BulkSyncTests(APITestCase):
    """
    Verifies the offline-sync guarantee: submitting the same batch
    twice (simulating a phone that retried after a dropped connection)
    never creates duplicate records.
    """

    def setUp(self):
        self.site = Site.objects.create(name="Site A")
        self.worker_user = User.objects.create_user(username="worker", password="pw12345!")
        StaffProfile.objects.create(user=self.worker_user, role=StaffProfile.ROLE_WORKER, site=self.site)
        self.client_obj = Client.objects.create(pseudonymous_id="A-001", site=self.site)

        resp = self.client.post(reverse("token_obtain_pair"), {"username": "worker", "password": "pw12345!"})
        self.token = resp.data["access"]

        self.uuid_1 = str(uuid.uuid4())
        self.uuid_2 = str(uuid.uuid4())
        self.batch = [
            {"client": self.client_obj.id, "service_type": ServiceLog.NEEDLE, "client_uuid": self.uuid_1},
            {"client": self.client_obj.id, "service_type": ServiceLog.OST, "client_uuid": self.uuid_2},
        ]

    def _sync(self, batch):
        return self.client.post(
            "/api/service-logs/sync/", data=batch, format="json",
            HTTP_AUTHORIZATION=f"Bearer {self.token}",
        )

    def test_sync_creates_records(self):
        resp = self._sync(self.batch)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["summary"]["created"], 2)
        self.assertEqual(ServiceLog.objects.count(), 2)

    def test_resyncing_same_batch_is_idempotent(self):
        self._sync(self.batch)
        # simulate the phone retrying the exact same batch after a dropped connection
        resp = self._sync(self.batch)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["summary"]["created"], 0)
        self.assertEqual(resp.data["summary"]["already_synced"], 2)
        # still only 2 rows in the DB -- no duplicates
        self.assertEqual(ServiceLog.objects.count(), 2)

    def test_partial_batch_failure_does_not_block_valid_records(self):
        bad_batch = self.batch + [{"client": 9999, "service_type": ServiceLog.NEEDLE, "client_uuid": str(uuid.uuid4())}]
        resp = self._sync(bad_batch)
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        self.assertEqual(resp.data["summary"]["created"], 2)
        self.assertEqual(resp.data["summary"]["errors"], 1)
