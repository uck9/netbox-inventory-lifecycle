from datetime import date

from django.test import TestCase

from netbox_inventory.models import Asset


class AssetCloneFieldsTestCase(TestCase):

    def test_clone_includes_vendor_ship_date_and_warranty_start(self):
        asset = Asset(pk=999999, vendor_ship_date=date(2026, 1, 10), warranty_start=date(2026, 1, 12))
        attrs = asset.clone()
        self.assertEqual(attrs['vendor_ship_date'], date(2026, 1, 10))
        self.assertEqual(attrs['warranty_start'], date(2026, 1, 12))
