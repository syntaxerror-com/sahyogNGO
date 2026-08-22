from datetime import date, timedelta

from django.contrib.auth.models import User
from django.core.management.base import BaseCommand

from accounts.models import StaffProfile
from sites.models import Site
from clients.models import Client
from screenings.models import Screening
from services.models import ServiceLog


class Command(BaseCommand):
    help = "Seeds a small set of demo data: sites, staff users, clients, screenings."

    def handle(self, *args, **options):
        site1, _ = Site.objects.get_or_create(
            name="Raghubir Nagar TI Site", site_type=Site.TI, area="Raghubir Nagar, West Delhi"
        )
        site2, _ = Site.objects.get_or_create(
            name="Shadipur OST Unit", site_type=Site.OST_SPOKE, area="Shadipur, West Delhi"
        )

        admin_user, created = User.objects.get_or_create(username="admin_demo", defaults={"is_staff": True})
        if created:
            admin_user.set_password("demopass123")
            admin_user.save()
        StaffProfile.objects.get_or_create(user=admin_user, defaults={"role": StaffProfile.ROLE_ADMIN})

        worker_user, created = User.objects.get_or_create(username="worker_demo")
        if created:
            worker_user.set_password("demopass123")
            worker_user.save()
        StaffProfile.objects.get_or_create(
            user=worker_user, defaults={"role": StaffProfile.ROLE_WORKER, "site": site1}
        )

        worker2_user, created = User.objects.get_or_create(username="worker2_demo")
        if created:
            worker2_user.set_password("demopass123")
            worker2_user.save()
        StaffProfile.objects.get_or_create(
            user=worker2_user, defaults={"role": StaffProfile.ROLE_WORKER, "site": site2}
        )

        c1, _ = Client.objects.get_or_create(pseudonymous_id="TI-DEL-0001", site=site1)
        c2, _ = Client.objects.get_or_create(pseudonymous_id="TI-DEL-0002", site=site1)
        c3, _ = Client.objects.get_or_create(pseudonymous_id="OST-DEL-0001", site=site2)

        # c1: screened 8 months ago -> overdue
        Screening.objects.get_or_create(
            client=c1, date=date.today() - timedelta(days=240),
            defaults={"result": Screening.NEGATIVE},
        )
        # c2: screened 1 month ago -> not due yet
        Screening.objects.get_or_create(
            client=c2, date=date.today() - timedelta(days=30),
            defaults={"result": Screening.NEGATIVE},
        )

        ServiceLog.objects.get_or_create(client=c1, service_type=ServiceLog.NEEDLE)
        ServiceLog.objects.get_or_create(client=c3, service_type=ServiceLog.OST)

        self.stdout.write(self.style.SUCCESS(
            "Seeded: 2 sites, 3 staff users (admin_demo/worker_demo/worker2_demo, "
            "pw=demopass123), 3 clients, 2 screenings, 2 service logs."
        ))
