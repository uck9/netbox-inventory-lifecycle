from datetime import date, timedelta
from unittest.mock import MagicMock

from django.core.exceptions import ValidationError
from django.urls import reverse

from utilities.testing import APITestCase, TestCase

from netbox_inventory.jobs import UpdateContractStatuses
from netbox_inventory.models import Contract, ContractVendor

TODAY = date.today()
PAST = TODAY - timedelta(days=30)
LONG_PAST = TODAY - timedelta(days=400)
FUTURE = TODAY + timedelta(days=30)
LONG_FUTURE = TODAY + timedelta(days=400)


def _contract(vendor, contract_id, status, start, end):
    return Contract(
        contract_id=contract_id, vendor=vendor, contract_type='other',
        description=contract_id, status=status, start_date=start, end_date=end,
    )


class ContractStatusValidationTestCase(TestCase):
    """Contract.clean() rejects a status the dates contradict."""

    @classmethod
    def setUpTestData(cls):
        cls.vendor = ContractVendor.objects.create(name='Vendor 1')

    def assertStatusError(self, contract, expected_label):
        with self.assertRaises(ValidationError) as cm:
            contract.full_clean()
        self.assertIn('status', cm.exception.message_dict)
        self.assertIn(f'"{expected_label}"', cm.exception.message_dict['status'][0])

    def test_new_active_with_future_start_rejected(self):
        self.assertStatusError(_contract(self.vendor, 'C1', 'active', FUTURE, LONG_FUTURE), 'Draft')

    def test_new_active_with_past_end_rejected(self):
        self.assertStatusError(_contract(self.vendor, 'C1', 'active', LONG_PAST, PAST), 'Expired')

    def test_new_draft_with_current_dates_rejected(self):
        self.assertStatusError(_contract(self.vendor, 'C1', 'draft', PAST, FUTURE), 'Active')

    def test_matching_status_accepted(self):
        _contract(self.vendor, 'C1', 'draft', FUTURE, LONG_FUTURE).full_clean()
        _contract(self.vendor, 'C2', 'active', PAST, FUTURE).full_clean()
        _contract(self.vendor, 'C3', 'expired', LONG_PAST, PAST).full_clean()

    def test_manual_statuses_ignore_dates(self):
        _contract(self.vendor, 'C1', 'cancelled', FUTURE, LONG_FUTURE).full_clean()
        _contract(self.vendor, 'C2', 'renewed', LONG_PAST, PAST).full_clean()

    def test_no_dates_allows_any_status(self):
        _contract(self.vendor, 'C1', 'active', None, None).full_clean()
        _contract(self.vendor, 'C2', 'draft', PAST, None).full_clean()

    def test_existing_draft_cannot_be_set_active(self):
        c = _contract(self.vendor, 'C1', 'draft', FUTURE, LONG_FUTURE)
        c.save()
        c.status = 'active'
        self.assertStatusError(c, 'Draft')

    def test_stale_unchanged_status_does_not_block_edit(self):
        c = _contract(self.vendor, 'C1', 'active', PAST, FUTURE)
        c.save()
        # Dates have since moved on; status not yet rolled over.
        Contract.objects.filter(pk=c.pk).update(start_date=LONG_PAST, end_date=PAST)
        c.refresh_from_db()
        c.description = 'edited'
        c.full_clean()
        c.save()
        c.refresh_from_db()
        self.assertEqual(c.status, 'expired')


class ContractStatusViewTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        vendor = ContractVendor.objects.create(name='Vendor 1')
        cls.contract = _contract(vendor, 'C1', 'draft', FUTURE, LONG_FUTURE)
        cls.contract.save()

    def test_edit_form_shows_error_and_keeps_status(self):
        self.add_permissions('netbox_inventory.change_contract')
        c = self.contract
        response = self.client.post(reverse('plugins:netbox_inventory:contract_edit', args=[c.pk]), {
            'vendor': c.vendor_id, 'contract_id': c.contract_id, 'description': c.description,
            'contract_type': c.contract_type, 'status': 'active',
            'start_date': c.start_date.isoformat(), 'end_date': c.end_date.isoformat(),
        })
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'is in the future')
        c.refresh_from_db()
        self.assertEqual(c.status, 'draft')


class ContractStatusAPITestCase(APITestCase):

    @classmethod
    def setUpTestData(cls):
        vendor = ContractVendor.objects.create(name='Vendor 1')
        cls.contract = _contract(vendor, 'C1', 'draft', FUTURE, LONG_FUTURE)
        cls.contract.save()

    def test_patch_conflicting_status_rejected(self):
        self.add_permissions('netbox_inventory.change_contract')
        url = reverse('plugins-api:netbox_inventory-api:contract-detail', args=[self.contract.pk])
        response = self.client.patch(url, {'status': 'active'}, format='json', **self.header)
        self.assertEqual(response.status_code, 400)
        self.assertIn('status', response.data)


class UpdateContractStatusesJobTestCase(TestCase):

    @classmethod
    def setUpTestData(cls):
        vendor = ContractVendor.objects.create(name='Vendor 1')
        for cid, status, start, end in (
            ('starting', 'draft', PAST, FUTURE),          # -> active
            ('ending', 'active', LONG_PAST, PAST),        # -> expired
            ('current', 'active', PAST, FUTURE),          # unchanged
            ('cancelled', 'cancelled', LONG_PAST, PAST),  # manual, unchanged
            ('nodates', 'draft', None, None),             # unchanged
        ):
            _contract(vendor, cid, status, start, end).save()
            # Store the stale status directly, bypassing the pre_save correction.
            Contract.objects.filter(contract_id=cid).update(status=status)

    def test_job_rolls_statuses_forward(self):
        UpdateContractStatuses(MagicMock()).run()
        statuses = dict(Contract.objects.values_list('contract_id', 'status'))
        self.assertEqual(statuses, {
            'starting': 'active',
            'ending': 'expired',
            'current': 'active',
            'cancelled': 'cancelled',
            'nodates': 'draft',
        })
