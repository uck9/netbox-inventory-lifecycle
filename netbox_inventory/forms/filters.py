from django import forms
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.utils.translation import gettext as _

from core.models import ObjectType
from dcim.models import (
    Device,
    DeviceRole,
    DeviceType,
    InventoryItemRole,
    Location,
    Manufacturer,
    ModuleType,
    Rack,
    RackRole,
    RackType,
    Site,
)
from netbox.forms import NetBoxModelFilterSetForm, PrimaryModelFilterSetForm
from tenancy.forms import ContactModelFilterForm
from tenancy.models import Contact, ContactGroup, Tenant
from utilities.forms import BOOLEAN_WITH_BLANK_CHOICES
from utilities.forms.fields import (
    ContentTypeChoiceField,
    DynamicModelMultipleChoiceField,
    TagFilterField,
)
from utilities.forms.rendering import FieldSet
from utilities.forms.widgets import APISelectMultiple, DatePicker, DateTimePicker

from ..choices import (
    AssetAllocationStatusChoices,
    AssetStatusChoices,
    HardwareKindChoices,
    PurchaseStatusChoices,
    AssetSupportStateChoices,
    AssetSupportReasonChoices,
    AssetSupportSourceChoices,
    SORValidationStatusChoices,
    SystemOfRecordChoices,
)
from ..models import *

__all__ = (
    'AssetFilterForm',
    'AssetSystemOfRecordFilterForm',
    'AuditFlowFilterForm',
    'AuditFlowPageFilterForm',
    'AuditTrailFilterForm',
    'AuditTrailSourceFilterForm',
    'ContractSKUFilterForm',
    'ContractFilterForm',
    'ContractVendorFilterForm',
    'ContractAssignmentFilterForm',
    'InstalledAtLocationFilterForm',
    'OrderFilterForm',
    'HardwareLifecycleFilterForm',
    'InventoryItemGroupFilterForm',
    'InventoryItemTypeFilterForm',
    'SupplierFilterForm',
    'PurchaseFilterForm',
    'WarrantyTypeFilterForm',
    'LicenseSKUFilterForm',
    'SubscriptionFilterForm',
    'LicenseBundleFilterForm',
    'AssetLicenseFilterForm',
)


#
# Assets
#


class InventoryItemGroupFilterForm(PrimaryModelFilterSetForm):
    model = InventoryItemGroup
    fieldsets = (
        FieldSet(
            'q',
            'filter_id',
            'tag',
            'owner_id',
            'parent_id',
        ),
    )
    parent_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        label='Parent group',
    )
    tag = TagFilterField(model)


class InventoryItemTypeFilterForm(PrimaryModelFilterSetForm):
    model = InventoryItemType
    fieldsets = (
        FieldSet(
            'q',
            'filter_id',
            'tag',
            'owner_id',
        ),
        FieldSet(
            'manufacturer_id',
            'inventoryitem_group_id',
            name='Inventory Item Type',
        ),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label='Manufacturer',
    )
    inventoryitem_group_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        label='Inventory Item Group',
    )
    tag = TagFilterField(model)


class AssetFilterForm(PrimaryModelFilterSetForm):
    model = Asset
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id', 'status', 'allocation_status', 'include_disposed'),
        FieldSet(
            'kind',
            'manufacturer_id',
            'device_type_id',
            'device_role_id',
            'module_type_id',
            'inventoryitem_type_id',
            'inventoryitem_group_id',
            'inventoryitem_role_id',
            'rack_type_id',
            'rack_role_id',
            'is_assigned',
            name='Hardware',
        ),
        FieldSet('tenant_id', 'contact_group_id', 'contact_id', name='Usage'),
        FieldSet(
            'owning_tenant_id',
            'order_id',
            'purchase_id',
            'supplier_id',
            'contract_id',
            'purchase_date_after',
            'purchase_date_before',
            'warranty_start_after',
            'warranty_start_before',
            'warranty_end_after',
            'warranty_end_before',
            name='Purchase',
        ),
        FieldSet(
            'storage_site_id',
            'storage_location_id',
            'installed_site_id',
            'installed_location_id',
            'installed_rack_id',
            'installed_device_id',
            'located_site_id',
            'located_location_id',
            name='Location',
        ),
        FieldSet(
            'installed_at_id',
            'installed_at_mismatch',
            name='Vendor Location',
        ),
        FieldSet(
            'disposal_reference',
            name='Disposal',
        ),
        FieldSet(
            'planned_decommission_date_after',
            'planned_decommission_date_before',
            'exclude_from_lifecycle_planning',
            name='Decommission',
        ),
    )

    status = forms.MultipleChoiceField(
        choices=AssetStatusChoices,
        required=False,
    )
    allocation_status = forms.MultipleChoiceField(
        choices=AssetAllocationStatusChoices,
        required=False,
    )
    kind = forms.MultipleChoiceField(
        choices=HardwareKindChoices,
        required=False,
        help_text='Type of hardware',
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label='Manufacturer',
    )
    device_type_id = DynamicModelMultipleChoiceField(
        queryset=DeviceType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer_id',
        },
        label='Device type',
    )
    device_role_id = DynamicModelMultipleChoiceField(
        queryset=DeviceRole.objects.all(),
        required=False,
        label='Device role',
    )
    module_type_id = DynamicModelMultipleChoiceField(
        queryset=ModuleType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
        label='Module type',
    )
    inventoryitem_type_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
        label='Inventory item type',
    )
    inventoryitem_group_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        label='Inventory item group',
    )
    inventoryitem_role_id = DynamicModelMultipleChoiceField(
        queryset=InventoryItemRole.objects.all(),
        required=False,
        label='Inventory item role',
    )
    rack_type_id = DynamicModelMultipleChoiceField(
        queryset=RackType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer_id',
        },
        label='Rack type',
    )
    rack_role_id = DynamicModelMultipleChoiceField(
        queryset=RackRole.objects.all(),
        required=False,
        label='Rack role',
    )
    is_assigned = forms.NullBooleanField(
        required=False,
        label='Is assigned to hardware',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    tenant_id = DynamicModelMultipleChoiceField(
        queryset=Tenant.objects.all(),
        required=False,
        null_option='None',
        label='Tenant',
    )
    contact_group_id = DynamicModelMultipleChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label='Contact Group',
    )
    contact_id = DynamicModelMultipleChoiceField(
        queryset=Contact.objects.all(),
        required=False,
        null_option='None',
        query_params={
            'group_id': '$contact_group_id',
        },
        label='Contact',
    )
    owning_tenant_id = DynamicModelMultipleChoiceField(
        queryset=Tenant.objects.all(),
        required=False,
        null_option='None',
        label='Owning Tenant',
    )
    order_id = DynamicModelMultipleChoiceField(
        queryset=Order.objects.all(),
        required=False,
        null_option='None',
        label='Order',
    )
    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        null_option='None',
        label='Purchase',
    )
    supplier_id = DynamicModelMultipleChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        label='Supplier',
    )
    purchase_date_after = forms.DateField(
        required=False,
        label='Purchased on or after',
        widget=DatePicker,
    )
    purchase_date_before = forms.DateField(
        required=False,
        label='Purchased on or before',
        widget=DatePicker,
    )
    warranty_start_after = forms.DateField(
        required=False,
        label='Warranty starts on or after',
        widget=DatePicker,
    )
    warranty_start_before = forms.DateField(
        required=False,
        label='Warranty starts on or before',
        widget=DatePicker,
    )
    warranty_end_after = forms.DateField(
        required=False,
        label='Warranty ends on or after',
        widget=DatePicker,
    )
    warranty_end_before = forms.DateField(
        required=False,
        label='Warranty ends on or before',
        widget=DatePicker,
    )
    support_state = forms.MultipleChoiceField(
        choices=AssetSupportStateChoices,
        required=False,
        label='Support state',
    )
    support_reason = forms.MultipleChoiceField(
        choices=AssetSupportReasonChoices,
        required=False,
        label='Support reason',
    )
    support_source = forms.MultipleChoiceField(
        choices=AssetSupportSourceChoices,
        required=False,
        label='Support source',
    )
    storage_site_id = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label='Storage site',
        help_text='When not in use asset is stored here',
    )
    storage_location_id = DynamicModelMultipleChoiceField(
        queryset=Location.objects.all(),
        required=False,
        null_option='None',
        query_params={
            'site_id': '$storage_site_id',
        },
        label='Storage location',
        help_text='When not in use asset is stored here',
    )
    installed_site_id = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label='Installed at site',
        help_text='Currently installed here',
    )
    installed_location_id = DynamicModelMultipleChoiceField(
        queryset=Location.objects.all(),
        required=False,
        query_params={
            'site_id': '$installed_site_id',
        },
        label='Installed at location',
        help_text='Currently installed here',
    )
    installed_rack_id = DynamicModelMultipleChoiceField(
        queryset=Rack.objects.all(),
        required=False,
        query_params={
            'site_id': '$installed_site_id',
            'location_id': '$installed_location_id',
        },
        label='Installed in rack',
        help_text='Currently installed here',
    )
    installed_device_id = DynamicModelMultipleChoiceField(
        queryset=Device.objects.all(),
        required=False,
        query_params={
            'site_id': '$installed_site_id',
            'location_id': '$installed_location_id',
            'rack_id': '$installed_rack_id',
        },
        label='Installed in device',
    )
    located_site_id = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label='Located at site',
        help_text='Currently installed or stored here',
    )
    located_location_id = DynamicModelMultipleChoiceField(
        queryset=Location.objects.all(),
        required=False,
        query_params={
            'site_id': '$located_site_id',
        },
        label='Located at location',
        help_text='Currently installed or stored here',
    )
    contract_id = DynamicModelMultipleChoiceField(
        queryset=Contract.objects.all(),
        required=False,
        null_option='None',
        label='Contract',
    )
    installed_at_id = DynamicModelMultipleChoiceField(
        queryset=InstalledAtLocation.objects.all(),
        required=False,
        null_option='None',
        label='Installed-At Location',
    )
    installed_at_mismatch = forms.NullBooleanField(
        required=False,
        label='Vendor location mismatch',
        help_text="Show only assets whose current site is not among the vendor installed-at location's linked sites (including locations with no linked sites)",
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    planned_decommission_date_after = forms.DateField(
        required=False,
        label='Planned decommission on or after',
        widget=DatePicker,
    )
    planned_decommission_date_before = forms.DateField(
        required=False,
        label='Planned decommission on or before',
        widget=DatePicker,
    )
    exclude_from_lifecycle_planning = forms.NullBooleanField(
        required=False,
        label='Excluded from lifecycle planning',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    disposal_reference = forms.CharField(
        required=False,
        label='Disposal reference contains',
    )
    # A select rather than a checkbox: blank means "use my preference", and
    # an unticked checkbox on a GET form can't say "No".
    include_disposed = forms.NullBooleanField(
        required=False,
        label='Include disposed',
        help_text='Blank uses your preference. Ignored when filtering by status or searching.',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    tag = TagFilterField(model)


#
# Installed-At Locations
#


class InstalledAtLocationFilterForm(PrimaryModelFilterSetForm):
    model = InstalledAtLocation
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('manufacturer_id', 'site_id', 'customer_name', name='Location'),
        FieldSet('country', 'city', 'state', name='Address'),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label='Manufacturer',
    )
    site_id = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label='NetBox Sites',
    )
    customer_name = forms.CharField(required=False, label='Customer Name')
    country = forms.CharField(required=False, label='Country')
    city = forms.CharField(required=False, label='City')
    state = forms.CharField(required=False, label='State / Region')
    tag = TagFilterField(model)


#
# Contracts
#

class ContractSKUFilterForm(NetBoxModelFilterSetForm):
    model = ContractSKU
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'manufacturer_id'),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        selector=True,
        label=_('Manufacturer'),
    )
    tag = TagFilterField(model)


class ContractFilterForm(NetBoxModelFilterSetForm):
    model = Contract
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('vendor_id', name='Purchase Information'),
    )
    vendor_id = DynamicModelMultipleChoiceField(
        queryset=ContractVendor.objects.all(),
        required=False,
        selector=True,
        label=_('Vendor'),
    )
    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        label=_('Purchase'),
    )
    tag = TagFilterField(model)


class ContractVendorFilterForm(NetBoxModelFilterSetForm):
    model = ContractVendor
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'manufacturer_id'),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        selector=True,
        label=_('Manufacturer'),
    )
    tag = TagFilterField(model)


class ContractAssignmentFilterForm(NetBoxModelFilterSetForm):
    model = ContractAssignment
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('contract_id', 'asset_id', 'sku_id', name='Assignment'),
        FieldSet('end_date__lt', name='Dates'),
    )
    contract_id = DynamicModelMultipleChoiceField(
        queryset=Contract.objects.all(),
        required=False,
        selector=True,
        label=_('Contracts'),
    )
    asset_id = DynamicModelMultipleChoiceField(
        queryset=Asset.objects.all(),
        required=False,
        selector=True,
        label=_('Devices'),
    )
    sku_id = DynamicModelMultipleChoiceField(
        queryset=ContractSKU.objects.all(),
        required=False,
        selector=True,
        label=_('Support SKU'),
    )
    end_date__lt = forms.DateField(
        required=False,
        label=_('Contract End before'),
        widget=DatePicker,
    )
    tag = TagFilterField(model)


#
# Purchases
#


class SupplierFilterForm(ContactModelFilterForm, PrimaryModelFilterSetForm):
    model = Supplier
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet('contact_group', 'contact_role', 'contact', name='Contacts'),
    )

    contact_group = DynamicModelMultipleChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label='Contact Group',
    )
    contact = DynamicModelMultipleChoiceField(
        queryset=Contact.objects.all(),
        required=False,
        null_option='None',
        query_params={
            'group_id': '$contact_group',
        },
        label='Contact',
    )

    tag = TagFilterField(model)


class PurchaseFilterForm(PrimaryModelFilterSetForm):
    model = Purchase
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet('supplier_id', 'status', 'date_after', 'date_before', name='Purchase'),
        FieldSet('contact_group_id', 'contact_id', name='Contact'),
        FieldSet('contract_id', name='Contracts'),
    )

    contact_group_id = DynamicModelMultipleChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label='Contact Group',
    )
    contact_id = DynamicModelMultipleChoiceField(
        queryset=Contact.objects.all(),
        required=False,
        null_option='None',
        query_params={
            'group_id': '$contact_group_id',
        },
        label='Contact',
    )

    supplier_id = DynamicModelMultipleChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        label='Supplier',
    )
    contract_id = DynamicModelMultipleChoiceField(
        queryset=Contract.objects.all(),
        required=False,
        label='Contract',
    )
    status = forms.MultipleChoiceField(
        choices=PurchaseStatusChoices,
        required=False,
    )
    date_after = forms.DateField(
        required=False,
        label='Purchased on or after',
        widget=DatePicker,
    )
    date_before = forms.DateField(
        required=False,
        label='Purchased on or before',
        widget=DatePicker,
    )
    tag = TagFilterField(model)


class OrderFilterForm(NetBoxModelFilterSetForm):
    model = Order
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet(
            'purchase_id',
            'supplier_id',
            'manufacturer_id',
            name='Order',
        ),
    )

    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        label='Purchase',
    )
    supplier_id = DynamicModelMultipleChoiceField(
        queryset=Supplier.objects.all(),
        required=False,
        label='Supplier',
    )
    contact_group_id = DynamicModelMultipleChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label='Contact Group',
    )
    tag = TagFilterField(model)


#
# Audit
#


class BaseFlowFilterForm(PrimaryModelFilterSetForm):
    """
    Internal base filter form class for audit flow models.
    """

    object_type_id = ContentTypeChoiceField(
        queryset=ObjectType.objects.public(),
        required=False,
        label=_('Object type'),
    )


class AuditFlowPageFilterForm(BaseFlowFilterForm):
    assigned_flow_id = DynamicModelMultipleChoiceField(
        queryset=AuditFlow.objects.all(),
        required=False,
        label=_('Audit flow'),
    )

    model = AuditFlowPage

    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet(
            'object_type_id',
            'assigned_flow_id',
            name='Assignment',
        ),
    )


class AuditFlowFilterForm(BaseFlowFilterForm):
    model = AuditFlow

    fieldsets = (
        FieldSet('q', 'filter_id', 'tag', 'owner_id'),
        FieldSet(
            'object_type_id',
            name='Assignment',
        ),
    )


class AuditTrailSourceFilterForm(PrimaryModelFilterSetForm):
    model = AuditTrailSource

    fields = (FieldSet('q', 'filter_id', 'tag', 'owner_id'),)


class AuditTrailFilterForm(BaseFlowFilterForm):
    model = AuditTrail

    object_type_id = ContentTypeChoiceField(
        queryset=ObjectType.objects.public(),
        required=False,
        label=_('Object type'),
    )
    source_id = DynamicModelMultipleChoiceField(
        queryset=AuditTrailSource.objects.all(),
        required=False,
        label='Source',
    )
    created__gte = forms.DateTimeField(
        required=False,
        label=_('After'),
        widget=DateTimePicker(),
    )
    created__lt = forms.DateTimeField(
        required=False,
        label=_('Before'),
        widget=DateTimePicker(),
    )

    fieldsets = (
        FieldSet('q', 'filter_id'),
        FieldSet(
            'created__gte',
            'created__lt',
            name=_('Time'),
        ),
        FieldSet(
            'object_type_id',
            'source_id',
            name='Assignment',
        ),
    )


class HardwareLifecycleFilterForm(NetBoxModelFilterSetForm):
    model = HardwareLifecycle
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('assigned_object_type_id', name=_('Hardware')),
        FieldSet(
            'end_of_sale__lt',
            'end_of_maintenance__lt',
            'end_of_security__lt',
            'end_of_support__lt',
            name=_('Dates'),
        ),
    )

    assigned_object_type_id = DynamicModelMultipleChoiceField(
        queryset=ContentType.objects.filter(
            Q(app_label='dcim', model='devicetype')
            | Q(app_label='dcim', model='moduletype')
        ),
        required=False,
        label=_('Object Type'),
        widget=APISelectMultiple(
            api_url='/api/extras/content-types/',
        ),
    )
    end_of_sale__lt = forms.DateField(
        required=False,
        label=_('End of sale before'),
        widget=DatePicker,
    )
    end_of_maintenance__lt = forms.DateField(
        required=False,
        label=_('End of maintenance before'),
    )
    end_of_security__lt = forms.DateField(
        required=False,
        label=_('End of security before'),
        widget=DatePicker,
    )
    end_of_support__lt = forms.DateField(
        required=False,
        label=_('End of support before'),
        widget=DatePicker,
    )
    tag = TagFilterField(model)


class WarrantyTypeFilterForm(NetBoxModelFilterSetForm):
    model = WarrantyType
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label="Manufacturer",
    )
    fields = (FieldSet("q", "manufacturer_id"))


class LicenseSKUFilterForm(NetBoxModelFilterSetForm):
    model = LicenseSKU
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        label="Manufacturer",
    )
    fields = (FieldSet("q", "manufacturer_id", "license_kind"))



#
# Subscriptions & Asset Licenses
#


class SubscriptionFilterForm(NetBoxModelFilterSetForm):
    model = Subscription
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('manufacturer_id', 'purchase_id', 'order_id', name='Subscription'),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        selector=True,
        label='Manufacturer',
    )
    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        selector=True,
        label='Purchase',
    )
    order_id = DynamicModelMultipleChoiceField(
        queryset=Order.objects.all(),
        required=False,
        selector=True,
        label='Order',
    )
    tag = TagFilterField(model)


class LicenseBundleFilterForm(NetBoxModelFilterSetForm):
    model = LicenseBundle
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('asset_id', 'sku_id', 'purchase_id', 'order_id', 'is_pool', 'do_not_renew', name='Bundle'),
        FieldSet('is_active', 'is_expired', 'is_pending', name='Status'),
    )
    asset_id = DynamicModelMultipleChoiceField(
        queryset=Asset.objects.all(),
        required=False,
        selector=True,
        label='Asset',
    )
    sku_id = DynamicModelMultipleChoiceField(
        queryset=LicenseSKU.objects.filter(license_kind=LicenseKindChoices.BUNDLE),
        required=False,
        selector=True,
        label='Bundle SKU',
    )
    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        selector=True,
        label='Purchase',
    )
    order_id = DynamicModelMultipleChoiceField(
        queryset=Order.objects.all(),
        required=False,
        selector=True,
        label='Order',
    )
    is_pool = forms.NullBooleanField(
        required=False,
        label='Is a quantity pool (no single asset)',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    do_not_renew = forms.NullBooleanField(
        required=False,
        label='Do Not Renew',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    is_active = forms.NullBooleanField(
        required=False,
        label='Is currently active',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    is_expired = forms.NullBooleanField(
        required=False,
        label='Is expired',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    is_pending = forms.NullBooleanField(
        required=False,
        label='Is pending (not yet started)',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    tag = TagFilterField(model)


class AssetLicenseFilterForm(NetBoxModelFilterSetForm):
    model = AssetLicense
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet(
            'manufacturer_id', 'subscription_id', 'purchase_id', 'order_id', 'bundle_id', 'sku_id', 'asset_id',
            'do_not_renew', name='License',
        ),
        FieldSet('start_date__gte', 'end_date__lte', 'end_date__lt', name='Dates'),
        FieldSet('is_active', 'is_expired', 'is_pending', name='Status'),
    )
    manufacturer_id = DynamicModelMultipleChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        selector=True,
        label='Manufacturer',
    )
    subscription_id = DynamicModelMultipleChoiceField(
        queryset=Subscription.objects.all(),
        required=False,
        selector=True,
        label='Subscription',
    )
    purchase_id = DynamicModelMultipleChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        selector=True,
        label='Purchase',
    )
    order_id = DynamicModelMultipleChoiceField(
        queryset=Order.objects.all(),
        required=False,
        selector=True,
        label='Order',
    )
    bundle_id = DynamicModelMultipleChoiceField(
        queryset=LicenseBundle.objects.all(),
        required=False,
        selector=True,
        label='Bundle',
    )
    sku_id = DynamicModelMultipleChoiceField(
        queryset=LicenseSKU.objects.all(),
        required=False,
        selector=True,
        label='License SKU',
    )
    asset_id = DynamicModelMultipleChoiceField(
        queryset=Asset.objects.all(),
        required=False,
        selector=True,
        label='Asset',
    )
    start_date__gte = forms.DateField(
        required=False,
        label='Start date on or after',
        widget=DatePicker,
    )
    end_date__lte = forms.DateField(
        required=False,
        label='End date on or before',
        widget=DatePicker,
    )
    end_date__lt = forms.DateField(
        required=False,
        label='Expiring before',
        widget=DatePicker,
    )
    do_not_renew = forms.NullBooleanField(
        required=False,
        label='Do Not Renew',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    is_active = forms.NullBooleanField(
        required=False,
        label='Is currently active',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    is_expired = forms.NullBooleanField(
        required=False,
        label='Is expired',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    is_pending = forms.NullBooleanField(
        required=False,
        label='Is pending (not yet started)',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    tag = TagFilterField(model)


#
# System of Record
#


class AssetSystemOfRecordFilterForm(NetBoxModelFilterSetForm):
    model = AssetSystemOfRecord
    fieldsets = (
        FieldSet('q', 'filter_id', 'tag'),
        FieldSet('asset_id', 'system', 'validation_status', 'is_stale', name='System of Record'),
        FieldSet('last_validated__gte', 'last_validated__lte', name='Dates'),
    )
    asset_id = DynamicModelMultipleChoiceField(
        queryset=Asset.objects.all(),
        required=False,
        selector=True,
        label='Asset',
    )
    system = forms.MultipleChoiceField(
        choices=SystemOfRecordChoices,
        required=False,
    )
    validation_status = forms.MultipleChoiceField(
        choices=SORValidationStatusChoices,
        required=False,
    )
    is_stale = forms.NullBooleanField(
        required=False,
        label='Is stale',
        widget=forms.Select(choices=BOOLEAN_WITH_BLANK_CHOICES),
    )
    last_validated__gte = forms.DateField(
        required=False,
        label='Last validated (from)',
        widget=DatePicker(),
    )
    last_validated__lte = forms.DateField(
        required=False,
        label='Last validated (to)',
        widget=DatePicker(),
    )
    tag = TagFilterField(model)
