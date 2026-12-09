from django import forms
from django.utils.translation import gettext_lazy as _

from core.models import ObjectType
from dcim.models import (  # pyright: ignore[reportMissingImports]
    DeviceType,
    Location,
    Manufacturer,
    ModuleType,
    RackType,
    Site,
)
from extras.models import CustomField
from netbox.forms import NetBoxModelForm, PrimaryModelForm
from tenancy.models import Contact, ContactGroup, Tenant
from utilities.forms.fields import (
    CommentField,
    ContentTypeChoiceField,
    DynamicModelChoiceField,
    DynamicModelMultipleChoiceField,
    JSONField,
    SlugField,
)
from utilities.forms.rendering import FieldSet, TabbedGroups
from utilities.forms.widgets import DatePicker

from ..constants import AUDITFLOW_OBJECT_TYPE_CHOICES
from ..models import *
from netbox_inventory.choices import HardwareKindChoices

__all__ = (
    'AssetForm',
    'AuditFlowForm',
    'AuditFlowPageAssignmentForm',
    'AuditFlowPageForm',
    'AuditTrailSourceForm',
    'ContractForm',
    'ContractSKUForm',
    'ContractVendorForm',
    'ContractAssignmentForm',
    'InstalledAtLocationForm',
    'OrderForm',
    'InventoryItemGroupForm',
    'InventoryItemTypeForm',
    'PurchaseForm',
    'SupplierForm',
    'HardwareLifecycleForm',
    'WarrantyTypeForm',
    'LicenseSKUForm',
    'SubscriptionForm',
    'LicenseBundleForm',
    'AssetLicenseForm',
    'AssetLicenseBulkAssignForm',
)


#
# Installed-At Locations
#


class InstalledAtLocationForm(PrimaryModelForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all(),
        initial_params={'installed_at_locations': '$manufacturer'},
    )
    sites = DynamicModelMultipleChoiceField(
        queryset=Site.objects.all(),
        required=False,
        label='NetBox Sites',
        help_text=InstalledAtLocation._meta.get_field('sites').help_text,
    )
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'manufacturer',
            'vendor_site_id',
            'customer_name',
            'sites',
            'description',
            'tags',
            name='Installed-At Location',
        ),
        FieldSet(
            'address',
            'city',
            'state',
            'postcode',
            'country',
            name='Address',
        ),
    )

    class Meta:
        model = InstalledAtLocation
        fields = (
            'manufacturer',
            'vendor_site_id',
            'customer_name',
            'address',
            'city',
            'state',
            'postcode',
            'country',
            'sites',
            'description',
            'comments',
            'tags',
        )


#
# Assets
#


class InventoryItemGroupForm(PrimaryModelForm):
    parent = DynamicModelChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        label='Parent',
    )
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'name',
            'parent',
            'description',
            'owner',
            'tags',
            name='Inventory Item Group',
        ),
    )

    class Meta:
        model = InventoryItemGroup
        fields = (
            'name',
            'parent',
            'description',
            'tags',
            'comments',
        )


class InventoryItemTypeForm(PrimaryModelForm):
    slug = SlugField(slug_source='model')
    inventoryitem_group = DynamicModelChoiceField(
        queryset=InventoryItemGroup.objects.all(),
        required=False,
        label='Inventory item group',
    )
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'manufacturer',
            'model',
            'slug',
            'description',
            'part_number',
            'inventoryitem_group',
            'owner',
            'tags',
            name='Inventory Item Type',
        ),
    )

    class Meta:
        model = InventoryItemType
        fields = (
            'manufacturer',
            'model',
            'slug',
            'description',
            'part_number',
            'inventoryitem_group',
            'tags',
            'comments',
        )


class AssetForm(PrimaryModelForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        initial_params={
            'device_types': '$device_type',
            'module_types': '$module_type',
            'inventoryitem_types': '$inventoryitem_type',
            'rack_types': '$rack_type',
        },
    )
    device_type = DynamicModelChoiceField(
        queryset=DeviceType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
    )
    module_type = DynamicModelChoiceField(
        queryset=ModuleType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
    )
    inventoryitem_type = DynamicModelChoiceField(
        queryset=InventoryItemType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
        label='Inventory item type',
    )
    rack_type = DynamicModelChoiceField(
        queryset=RackType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
    )
    owning_tenant = DynamicModelChoiceField(
        queryset=Tenant.objects.all(),
        help_text=Asset._meta.get_field('owning_tenant').help_text,
        required=not Asset._meta.get_field('owning_tenant').blank,
    )
    purchase = DynamicModelChoiceField(
        queryset=Purchase.objects.all(),
        help_text=Asset._meta.get_field('purchase').help_text,
        required=not Asset._meta.get_field('purchase').blank,
    )
    order = DynamicModelChoiceField(
        queryset=Order.objects.all(),
        help_text=Asset._meta.get_field('order').help_text,
        required=not Asset._meta.get_field('order').blank,
        query_params={'purchase_id': '$purchase'},
    )
    tenant = DynamicModelChoiceField(
        queryset=Tenant.objects.all(),
        help_text=Asset._meta.get_field('tenant').help_text,
        required=not Asset._meta.get_field('tenant').blank,
    )
    contact_group = DynamicModelChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label='Contact Group',
        help_text='Filter contacts by group',
        initial_params={
            'contact': '$contact',
        },
    )
    contact = DynamicModelChoiceField(
        queryset=Contact.objects.all(),
        help_text=Asset._meta.get_field('contact').help_text,
        required=not Asset._meta.get_field('contact').blank,
        query_params={
            'group_id': '$contact_group',
        },
    )
    storage_site = DynamicModelChoiceField(
        queryset=Site.objects.all(),
        required=False,
        initial_params={
            'locations': '$storage_location',
        },
    )
    storage_location = DynamicModelChoiceField(
        queryset=Location.objects.all(),
        help_text=Asset._meta.get_field('storage_location').help_text,
        required=False,
        query_params={
            'site_id': '$storage_site',
        },
    )
    base_license_sku = DynamicModelChoiceField(
        queryset=LicenseSKU.objects.filter(license_kind=LicenseKindChoices.PERPETUAL),
        required=False,
        query_params={
            # Filter by manufacturer field on the Asset form if you have it:
            "manufacturer_id": "$manufacturer",
        },
    )
    warranty_type = DynamicModelChoiceField(
        queryset=WarrantyType.objects.all(),
        required=False,
        query_params={
            'manufacturer_id': '$manufacturer',
        },
    )
    installed_at = DynamicModelChoiceField(
        queryset=InstalledAtLocation.objects.all(),
        required=False,
        query_params={'manufacturer_id': '$manufacturer'},
        help_text=Asset._meta.get_field('installed_at').help_text,
        label='Installed-At Location',
    )

    fieldsets = (
        FieldSet(
            'name',
            'asset_tag',
            'description',
            'tags',
            'status',
            'allocation_status',
            name='General'
        ),
        FieldSet(
            'serial',
            'vendor_instance_id',
            'manufacturer',
            'device_type',
            'module_type',
            'inventoryitem_type',
            'rack_type',
            name='Hardware',
        ),
        FieldSet(
            'owning_tenant',
            'purchase',
            'order',
            'base_license_sku',
            name='Purchase',
        ),
        FieldSet(
            'vendor_ship_date',
            'warranty_start',
            'warranty_end',
            'warranty_type',
            name='Key Hardware Dates',
        ),
        FieldSet(
            "support_state",
            "support_reason",
            "support_validated_at",
            "support_source",
            name='Support State',
        ),
        FieldSet(
            'disposal_date',
            'disposal_reason',
            'disposal_reference',
            name='Disposal',
        ),
        FieldSet(
            'planned_decommission_date',
            'exclude_from_lifecycle_planning',
            name='Decommission Planning',
        ),
        FieldSet('tenant', 'contact_group', 'contact', name='Assigned to'),
        FieldSet('storage_site', 'storage_location', name='Location'),
        FieldSet('installed_at', name='Vendor Location'),
    )

    class Meta:
        model = Asset
        fields = (
            'name',
            'asset_tag',
            'serial',
            'vendor_instance_id',
            'status',
            'allocation_status',
            'manufacturer',
            'device_type',
            'module_type',
            'inventoryitem_type',
            'rack_type',
            'storage_location',
            'owning_tenant',
            'purchase',
            'order',
            'base_license_sku',
            'vendor_ship_date',
            'warranty_start',
            'warranty_end',
            'warranty_type',
            'tenant',
            'contact_group',
            'contact',
            'tags',
            'owner',
            'description',
            'comments',
            'storage_site',
            'installed_site_override',
            'installed_at',
            'support_state',
            'support_reason',
            'support_validated_at',
            'support_source',
            'disposal_date',
            'disposal_reason',
            'disposal_reference',
            'planned_decommission_date',
            'exclude_from_lifecycle_planning',
        )
        widgets = {
            'vendor_ship_date': DatePicker(),
            'warranty_start': DatePicker(),
            'warranty_end': DatePicker(),
            'support_validated_at': DatePicker(),
            'disposal_date': DatePicker(),
            'planned_decommission_date': DatePicker(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        # Add/modify help text on core NetBox field
        if 'owner' in self.fields:
            self.fields['owner'].help_text = 'Operational Owner of this asset (can differ from Tenant and Owning Tenant)'

        # Installed-At Location is maintained externally by the vendor (Cisco) sync,
        # which writes the model directly. It must never be editable through NetBox:
        # an edit here would be silently discarded and is never pushed back to the vendor.
        if 'installed_at' in self.fields:
            self.fields['installed_at'].disabled = True
            self.fields['installed_at'].help_text = (
                'Synced from the manufacturer (e.g. Cisco) and shown read-only. '
                'Editing it in NetBox has no effect and is never sent back to the vendor.'
            )

        # Only apply the cf_ filter if the custom field exists on dcim.Location
        has_storage_cf = CustomField.objects.filter(
            name="asset_storage_location",
            object_types__app_label="dcim",
            object_types__model="location",
        ).exists()

        if not has_storage_cf:
            return

        field = self.fields["storage_location"]
        widget = field.widget

        # Prefer the widget helper if available (NetBox uses this internally)
        if hasattr(widget, "add_query_param"):
            widget.add_query_param("cf_asset_storage_location", "true")
        else:
            # Fallbacks across widget variants
            if hasattr(widget, "static_params"):
                widget.static_params["cf_asset_storage_location"] = "true"
            else:
                widget.attrs["data-query-param-cf_asset_storage_location"] = "true"

        # Used for picking the default active tab for hardware type selection
        self.no_hardware_type = True
        if self.instance:
            if (
                self.instance.device_type
                or self.instance.module_type
                or self.instance.inventoryitem_type
                or self.instance.rack_type
            ):
                self.no_hardware_type = False

        # if assigned to device/module/... we can't change device_type/...
        if (
            self.instance.device
            or self.instance.module
            or self.instance.inventoryitem
            or self.instance.rack
        ):
            self.fields['manufacturer'].disabled = True
            for kind in HardwareKindChoices.values():
                self.fields[f'{kind}_type'].disabled = True


    def clean(self):
        super().clean()

        # ----------------------------
        # Storage logic
        # ----------------------------
        status = self.cleaned_data.get("status")
        if status != "stored":
            self.cleaned_data["storage_location"] = None

        # ----------------------------
        # Infer purchase
        # ----------------------------
        order = self.cleaned_data.get("order")
        purchase = self.cleaned_data.get("purchase")

        if order and not purchase:
            self.cleaned_data["purchase"] = order.purchase

        # ----------------------------
        # Installed Site logic
        # ----------------------------
        status = self.cleaned_data.get("status")
        storage_location = self.cleaned_data.get("storage_location")

        # Enforce: stored => must have storage location
        if status == "stored" and not storage_location:
            self.add_error("storage_location", "Storage Location is required when Status is 'stored'.")

        # Clear storage fields unless stored (keeps data consistent)
        if status != "stored":
            self.cleaned_data["storage_location"] = None

        allocation = self.cleaned_data.get("allocation_status")
        device = self.cleaned_data.get("installed_device")
        site_override = self.cleaned_data.get("installed_site_override")

        is_deployed_without_device = (
            status == "used"
            and allocation == "allocated"
            and device is None
        )

        # Device always wins — clear manual site if device exists
        if device and site_override:
            self.cleaned_data["installed_site_override"] = None

        # Warn if OT-style deployed asset has no site info
        if is_deployed_without_device and site_override is None:
            self.add_error(
                "installed_site_override",
                "Required when Status is 'used', Allocation is 'allocated', and no device is assigned."
            )

        # If the asset is not in a state where the override is meaningful, clear it
        if not is_deployed_without_device:
            self.cleaned_data["installed_site_override"] = None

        # ----------------------------
        # Disposal logic
        # ----------------------------
        if status == 'disposed':
            # Block disposal if the asset is still assigned to hardware
            if self.instance and any(
                getattr(self.instance, kind, None)
                for kind in ('device', 'module', 'inventoryitem', 'rack')
            ):
                self.add_error(
                    'status',
                    "Cannot mark as Disposed while the asset is assigned to a device, module, "
                    "inventory item, or rack. Unassign it first.",
                )

            # Disposal date is required when disposing
            if not self.cleaned_data.get('disposal_date'):
                self.add_error('disposal_date', "Disposal date is required when marking an asset as Disposed.")

            # Clear allocation — a disposed asset has no allocation state
            self.cleaned_data['allocation_status'] = None
        else:
            # Clear disposal fields when not disposing — keeps data consistent
            self.cleaned_data['disposal_date'] = None
            self.cleaned_data['disposal_reason'] = None
            self.cleaned_data['disposal_reference'] = None

        return self.cleaned_data

#
# Contract
#


class ContractVendorForm(NetBoxModelForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all(),
        required=False,
        selector=True,
        label=_('Manufacturer'),
        help_text=_('Hardware manufacturer this vendor is contracted through (e.g. Cisco)'),
    )

    class Meta:
        model = ContractVendor
        fields = ('name', 'manufacturer', 'description', 'comments', 'tags', )


class ContractSKUForm(NetBoxModelForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all(),
        selector=False,
    )

    class Meta:
        model = ContractSKU
        fields = ('manufacturer', 'sku', 'contract_type', 'service_level', 'description', 'comments', 'tags', )

class ContractForm(NetBoxModelForm):
    vendor = DynamicModelChoiceField(
        queryset=ContractVendor.objects.all(),
        selector=True,
    )

    class Meta:
        model = Contract
        fields = ('vendor', 'contract_id', 'description', 'contract_type', 'status',
            'start_date', 'renewal_date', 'end_date', 'comments', 'tags', )
        widgets = {
            'start_date': DatePicker(),
            'renewal_date': DatePicker(),
            'end_date': DatePicker(),
        }


class ContractAssignmentForm(NetBoxModelForm):
    asset = DynamicModelChoiceField(
        queryset=Asset.objects.all(),
        required=False,
        selector=True,
        query_params={'status__n': 'disposed'},
        label=_('Asset'),
    )
    contract = DynamicModelChoiceField(
        queryset=Contract.objects.all(),
        required=False,
        selector=True,
        query_params={
            # Re-filter contracts when asset changes: only show contracts whose
            # vendor manufacturer matches the asset's device type manufacturer.
            "asset_id": "$asset",
        },
    )
    sku = DynamicModelChoiceField(
        queryset=ContractSKU.objects.all(),
        required=True,
        label=_('SKU'),
        query_params={
            # Filter by contract type when contract is set.
            "contract_id": "$contract",
            # Filter by manufacturer when asset is set.
            "asset_id": "$asset",
        },
    )

    class Meta:
        model = ContractAssignment
        fields = ('asset', 'contract', 'sku', 'end_date', 'description', 'comments', 'tags', )
        widgets = {
            'end_date': DatePicker(),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)


#
# Purchases
#


class SupplierForm(PrimaryModelForm):
    slug = SlugField(slug_source='name')
    comments = CommentField()

    fieldsets = (FieldSet('name', 'slug', 'description', 'tags', name='Supplier'),)

    class Meta:
        model = Supplier
        fields = (
            'name',
            'slug',
            'description',
            'comments',
            'tags',
            'owner',
        )


class PurchaseForm(PrimaryModelForm):
    contact_group = DynamicModelChoiceField(
        queryset=ContactGroup.objects.all(),
        required=False,
        null_option='None',
        label='Contact Group',
        help_text='Filter contacts by group',
        initial_params={
            'contact': '$contact',
        },
    )
    contact = DynamicModelChoiceField(
        queryset=Contact.objects.all(),
        help_text=Purchase._meta.get_field('contact').help_text,
        required=False,
        query_params={
            'group_id': '$contact_group',
        },
    )
    contracts = DynamicModelMultipleChoiceField(
        queryset=Contract.objects.all(),
        help_text=Purchase._meta.get_field('contracts').help_text,
        required=False,
    )
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'supplier', 'name', 'purchase_requisition', 'purchase_order', 'internal_reference', 'supplier_reference', 'status', 'date', 'description', 'tags', name='Purchase'
        ),
        FieldSet('contact_group', 'contact', name='Contact'),
        FieldSet('contracts', name='Contracts'),
    )

    class Meta:
        model = Purchase
        fields = (
            'supplier',
            'name',
            'purchase_requisition',
            'purchase_order',
            'internal_reference',
            'supplier_reference',
            'status',
            'date',
            'contact_group',
            'contact',
            'contracts',
            'description',
            'comments',
            'tags',
            'owner'
        )
        widgets = {
            'date': DatePicker(),
        }


class OrderForm(PrimaryModelForm):
    name = forms.CharField(
        label="Order ID",
        help_text="Manufacturer-specific order identifier",
        required=True,
    )
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'purchase',
            'manufacturer',
            'name',
            'description',
            'tags',
            name='Order',
        ),
    )

    class Meta:
        model = Order
        fields = (
            'purchase',
            'manufacturer',
            'name',
            'owner',
            'description',
            'comments',
            'tags',
        )
        widgets = {
            'date': DatePicker(),
        }


#
# Audit
#


class BaseFlowForm(PrimaryModelForm):
    """
    Internal base form class for audit flow models.
    """

    object_type = ContentTypeChoiceField(
        queryset=ObjectType.objects.public(),
    )
    object_filter = JSONField(
        required=False,
        help_text=_(
            'Enter object filter in <a href="https://json.org/">JSON</a> format, '
            'mapping attributes to values.'
        ),
    )
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'name',
            'description',
            'tags',
            'owner',
        ),
        FieldSet(
            'object_type',
            'object_filter',
            name=_('Assignment'),
        ),
    )

    class Meta:
        fields = (
            'name',
            'description',
            'tags',
            'object_type',
            'object_filter',
            'comments',
        )


class AuditFlowPageForm(BaseFlowForm):
    class Meta(BaseFlowForm.Meta):
        model = AuditFlowPage


class AuditFlowForm(BaseFlowForm):
    # Restrict inherited object_type to those object types that represent physical
    # locations.
    object_type = ContentTypeChoiceField(
        queryset=ObjectType.objects.public(),
        limit_choices_to=AUDITFLOW_OBJECT_TYPE_CHOICES,
    )

    fieldsets = (
        FieldSet(
            'name',
            'description',
            'tags',
            'enabled',
        ),
        FieldSet(
            'object_type',
            'object_filter',
            name=_('Assignment'),
        ),
    )

    class Meta(BaseFlowForm.Meta):
        model = AuditFlow
        fields = BaseFlowForm.Meta.fields + ('enabled',)


class AuditFlowPageAssignmentForm(NetBoxModelForm):
    fieldsets = (
        FieldSet(
            'flow',
            'page',
            'weight',
        ),
    )

    class Meta:
        model = AuditFlowPageAssignment
        fields = (
            'flow',
            'page',
            'weight',
        )


class AuditTrailSourceForm(PrimaryModelForm):
    slug = SlugField()
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'name',
            'slug',
            'description',
            'tags',
            'owner',
        ),
    )

    class Meta:
        model = AuditTrailSource
        fields = (
            'name',
            'slug',
            'description',
            'comments',
            'tags',
        )


class HardwareLifecycleForm(NetBoxModelForm):
    device_type = DynamicModelChoiceField(
        queryset=DeviceType.objects.all(),
        required=False,
        selector=True,
        label=_('Device Type'),
    )
    module_type = DynamicModelChoiceField(
        queryset=ModuleType.objects.all(),
        required=False,
        selector=True,
        label=_('Module Type'),
    )

    fieldsets = (
        FieldSet(
            TabbedGroups(
                FieldSet('device_type', name=_('Device Type')),
                FieldSet('module_type', name=_('Module Type')),
            ),
        ),
        FieldSet(
            'announcement_date',
            'end_of_sale',
            'end_of_maintenance',
            'end_of_security',
            'last_contract_attach',
            'last_contract_renewal',
            'end_of_support',
            'support_basis',
            name=_('Dates'),
        ),
        FieldSet('notice_url', 'estimated_replacement_cost', 'description', name=_('Information')),
        FieldSet('tags', name=_('Tags')),
    )

    class Meta:
        model = HardwareLifecycle
        fields = (
            'announcement_date',
            'last_contract_attach',
            'last_contract_renewal',
            'end_of_sale',
            'end_of_maintenance',
            'end_of_security',
            'end_of_support',
            'notice_url',
            'support_basis',
            'estimated_replacement_cost',
            'description',
            'comments',
            'tags',
        )
        widgets = {
            'announcement_date': DatePicker(),
            'last_contract_attach': DatePicker(),
            'last_contract_renewal': DatePicker(),
            'end_of_sale': DatePicker(),
            'end_of_maintenance': DatePicker(),
            'end_of_security': DatePicker(),
            'end_of_support': DatePicker(),
        }

    def __init__(self, *args, **kwargs):
        # Initialize helper selectors
        instance = kwargs.get('instance')
        initial = kwargs.get('initial', {}).copy()
        if instance:
            if type(instance.assigned_object) is DeviceType:
                initial['device_type'] = instance.assigned_object
            elif type(instance.assigned_object) is ModuleType:
                initial['module_type'] = instance.assigned_object
        kwargs['initial'] = initial

        super().__init__(*args, **kwargs)

    def clean(self):
        super().clean()

        # Handle object assignment
        selected_objects = [
            field
            for field in ('device_type', 'module_type')
            if self.cleaned_data[field]
        ]

        if len(selected_objects) > 1:
            raise forms.ValidationError(
                {
                    selected_objects[
                        1
                    ]: "You can only have a lifecycle for a device or module type"
                }
            )
        elif selected_objects:
            self.instance.assigned_object = self.cleaned_data[selected_objects[0]]
        else:
            self.instance.assigned_object = None


class WarrantyTypeForm(NetBoxModelForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all()
    )

    class Meta:
        model = WarrantyType
        fields = (
            "manufacturer",
            "sku",
            "name",
            "description",
            "url",
            "tags",
        )


class LicenseSKUForm(NetBoxModelForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all()
    )

    class Meta:
        model = LicenseSKU
        fields = (
            "manufacturer",
            "sku",
            "name",
            "license_kind",
            "description",
            "renewal_budget_per_unit",
            "is_enterprise_wide",
            "tags",
        )


#
# Subscriptions & Asset Licenses
#


class SubscriptionForm(NetBoxModelForm):
    manufacturer = DynamicModelChoiceField(
        queryset=Manufacturer.objects.all(),
        selector=True,
    )
    purchase = DynamicModelChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        selector=True,
        label=_('Purchase'),
        help_text=_('Purchase this subscription was bought under (optional).'),
    )
    order = DynamicModelChoiceField(
        queryset=Order.objects.all(),
        required=False,
        selector=True,
        query_params={'manufacturer_id': '$manufacturer', 'purchase_id': '$purchase'},
        label=_('Order'),
        help_text=_(
            'Order that created this subscription (optional). If the order isn\'t known or '
            'doesn\'t apply, just set Purchase above.'
        ),
    )
    comments = CommentField()

    fieldsets = (
        FieldSet(
            'manufacturer',
            'subscription_id',
            'description',
            'purchase',
            'order',
            'tags',
            name=_('Subscription'),
        ),
    )

    class Meta:
        model = Subscription
        fields = (
            'manufacturer',
            'subscription_id',
            'description',
            'purchase',
            'order',
            'comments',
            'tags',
        )


class LicenseBundleForm(NetBoxModelForm):
    asset = DynamicModelChoiceField(
        queryset=Asset.objects.all(),
        required=False,
        selector=True,
        query_params={'status__n': 'disposed'},
        help_text=_(
            'The device this bundle was purchased for, if purchased per-device (e.g. Palo '
            'Alto). Leave blank for a quantity pool bought against a purchase/order and shared '
            'across many assets (e.g. Cisco NCS) — set Quantity to the pool size instead.'
        ),
    )
    sku = DynamicModelChoiceField(
        queryset=LicenseSKU.objects.filter(license_kind=LicenseKindChoices.BUNDLE),
        selector=True,
        label=_('Bundle SKU'),
        query_params={
            'asset_id': '$asset',
            'license_kind': 'bundle',
        },
        help_text=_('The commercial bundle SKU actually purchased (Bundle-type SKUs only).'),
    )
    purchase = DynamicModelChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        selector=True,
        label=_('Purchase'),
        help_text=_('Purchase this bundle was bought under (optional).'),
    )
    order = DynamicModelChoiceField(
        queryset=Order.objects.all(),
        required=False,
        selector=True,
        query_params={'purchase_id': '$purchase'},
        help_text=_(
            'Order this bundle was bought under (optional). If the order isn\'t known or '
            'doesn\'t apply, just set Purchase above.'
        ),
    )
    comments = CommentField()

    fieldsets = (
        FieldSet('asset', 'sku', 'purchase', 'order', name=_('Bundle')),
        FieldSet('start_date', 'end_date', name=_('Term')),
        FieldSet('quantity', 'do_not_renew', 'notes', 'tags', name=_('Details')),
    )

    class Meta:
        model = LicenseBundle
        fields = (
            'asset',
            'sku',
            'purchase',
            'order',
            'start_date',
            'end_date',
            'quantity',
            'do_not_renew',
            'notes',
            'comments',
            'tags',
        )
        widgets = {
            'start_date': DatePicker(),
            'end_date': DatePicker(),
        }


class AssetLicenseForm(NetBoxModelForm):
    # Pick a subscription (recurring/entitlement-ID licensing), a bundle pool,
    # or a purchase/order (qty-based licensing bought under a PO, no
    # entitlement ID) — whichever is set drives the asset and SKU dropdowns
    # via server-side filters.
    subscription = DynamicModelChoiceField(
        queryset=Subscription.objects.all(),
        required=False,
        selector=True,
        help_text=_('Subscription/entitlement this license is enrolled under, if any.'),
    )
    purchase = DynamicModelChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        selector=True,
        label=_('Purchase'),
        help_text=_('Purchase this license was bought under (optional).'),
    )
    order = DynamicModelChoiceField(
        queryset=Order.objects.all(),
        required=False,
        selector=True,
        query_params={'purchase_id': '$purchase'},
        help_text=_(
            'Order this license was bought under, for licenses with no subscription/entitlement '
            'ID (e.g. a quantity of Cisco licenses). If the order isn\'t known or doesn\'t apply, '
            'just set Purchase above.'
        ),
    )
    bundle = DynamicModelChoiceField(
        queryset=LicenseBundle.objects.all(),
        required=False,
        selector=True,
        query_params={'asset_id': '$asset'},
        label=_('Bundle'),
        help_text=_(
            'Draw this license from a LicenseBundle — either one scoped to this asset (e.g. '
            'Palo Alto) or a shared quantity pool (e.g. Cisco NCS) — so renewal budget and pool '
            'consumption are tracked on the bundle instead of this SKU.'
        ),
    )
    asset = DynamicModelChoiceField(
        queryset=Asset.objects.all(),
        selector=True,
        query_params={
            'subscription_id': '$subscription',
            'order_id': '$order',
            'status__n': 'disposed',
        },
        help_text=_(
            'The device this license is assigned to — required even when the license is drawn '
            'from a shared Subscription or pool Bundle, since this is the record of which device '
            'is using one of those entitlements. Filtered to the selected subscription\'s or '
            'order\'s manufacturer/assets, when set.'
        ),
    )
    sku = DynamicModelChoiceField(
        queryset=LicenseSKU.objects.filter(license_kind=LicenseKindChoices.SUBSCRIPTION),
        selector=True,
        label=_('License SKU'),
        query_params={
            'subscription_id': '$subscription',
            'order_id': '$order',
            'asset_id': '$asset',
            'license_kind': 'subscription',
        },
        help_text=_(
            'Subscription-type SKUs only, filtered to the selected subscription\'s or order\'s '
            'manufacturer, or the asset\'s manufacturer if neither is set.'
        ),
    )
    comments = CommentField()

    fieldsets = (
        FieldSet('subscription', 'purchase', 'order', 'bundle', 'asset', 'sku', name=_('License')),
        FieldSet('start_date', 'end_date', name=_('Term')),
        FieldSet('quantity', 'license_key', 'do_not_renew', 'notes', 'tags', name=_('Details')),
    )

    class Meta:
        model = AssetLicense
        fields = (
            'asset',
            'subscription',
            'purchase',
            'order',
            'bundle',
            'sku',
            'start_date',
            'end_date',
            'quantity',
            'license_key',
            'do_not_renew',
            'notes',
            'comments',
            'tags',
        )
        widgets = {
            'start_date': DatePicker(),
            'end_date': DatePicker(),
        }


class AssetLicenseBulkAssignForm(forms.Form):
    """
    Form used to bulk-assign a license SKU (under a subscription, bundle, or
    purchase/order) to many assets at once. The user picks the subscription/
    bundle/purchase/order, SKU, and term dates, then selects assets from a
    filtered list. One AssetLicense record is created per selected asset.

    All fields accept GET-parameter prefill (e.g. a "+ Assign License" link
    from a Subscription or LicenseBundle detail page can pre-select that
    pool), so the common path is just picking assets + dates.
    """
    subscription = DynamicModelChoiceField(
        queryset=Subscription.objects.all(),
        required=False,
        selector=True,
        help_text=_('Subscription to assign the license under, if any.'),
    )
    bundle = DynamicModelChoiceField(
        queryset=LicenseBundle.objects.all(),
        required=False,
        selector=True,
        label=_('Bundle'),
        help_text=_('Bundle (asset-scoped or quantity pool) to draw this license from, if any.'),
    )
    purchase = DynamicModelChoiceField(
        queryset=Purchase.objects.all(),
        required=False,
        selector=True,
        label=_('Purchase'),
        help_text=_('Purchase to assign the license under (optional).'),
    )
    order = DynamicModelChoiceField(
        queryset=Order.objects.all(),
        required=False,
        selector=True,
        query_params={'purchase_id': '$purchase'},
        help_text=_('Order to assign the license under, for licenses with no subscription ID.'),
    )
    sku = DynamicModelChoiceField(
        queryset=LicenseSKU.objects.all(),
        selector=True,
        label=_('License SKU'),
    )
    start_date = forms.DateField(
        label=_('Start Date'),
        required=False,
        widget=DatePicker(),
        help_text=_('Leave blank to inherit the bundle\'s term, if any.'),
    )
    end_date = forms.DateField(
        label=_('End Date'),
        required=False,
        widget=DatePicker(),
        help_text=_('Leave blank for open-ended, or to inherit the bundle\'s term.'),
    )
    quantity = forms.IntegerField(
        min_value=1,
        initial=1,
        label=_('Quantity per asset'),
    )
    license_key = forms.CharField(
        max_length=128,
        required=False,
        label=_('License Key'),
        help_text=_('Only meaningful when assigning to a single asset with a unique vendor key (e.g. Palo Alto).'),
    )
    assets = DynamicModelChoiceField(
        queryset=Asset.objects.all(),
        selector=True,
        query_params={'status__n': 'disposed'},
        label=_('Assets'),
        help_text=_('Assets to assign this license to. Only assets matching the SKU manufacturer are valid.'),
    )

    def clean(self):
        cleaned = super().clean()
        subscription = cleaned.get('subscription')
        bundle = cleaned.get('bundle')
        order = cleaned.get('order')
        sku = cleaned.get('sku')
        start_date = cleaned.get('start_date')
        end_date = cleaned.get('end_date')

        if subscription and sku:
            if subscription.manufacturer != sku.manufacturer:
                raise forms.ValidationError(
                    _('Subscription manufacturer must match the license SKU manufacturer.')
                )
        if bundle and sku:
            if bundle.sku.manufacturer != sku.manufacturer:
                raise forms.ValidationError(
                    _('Bundle SKU manufacturer must match the license SKU manufacturer.')
                )
        if order and sku:
            if order.manufacturer != sku.manufacturer:
                raise forms.ValidationError(
                    _('Order manufacturer must match the license SKU manufacturer.')
                )
        if start_date and end_date and start_date > end_date:
            raise forms.ValidationError(_('End date must be on or after start date.'))
        return cleaned
