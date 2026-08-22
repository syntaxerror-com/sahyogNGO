from datetime import date, timedelta

from django.contrib.auth.models import User
from django.urls import reverse
from rest_framework.test import APITestCase
from rest_framework import status

from accounts.models import StaffProfile
from sites.models import Site
from clients.models import Client
from screenings.models import Screening


class RoleScopingTests(APITestCase):
    """
    Verifies the core privacy/security guarantee of the whole app:
    a worker at Site A can never see Site B's clients, but an admin
    can see everyone.
    """

    def setUp(self):
        self.site_a = Site.objects.create(name="Site A")
        self.site_b = Site.objects.create(name="Site B")

        self.client_a = Client.objects.create(pseudonymous_id="A-001", site=self.site_a)
        self.client_b = Client.objects.create(pseudonymous_id="B-001", site=self.site_b)

        self.worker_user = User.objects.create_user(username="worker_a", password="pw12345!")
        StaffProfile.objects.create(user=self.worker_user, role=StaffProfile.ROLE_WORKER, site=self.site_a)

        self.admin_user = User.objects.create_user(username="admin", password="pw12345!")
        StaffProfile.objects.create(user=self.admin_user, role=StaffProfile.ROLE_ADMIN)

    def _login(self, username, password):
        resp = self.client.post(reverse("token_obtain_pair"), {"username": username, "password": password})
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        return resp.data["access"]

    def test_worker_only_sees_own_site_clients(self):
        token = self._login("worker_a", "pw12345!")
        resp = self.client.get("/api/clients/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        ids = [c["pseudonymous_id"] for c in resp.data["results"]]
        self.assertIn("A-001", ids)
        self.assertNotIn("B-001", ids)

    def test_admin_sees_all_clients(self):
        token = self._login("admin", "pw12345!")
        resp = self.client.get("/api/clients/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        ids = [c["pseudonymous_id"] for c in resp.data["results"]]
        self.assertIn("A-001", ids)
        self.assertIn("B-001", ids)

    def test_unauthenticated_request_rejected(self):
        resp = self.client.get("/api/clients/")
        self.assertEqual(resp.status_code, status.HTTP_401_UNAUTHORIZED)


class ScreeningDueTests(APITestCase):
    """Verifies the auto-flagging logic for overdue HIV screenings."""

    def setUp(self):
        self.site = Site.objects.create(name="Site A")
        self.admin_user = User.objects.create_user(username="admin", password="pw12345!")
        StaffProfile.objects.create(user=self.admin_user, role=StaffProfile.ROLE_ADMIN)

        self.overdue_client = Client.objects.create(pseudonymous_id="OVERDUE-1", site=self.site)
        Screening.objects.create(
            client=self.overdue_client, date=date.today() - timedelta(days=200), result=Screening.NEGATIVE
        )

        self.current_client = Client.objects.create(pseudonymous_id="CURRENT-1", site=self.site)
        Screening.objects.create(
            client=self.current_client, date=date.today() - timedelta(days=10), result=Screening.NEGATIVE
        )

    def test_next_due_date_auto_computed(self):
        s = Screening.objects.get(client=self.overdue_client)
        expected = s.date + timedelta(days=182)
        self.assertEqual(s.next_due_date, expected)

    def test_due_endpoint_flags_only_overdue_client(self):
        resp = self.client.post(reverse("token_obtain_pair"), {"username": "admin", "password": "pw12345!"})
        token = resp.data["access"]

        resp = self.client.get("/api/screenings/due/", HTTP_AUTHORIZATION=f"Bearer {token}")
        self.assertEqual(resp.status_code, status.HTTP_200_OK)
        ids = [s["client_pseudonymous_id"] for s in resp.data]
        self.assertIn("OVERDUE-1", ids)
        self.assertNotIn("CURRENT-1", ids)
