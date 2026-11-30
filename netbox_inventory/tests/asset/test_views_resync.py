from django.test import override_settings
from django.urls import reverse

from core.models import ObjectChange
from dcim.models import Device, DeviceRole, DeviceType, Manufacturer, Site
from utilities.testing import TestCase

from ..settings import CONFIG_SYNC_ON
from netbox_inventory.models import Asset


class AssetResyncHardwareTestCase(TestCase):
    """Resync button: push an asset's asset tag + serial onto its attached device."""

    @classmethod
    def setUpTestData(cls):
        site = Site.objects.create(name='site1', slug='site1')
        manufacturer = Manufacturer.objects.create(name='manufacturer1', slug='manufacturer1')
        cls.device_type = DeviceType.objects.create(
            manufacturer=manufacturer, model='device_type1', slug='device_type1'
        )
        cls.other_device_type = DeviceType.objects.create(
            manufacturer=manufacturer, model='device_type2', slug='device_type2'
        )
        role = DeviceRole.objects.create(name='role1', slug='role1')
        cls.device = Device.objects.create(
            name='device1', site=site, device_type=cls.device_type, role=role, status='active',
            asset_tag='OLD-TAG', serial='OLD-SERIAL',
        )
        cls.other_device = Device.objects.create(
            name='device2', site=site, device_type=cls.device_type, role=role, status='active',
        )
        cls.asset = Asset.objects.create(
            asset_tag='W12345', serial='FOC123', status='used',
            device_type=cls.device_type, device=cls.device,
        )

    def setUp(self):
        super().setUp()
        self.url = reverse('plugins:netbox_inventory:asset_resync_hardware', kwargs={'pk': self.asset.pk})
        self.detail_url = self.asset.get_absolute_url()

    def _device(self):
        return Device.objects.get(pk=self.device.pk)

    # ── model property ──────────────────────────────────────────────────────

    def test_mismatches_listed(self):
        labels = [m['label'] for m in Asset.objects.get(pk=self.asset.pk).hardware_identifier_mismatches]
        self.assertEqual(labels, ['Asset Tag', 'Serial Number'])

    def test_no_mismatch_when_in_sync_or_unattached(self):
        Device.objects.filter(pk=self.device.pk).update(asset_tag='W12345', serial='FOC123')
        self.assertEqual(Asset.objects.get(pk=self.asset.pk).hardware_identifier_mismatches, [])
        unattached = Asset.objects.create(asset_tag='W99', device_type=self.device_type, status='stored')
        self.assertEqual(unattached.hardware_identifier_mismatches, [])

    def test_blank_values_match(self):
        Device.objects.filter(pk=self.device.pk).update(asset_tag=None, serial='')
        Asset.objects.filter(pk=self.asset.pk).update(asset_tag=None, serial=None)
        self.assertEqual(Asset.objects.get(pk=self.asset.pk).hardware_identifier_mismatches, [])

    # ── resync view ─────────────────────────────────────────────────────────

    def test_resync_updates_device_and_logs_change(self):
        self.add_permissions('netbox_inventory.view_asset', 'dcim.change_device')
        response = self.client.post(self.url)
        self.assertRedirects(response, self.detail_url, fetch_redirect_response=False)
        device = self._device()
        self.assertEqual(device.asset_tag, 'W12345')
        self.assertEqual(device.serial, 'FOC123')
        self.assertTrue(
            ObjectChange.objects.filter(changed_object_id=device.pk, object_repr=str(device)).exists()
        )

    def test_resync_never_changes_device_type(self):
        Asset.objects.filter(pk=self.asset.pk).update(device_type=self.other_device_type)
        self.add_permissions('netbox_inventory.view_asset', 'dcim.change_device')
        self.client.post(self.url)
        device = self._device()
        self.assertEqual(device.device_type, self.device_type)
        self.assertEqual(device.asset_tag, 'W12345')

    @override_settings(PLUGINS_CONFIG=CONFIG_SYNC_ON)
    def test_resync_with_sync_setting_on(self):
        # with sync on, the pre_save guard blocks hand edits of device tag/serial;
        # resync must still get through because it makes them equal to the asset
        self.add_permissions('netbox_inventory.view_asset', 'dcim.change_device')
        self.client.post(self.url)
        self.assertEqual(self._device().asset_tag, 'W12345')

    def test_resync_blocked_when_tag_used_by_other_device(self):
        Device.objects.filter(pk=self.other_device.pk).update(asset_tag='W12345')
        self.add_permissions('netbox_inventory.view_asset', 'dcim.change_device')
        self.client.post(self.url)
        device = self._device()
        self.assertEqual(device.asset_tag, 'OLD-TAG')
        self.assertEqual(device.serial, 'OLD-SERIAL')  # all-or-nothing

    def test_resync_requires_change_device_permission(self):
        self.add_permissions('netbox_inventory.view_asset')
        self.client.post(self.url)
        self.assertEqual(self._device().asset_tag, 'OLD-TAG')

    def test_resync_requires_view_asset_permission(self):
        self.add_permissions('dcim.change_device')
        response = self.client.post(self.url)
        self.assertEqual(response.status_code, 404)
        self.assertEqual(self._device().asset_tag, 'OLD-TAG')

    def test_get_not_allowed(self):
        self.add_permissions('netbox_inventory.view_asset', 'dcim.change_device')
        self.assertEqual(self.client.get(self.url).status_code, 405)
        self.assertEqual(self._device().asset_tag, 'OLD-TAG')

    # ── asset page ──────────────────────────────────────────────────────────

    def test_detail_page_shows_button_when_out_of_sync(self):
        self.add_permissions('netbox_inventory.view_asset', 'dcim.change_device', 'dcim.view_device')
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Out of Sync')
        self.assertContains(response, self.url)

    def test_detail_page_hides_button_without_change_permission(self):
        self.add_permissions('netbox_inventory.view_asset', 'dcim.view_device')
        response = self.client.get(self.detail_url)
        self.assertContains(response, 'Out of Sync')
        self.assertNotContains(response, self.url)

    def test_detail_page_no_card_when_in_sync(self):
        Device.objects.filter(pk=self.device.pk).update(asset_tag='W12345', serial='FOC123')
        self.add_permissions('netbox_inventory.view_asset', 'dcim.change_device', 'dcim.view_device')
        response = self.client.get(self.detail_url)
        self.assertEqual(response.status_code, 200)
        self.assertNotContains(response, 'Out of Sync')
