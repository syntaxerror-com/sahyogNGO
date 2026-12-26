import uuid

from django.contrib.auth.models import User
from rest_framework.test import APITestCase

from accounts.models import StaffProfile
from clients.models import Client
from sites.models import Site


class CrossSiteWriteTests(APITestCase):
    def test_worker_cannot_write_to_another_site(self):
        own = Site.objects.create(name="a", site_type=Site.TI, area="x")
        other = Site.objects.create(name="b", site_type=Site.TI, area="y")
        user = User.objects.create_user("w", password="p")
        StaffProfile.objects.create(user=user, role=StaffProfile.ROLE_WORKER, site=own)
        client = Client.objects.create(pseudonymous_id="B1", site=other)
        self.client.force_authenticate(user)

        requests = {
            "/api/clients/": {"pseudonymous_id": "Z", "site": other.id},
            "/api/screenings/": {"client": client.id, "date": "2026-01-01",
                                 "result": "negative", "client_uuid": str(uuid.uuid4())},
            "/api/service-logs/": {"client": client.id, "service_type": "needle",
                                   "client_uuid": str(uuid.uuid4())},
        }
        for url, body in requests.items():
            with self.subTest(url=url):
                response = self.client.post(url, body, format="json")
                self.assertEqual(response.status_code, 400)
