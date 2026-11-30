from django.test import TestCase

from dcim.models import Device, DeviceRole, DeviceType, Location, Manufacturer, Site

from netbox_inventory.forms.assign import AssetDeviceAssignForm
from netbox_inventory.models import Asset


class AssetDeviceAssignFormStorageLocationTestCase(TestCase):
    """
    Unassigning (detaching) an asset from a device: the storage location must
    belong to the site selected in the form.
    """

    @classmethod
    def setUpTestData(cls):
        cls.site1 = Site.objects.create(name='site1', slug='site1')
        cls.site2 = Site.objects.create(name='site2', slug='site2')
        cls.location1 = Location.objects.create(name='location1', slug='location1', site=cls.site1)
        cls.location2 = Location.objects.create(name='location2', slug='location2', site=cls.site2)
        manufacturer = Manufacturer.objects.create(name='manufacturer1', slug='manufacturer1')
        cls.device_type = DeviceType.objects.create(
            manufacturer=manufacturer, model='device_type1', slug='device_type1'
        )
        role = DeviceRole.objects.create(name='role1', slug='role1')
        cls.device = Device.objects.create(
            name='device1', site=cls.site1, device_type=cls.device_type, role=role, status='active'
        )
        cls.asset = Asset.objects.create(
            asset_tag='asset1', serial='serial1', status='used',
            device_type=cls.device_type, device=cls.device,
        )

    def _form(self, site, storage_location):
        return AssetDeviceAssignForm(
            instance=self.asset,
            data={
                'device_type': self.device_type.pk,
                'site': site.pk if site else '',
                'device': '',
                'storage_location': storage_location.pk if storage_location else '',
            },
        )

    def test_storage_location_dropdown_filtered_by_selected_site(self):
        field = AssetDeviceAssignForm().fields['storage_location']
        self.assertEqual(field.query_params, {'site_id': '$site'})

    def test_location_at_selected_site_is_valid(self):
        form = self._form(self.site1, self.location1)
        self.assertTrue(form.is_valid(), form.errors)

    def test_location_at_other_site_is_rejected(self):
        form = self._form(self.site1, self.location2)
        self.assertFalse(form.is_valid())
        self.assertIn('storage_location', form.errors)

    def test_storage_site_can_differ_from_device_site(self):
        # Detaching to storage at another site: pick that site, then its location.
        form = self._form(self.site2, self.location2)
        self.assertTrue(form.is_valid(), form.errors)

    def test_no_site_selected_accepts_any_location(self):
        form = self._form(None, self.location2)
        self.assertTrue(form.is_valid(), form.errors)
