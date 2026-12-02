import django_tables2 as tables
from django.utils.translation import gettext_lazy as _

from netbox.tables import NetBoxTable, PrimaryModelTable, columns
from tenancy.tables import ContactsColumnMixin

from ..models import *

__all__ = (
    'SupplierTable',
    'PurchaseTable',
    'OrderTable',
)


class SupplierTable(ContactsColumnMixin, PrimaryModelTable):
    name = tables.Column(
        linkify=True,
    )
    purchase_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_inventory:purchase_list',
        url_params={'supplier_id': 'pk'},
        verbose_name='Purchases',
    )
    order_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_inventory:order_list',
        url_params={'supplier_id': 'pk'},
        verbose_name='Orders',
    )
    asset_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_inventory:asset_list',
        url_params={'supplier_id': 'pk'},
        verbose_name='Assets',
    )
    tags = columns.TagColumn()

    class Meta(NetBoxTable.Meta):
        model = Supplier
        fields = (
            'pk',
            'id',
            'name',
            'slug',
            'description',
            'comments',
            'contacts',
            'purchase_count',
            'order_count',
            'asset_count',
            'tags',
            'created',
            'last_updated',
            'actions',
        )
        default_columns = (
            'name',
            'asset_count',
        )


class PurchaseTable(PrimaryModelTable):
    supplier = tables.Column(
        linkify=True,
    )
    name = tables.Column(
        linkify=True,
    )
    status = columns.ChoiceFieldColumn()
    contact = tables.Column(
        linkify=True,
    )
    order_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_inventory:order_list',
        url_params={'purchase_id': 'pk'},
        verbose_name='Orders',
    )
    asset_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_inventory:asset_list',
        url_params={'purchase_id': 'pk'},
        verbose_name='Assets',
    )
    contract_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_inventory:contract_list',
        url_params={'purchase_id': 'pk'},
        verbose_name='Contracts',
    )
    tags = columns.TagColumn()

    class Meta(NetBoxTable.Meta):
        model = Purchase
        fields = (
            'pk',
            'id',
            'name',
            'supplier',
            'status',
            'date',
            'contact',
            'description',
            'comments',
            'order_count',
            'asset_count',
            'contract_count',
            'tags',
            'created',
            'last_updated',
            'actions',
        )
        default_columns = (
            'name',
            'supplier',
            'date',
            'asset_count',
        )


class OrderTable(PrimaryModelTable):
    name = tables.Column(
        linkify=True,
        verbose_name='Order ID',
    )
    purchase = tables.Column(
        linkify=True,
    )
    manufacturer = tables.Column(
        linkify=True,
    )
    asset_count = columns.LinkedCountColumn(
        viewname='plugins:netbox_inventory:asset_list',
        url_params={'order_id': 'pk'},
        verbose_name='Assets',
    )
    tags = columns.TagColumn()

    class Meta(NetBoxTable.Meta):
        model = Order
        fields = (
            'pk',
            'id',
            'name',
            'purchase',
            'supplier',
            'purchase_date',
            'description',
            'comments',
            'asset_count',
            'tags',
            'created',
            'last_updated',
            'actions',
        )
        default_columns = (
            'name',
            'manufacturer',
            'description',
            'asset_count',
        )
