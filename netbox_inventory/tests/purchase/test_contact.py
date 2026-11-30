from django.urls import reverse

from tenancy.models import Contact, ContactGroup
from utilities.testing import APITestCase, TestCase

from netbox_inventory.filtersets import PurchaseFilterSet
from netbox_inventory.models import Purchase, Supplier


class PurchaseContactTestCase(TestCase):
    """Purchase.contact: filtering, detail page and API."""

    @classmethod
    def setUpTestData(cls):
        supplier = Supplier.objects.create(name='Supplier 1', slug='supplier1')
        cls.group = ContactGroup.objects.create(name='Procurement', slug='procurement')
        cls.contact1 = Contact.objects.create(name='Contact 1', email='contact1@example.com')
        cls.contact1.groups.add(cls.group)
        cls.contact2 = Contact.objects.create(name='Contact 2')
        cls.p1 = Purchase.objects.create(name='P1', supplier=supplier, status='open', contact=cls.contact1)
        cls.p2 = Purchase.objects.create(name='P2', supplier=supplier, status='open', contact=cls.contact2)
        cls.p3 = Purchase.objects.create(name='P3', supplier=supplier, status='open')

    def _filter(self, **params):
        return set(PurchaseFilterSet(params, Purchase.objects.all()).qs.values_list('name', flat=True))

    def test_filter_by_contact(self):
        self.assertEqual(self._filter(contact_id=[self.contact1.pk]), {'P1'})
        self.assertEqual(self._filter(contact_id=[self.contact1.pk, self.contact2.pk]), {'P1', 'P2'})

    def test_filter_no_contact(self):
        self.assertEqual(self._filter(contact_id=['null']), {'P3'})

    def test_filter_by_contact_group(self):
        self.assertEqual(self._filter(contact_group_id=[self.group.pk]), {'P1'})

    def test_detail_page_shows_contact_and_email(self):
        self.add_permissions('netbox_inventory.view_purchase')
        response = self.client.get(self.p1.get_absolute_url())
        self.assertEqual(response.status_code, 200)
        self.assertContains(response, 'Contact 1')
        self.assertContains(response, 'mailto:contact1@example.com')

    def test_detail_page_without_contact(self):
        self.add_permissions('netbox_inventory.view_purchase')
        self.assertEqual(self.client.get(self.p3.get_absolute_url()).status_code, 200)


class PurchaseContactAPITestCase(APITestCase):

    def test_api_exposes_and_sets_contact(self):
        supplier = Supplier.objects.create(name='Supplier 1', slug='supplier1')
        contact = Contact.objects.create(name='Contact 1')
        purchase = Purchase.objects.create(name='P1', supplier=supplier, status='open')
        self.add_permissions('netbox_inventory.view_purchase', 'netbox_inventory.change_purchase')
        url = reverse('plugins-api:netbox_inventory-api:purchase-detail', kwargs={'pk': purchase.pk})

        response = self.client.patch(url, {'contact': contact.pk}, format='json', **self.header)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertEqual(response.data['contact']['id'], contact.pk)
        purchase.refresh_from_db()
        self.assertEqual(purchase.contact, contact)

        response = self.client.patch(url, {'contact': None}, format='json', **self.header)
        self.assertEqual(response.status_code, 200, response.content)
        self.assertIsNone(response.data['contact'])
