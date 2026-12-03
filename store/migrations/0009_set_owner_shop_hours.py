from __future__ import annotations

from datetime import time

from django.apps.registry import Apps
from django.db import migrations
from django.db.backends.base.schema import BaseDatabaseSchemaEditor

# Owner, 4 Dec 2026: the Aura Square shop opens every day 10:30 am to 9 pm.
OPENS_AT = time(10, 30)
CLOSES_AT = time(21, 0)


def set_hours(apps: Apps, schema_editor: BaseDatabaseSchemaEditor) -> None:
    """Fills the hours on the existing settings row only, and only if nobody
    has set them yet, so re-running never overwrites a merchant's edit. A
    fresh database (no row yet) is left alone: hours stay unpublished until
    the merchant enters them."""
    store_settings = apps.get_model("store", "StoreSettings")
    store_settings.objects.filter(pk=1, opens_at__isnull=True, closes_at__isnull=True).update(
        opens_at=OPENS_AT, closes_at=CLOSES_AT
    )


class Migration(migrations.Migration):
    dependencies = [("store", "0008_shop_hours_and_delivery_days")]

    operations = [migrations.RunPython(set_hours, migrations.RunPython.noop)]
