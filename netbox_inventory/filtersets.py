from functools import reduce

import django_filters
from django.contrib.contenttypes.models import ContentType
from django.db.models import Q
from django.utils.translation import gettext as _

from core.models import ObjectType
from dcim.filtersets import DeviceFilterSet, InventoryItemFilterSet, ModuleFilterSet
from dcim.models import (
    Device,
    DeviceRole,
    DeviceType,
    InventoryItem,
    InventoryItemRole,
    Location,
    Manufacturer,
    Module,
    ModuleType,
    Rack,
    RackRole,
    RackType,
    Site,
)
from netbox.filtersets import NetBoxModelFilterSet, PrimaryModelFilterSet
from tenancy.filtersets import ContactModelFilterSet
from tenancy.models import Contact, ContactGroup, Tenant
from utilities import filters
from utilities.filters import ContentTypeFilter, TreeNodeMultipleChoiceFilter

from .choices import (
    AssetAllocationStatusChoices,
    AssetDisposalReasonChoices,
    AssetStatusChoices,
    ContractStatusChoices,
    ContractTypeChoices,
    HardwareKindChoices,
    PurchaseStatusChoices,
    SORValidationStatusChoices,
    SystemOfRecordChoices,
)
from .models import *
from .utils import (
    ASSET_DISPOSED_STATUS,
    get_asset_custom_fields_search_filters,
    include_disposed_default,
    query_located,
)

__all__ = (
    'AssetFilterSet',
    'AssetListFilterSet',
    'AuditFlowFilterSet',
    'AuditFlowPageFilterSet',
    'AuditTrailFilterSet',
    'AuditTrailSourceFilterSet',
    'ContractVendorFilterSet',
    'ContractSKUFilterSet',
    'ContractFilterSet',
    'DeviceAssetFilterSet',
    'HardwareLifecycleFilterSet',
    'InstalledAtLocationFilterSet',
    'InventoryItemAssetFilterSet',
    'InventoryItemGroupFilterSet',
    'InventoryItemTypeFilterSet',
    'ModuleAssetFilterSet',
    'OrderFilterSet',
    'PurchaseFilterSet',
    'SupplierFilterSet',
    'WarrantyTypeFilterSet',
    'LicenseSKUFilterSet',
    'SubscriptionFilterSet',
    'AssetLicenseFilterSet',
    'AssetSystemOfRecordFilterSet',
)


#
# Assets
#


class InventoryItemGroupFilterSet(PrimaryModelFilterSet):
    parent_id = django_filters.ModelMultipleChoiceFilter(
        queryset=InventoryItemGroup.objects.all(),
        label='Parent group (ID)',
    )
    ancestor_id = filters.TreeNodeMultipleChoiceFilter(
        queryset=InventoryItemGroup.objects.all(),
        field_name='parent',
        lookup_expr='in',
        label='Inventory item group (ID)',
    )

    class Meta:
        model = InventoryItemGroup
        fields = (
            'id',
            'name',
            'description',
        )

    def search(self, queryset, name, value):
        query = Q(Q(name__icontains=value) | Q(description__icontains=value))
        return queryset.filter(query)


class InventoryItemTypeFilterSet(PrimaryModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer',
        queryset=Manufacturer.objects.all(),
        label='Manufacturer (ID)',
    )
    manufacturer = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer__slug',
        queryset=Manufacturer.objects.all(),
        label='Manufacturer (slug)',
    )
    inventoryitem_group_id = filters.TreeNodeMultipleChoiceFilter(
        field_name='inventoryitem_group',
        queryset=InventoryItemGroup.objects.all(),
        lookup_expr='in',
        label='Inventory item group (ID)',
    )

    class Meta:
        model = InventoryItemType
        fields = (
            'id',
            'manufacturer_id',
            'manufacturer',
            'model',
            'slug',
            'description',
            'part_number',
            'inventoryitem_group_id',
        )

    def search(self, queryset, name, value):
        query = Q(
            Q(model__icontains=value)
            | Q(part_number__icontains=value)
            | Q(description__icontains=value)
        )
        return queryset.filter(query)


class AssetFilterSet(PrimaryModelFilterSet):
    status = django_filters.MultipleChoiceFilter(
        choices=AssetStatusChoices,
    )
    allocation_status = django_filters.MultipleChoiceFilter(
        choices=AssetAllocationStatusChoices,
    )
    disposal_date = django_filters.DateFromToRangeFilter()
    disposal_reason = django_filters.MultipleChoiceFilter(
        choices=AssetDisposalReasonChoices,
    )
    disposal_reference = django_filters.CharFilter(
        lookup_expr='icontains',
        label='Disposal Reference',
    )
    planned_decommission_date = django_filters.DateFromToRangeFilter()
    exclude_from_lifecycle_planning = django_filters.BooleanFilter()
    # Each sor_* filter matches assets having *any* SOR record that matches;
    # combining them does not require the same record to match both. For
    # per-record queries use the sor-records endpoint instead.
    sor_system = django_filters.MultipleChoiceFilter(
        field_name='sor_records__system',
        choices=SystemOfRecordChoices,
        distinct=True,
        label=_('System of record'),
    )
    sor_record_id = filters.MultiValueCharFilter(
        field_name='sor_records__record_id',
        distinct=True,
        label=_('SOR ID'),
    )
    sor_validation_status = django_filters.MultipleChoiceFilter(
        field_name='sor_records__validation_status',
        choices=SORValidationStatusChoices,
        distinct=True,
        label=_('SOR validation status'),
    )
    kind = filters.MultiValueCharFilter(
        method='filter_kind',
        label='Type of hardware',
    )
    manufacturer_id = filters.MultiValueCharFilter(
        method='filter_manufacturer',
        label='Manufacturer (ID)',
    )
    manufacturer_name = filters.MultiValueCharFilter(
        method='filter_manufacturer',
        label='Manufacturer (name)',
    )
    device = filters.MultiValueCharFilter(
        field_name='device__name',
        lookup_expr='iexact',
        label='Device (name)',
    )
    device_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device',
        queryset=Device.objects.all(),
        label='Device (ID)',
    )
    device_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device_type',
        queryset=DeviceType.objects.all(),
        label='Device type (ID)',
    )
    device_type = filters.MultiValueCharFilter(
        field_name='device_type__slug',
        lookup_expr='iexact',
        label='Device type (slug)',
    )
    device_type_model = filters.MultiValueCharFilter(
        field_name='device_type__model',
        lookup_expr='icontains',
        label='Device type (model)',
    )
    device_role_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device__role',
        queryset=DeviceRole.objects.all(),
        label='Device role (ID)',
    )
    device_role = filters.MultiValueCharFilter(
        field_name='device__role__slug',
        lookup_expr='iexact',
        label='Device role (slug)',
    )
    module_id = django_filters.ModelMultipleChoiceFilter(
        field_name='module',
        queryset=Module.objects.all(),
        label='Module (ID)',
    )
    module_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='module_type',
        queryset=ModuleType.objects.all(),
        label='Module type (ID)',
    )
    module_type_model = filters.MultiValueCharFilter(
        field_name='module_type__model',
        lookup_expr='icontains',
        label='Module type (model)',
    )
    inventoryitem = filters.MultiValueCharFilter(
        field_name='inventoryitem__name',
        lookup_expr='iexact',
        label='Inventory item (name)',
    )
    inventoryitem_id = django_filters.ModelMultipleChoiceFilter(
        field_name='inventoryitem',
        queryset=InventoryItem.objects.all(),
        label='Inventory item (ID)',
    )
    inventoryitem_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='inventoryitem_type',
        queryset=InventoryItemType.objects.all(),
        label='Inventory item type (ID)',
    )
    inventoryitem_type = filters.MultiValueCharFilter(
        field_name='inventoryitem_type__slug',
        lookup_expr='iexact',
        label='Inventory item type (slug)',
    )
    inventoryitem_type_model = filters.MultiValueCharFilter(
        field_name='inventoryitem_type__model',
        lookup_expr='icontains',
        label='Inventory item type (model)',
    )
    inventoryitem_group_id = filters.TreeNodeMultipleChoiceFilter(
        field_name='inventoryitem_type__inventoryitem_group',
        queryset=InventoryItemGroup.objects.all(),
        lookup_expr='in',
        label='Inventory item group (ID)',
    )
    inventoryitem_group_name = filters.MultiValueCharFilter(
        field_name='inventoryitem_type__inventoryitem_group__name',
        lookup_expr='icontains',
        label='Inventory item group (name)',
    )
    inventoryitem_role_id = django_filters.ModelMultipleChoiceFilter(
        field_name='inventoryitem__role',
        queryset=InventoryItemRole.objects.all(),
        label='Inventory item role (ID)',
    )
    inventoryitem_role = filters.MultiValueCharFilter(
        field_name='inventoryitem__role__slug',
        lookup_expr='iexact',
        label='Inventory item role (slug)',
    )
    rack = filters.MultiValueCharFilter(
        field_name='rack__name',
        lookup_expr='iexact',
        label='Rack (name)',
    )
    rack_id = django_filters.ModelMultipleChoiceFilter(
        field_name='rack',
        queryset=Rack.objects.all(),
        label='Rack (ID)',
    )
    rack_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='rack_type',
        queryset=RackType.objects.all(),
        label='Rack type (ID)',
    )
    rack_type = filters.MultiValueCharFilter(
        field_name='rack_type__slug',
        lookup_expr='iexact',
        label='Rack type (slug)',
    )
    rack_type_model = filters.MultiValueCharFilter(
        field_name='rack_type__model',
        lookup_expr='icontains',
        label='Rack type (model)',
    )
    rack_role_id = django_filters.ModelMultipleChoiceFilter(
        field_name='rack__role',
        queryset=RackRole.objects.all(),
        label='Rack role (ID)',
    )
    rack_role = filters.MultiValueCharFilter(
        field_name='rack__role__slug',
        lookup_expr='iexact',
        label='Rack role (slug)',
    )
    is_assigned = django_filters.BooleanFilter(
        method='filter_is_assigned',
        label='Is assigned to hardware',
    )
    tenant_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='tenant',
        label='Tenant (ID)',
    )
    tenant = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='tenant__slug',
        to_field_name='slug',
        label='Tenant (slug)',
    )
    tenant_name = filters.MultiValueCharFilter(
        field_name='tenant__name',
        lookup_expr='icontains',
        label='Tenant (name)',
    )
    contact_group_id = django_filters.ModelMultipleChoiceFilter(
        queryset=ContactGroup.objects.all(),
        field_name='contact__groups',
        label='Contact Group (ID)',
    )
    contact_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Contact.objects.all(),
        field_name='contact',
        label='Contact (ID)',
    )
    owning_tenant_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='owning_tenant',
        label='Owning tenant (ID)',
    )
    owning_tenant = django_filters.ModelMultipleChoiceFilter(
        queryset=Tenant.objects.all(),
        field_name='owning_tenant__slug',
        to_field_name='slug',
        label='Owning tenant (slug)',
    )
    owning_tenant_name = filters.MultiValueCharFilter(
        field_name='owning_tenant__name',
        lookup_expr='icontains',
        label='Owning tenant (name)',
    )
    order_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Order.objects.all(),
        field_name='order',
        label='Order (ID)',
    )
    order = django_filters.CharFilter(
        field_name='order__name',
        lookup_expr='iexact',
        label='Order (name)',
    )
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Purchase.objects.all(),
        field_name='purchase',
        label='Purchase (ID)',
    )
    purchase = django_filters.CharFilter(
        field_name='purchase__name',
        lookup_expr='iexact',
        label='Purchase (name)',
    )
    supplier_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Supplier.objects.all(),
        field_name='purchase__supplier',
        label='Supplier (ID)',
    )
    supplier = django_filters.CharFilter(
        field_name='purchase__supplier__name',
        lookup_expr='iexact',
        label='Supplier (name)',
    )
    vendor_ship_date = django_filters.DateFromToRangeFilter()
    warranty_start = django_filters.DateFromToRangeFilter()
    warranty_end = django_filters.DateFromToRangeFilter()
    purchase_date = django_filters.DateFromToRangeFilter(
        field_name='purchase__date',
    )
    support_state = django_filters.MultipleChoiceFilter(choices=Asset._meta.get_field("support_state").choices)
    support_reason = django_filters.MultipleChoiceFilter(choices=Asset._meta.get_field("support_reason").choices)
    support_source = django_filters.MultipleChoiceFilter(choices=Asset._meta.get_field("support_source").choices)
    storage_site_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Site.objects.all(),
        field_name='storage_location__site',
        label='Storage site (ID)',
    )
    installed_site_override_id = django_filters.ModelMultipleChoiceFilter(
        field_name='installed_site_override',
        queryset=Site.objects.all(),
        label='Installed site override (ID)',
    )
    storage_location_id = TreeNodeMultipleChoiceFilter(
        queryset=Location.objects.all(),
        field_name='storage_location',
        lookup_expr='in',
        label='Storage location (ID)',
    )
    installed_site_slug = filters.MultiValueCharFilter(
        method='filter_installed_site_slug',
        label='Installed site (slug)',
    )
    installed_site_id = filters.MultiValueCharFilter(
        method='filter_installed',
        field_name='site',
        label='Installed site (ID)',
    )
    installed_location_id = filters.MultiValueCharFilter(
        method='filter_installed',
        field_name='location',
        label='Installed location (ID)',
    )
    installed_rack_id = filters.MultiValueCharFilter(
        method='filter_installed',
        field_name='rack',
        label='Installed rack (ID)',
    )
    installed_device_id = filters.MultiValueCharFilter(
        method='filter_installed_device',
        field_name='id',
        label='Installed device (ID)',
    )
    installed_device_name = filters.MultiValueCharFilter(
        method='filter_installed_device',
        field_name='name',
        label='Installed device (name)',
    )
    located_site_id = filters.MultiValueCharFilter(
        method='filter_located',
        field_name='site',
        label='Located site (ID)',
    )
    located_location_id = filters.MultiValueCharFilter(
        method='filter_located',
        field_name='location',
        label='Located location (ID)',
    )
    tenant_any_id = filters.MultiValueCharFilter(
        method='filter_tenant_any',
        field_name='id',
        label='Any tenant (slug)',
    )
    tenant_any = filters.MultiValueCharFilter(
        method='filter_tenant_any',
        field_name='slug',
        label='Any tenant (slug)',
    )
    contract_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Contract.objects.all(),
        field_name="contract",
        label="Contract (ID)",
    )
    subscription_id = django_filters.NumberFilter(
        method='filter_by_subscription',
        label='Subscription (ID)',
    )
    installed_at_id = django_filters.ModelMultipleChoiceFilter(
        field_name='installed_at',
        queryset=InstalledAtLocation.objects.all(),
        label='Installed-At Location (ID)',
    )
    installed_at_mismatch = django_filters.BooleanFilter(
        method='filter_installed_at_mismatch',
        label='Vendor location mismatch',
    )

    class Meta:
        model = Asset
        fields = ('id', 'name', 'serial', 'asset_tag', 'description',
                  'allocation_status', 'disposal_date', 'disposal_reason', 'disposal_reference')

    def search(self, queryset, name, value):
        query = (
            Q(id__contains=value)
            | Q(serial__icontains=value)
            | Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(asset_tag__icontains=value)
            | Q(device_type__model__icontains=value)
            | Q(module_type__model__icontains=value)
            | Q(inventoryitem_type__model__icontains=value)
            | Q(rack_type__model__icontains=value)
            | Q(device__name__icontains=value)
            | Q(inventoryitem__name__icontains=value)
            | Q(rack__name__icontains=value)
            | Q(order__name__icontains=value)
            | Q(purchase__name__icontains=value)
            | Q(purchase__supplier__name__icontains=value)
            | Q(tenant__name__icontains=value)
            | Q(owning_tenant__name__icontains=value)
            | Q(contract__contract_id__icontains=value)
            | Q(disposal_reference__icontains=value)
        )
        custom_field_filters = get_asset_custom_fields_search_filters()
        for custom_field_filter in custom_field_filters:
            query |= Q(**{custom_field_filter: value})

        return queryset.filter(query)

    def filter_kind(self, queryset, name, value):
        query = None
        for kind in HardwareKindChoices.values():
            if kind in value:
                q = Q(**{f'{kind}_type__isnull': False})
                if query:
                    query = query | q
                else:
                    query = q
        if query:
            return queryset.filter(query)
        else:
            return queryset

    def filter_manufacturer(self, queryset, name, value):
        if name == 'manufacturer_id':
            return queryset.filter(
                Q(device_type__manufacturer__in=value)
                | Q(module_type__manufacturer__in=value)
                | Q(inventoryitem_type__manufacturer__in=value)
            )
        elif name == 'manufacturer_name':
            # OR for every passed value and for all hardware types
            q = Q()
            for v in value:
                q |= Q(device_type__manufacturer__name__icontains=v)
                q |= Q(module_type__manufacturer__name__icontains=v)
                q |= Q(inventoryitem_type__manufacturer__name__icontains=v)
            return queryset.filter(q)

    def filter_by_subscription(self, queryset, name, value):
        """
        Filter assets by a subscription's manufacturer (always) and the
        subscription's linked order (when one exists).  Used by the
        AssetLicense add/edit form to narrow the asset dropdown.
        """
        try:
            sub = Subscription.objects.select_related('manufacturer', 'order').get(pk=value)
        except Subscription.DoesNotExist:
            return queryset.none()

        # Always restrict to the subscription's manufacturer
        queryset = queryset.filter(
            Q(device_type__manufacturer=sub.manufacturer)
            | Q(module_type__manufacturer=sub.manufacturer)
            | Q(inventoryitem_type__manufacturer=sub.manufacturer)
        )

        # Additionally restrict to the linked order when one is set
        if sub.order_id:
            queryset = queryset.filter(order=sub.order)

        return queryset

    def filter_is_assigned(self, queryset, name, value):
        if value:
            return queryset.filter(
                Q(device__isnull=False)
                | Q(module__isnull=False)
                | Q(inventoryitem__isnull=False)
                | Q(rack__isnull=False)
            )
        else:
            return queryset.filter(
                Q(device__isnull=True)
                & Q(module__isnull=True)
                & Q(inventoryitem__isnull=True)
                & Q(rack__isnull=True)
            )

    def filter_installed(self, queryset, name, value):
        return query_located(queryset, name, value, assets_shown='installed')

    def filter_installed_site_slug(self, queryset, name, value):
        return query_located(queryset, 'site__slug', value, assets_shown='installed')

    def filter_installed_device(self, queryset, name, value):
        return query_located(queryset, name, value, assets_shown='installed')

    def filter_located(self, queryset, name, value):
        return query_located(queryset, name, value)

    def filter_tenant_any(self, queryset, name, value):
        # filter OR for owning_tenant and tenant fields
        if name == 'slug':
            q_list = (
                Q(tenant__slug__iexact=n) | Q(owning_tenant__slug__iexact=n) for n in value
            )
        elif name == 'id':
            q_list = (Q(tenant__pk=n) | Q(owning_tenant__pk=n) for n in value)
        q_list = reduce(lambda a, b: a | b, q_list)
        return queryset.filter(q_list)

    def filter_installed_at_mismatch(self, queryset, name, value):
        """
        Filter assets whose resolvable current site is not accounted for by
        their vendor installed_at location. Mirrors Asset.installed_at_mismatch:

        - the effective current site follows the current_site rollup
          (device.site > installed_site_override > rack.site > storage_location.site);
        - a mismatch is any asset with an installed_at and a resolvable current
          site where that site is not among the installed_at location's linked
          sites -- including installed_at locations that have no linked sites at
          all.
        """
        from django.db.models import Exists, OuterRef
        from django.db.models.functions import Coalesce

        through = InstalledAtLocation.sites.through
        annotated = queryset.annotate(
            _effective_site_id=Coalesce(
                'device__site_id',
                'installed_site_override_id',
                'rack__site_id',
                'storage_location__site_id',
            )
        )
        site_linked = through.objects.filter(
            installedatlocation_id=OuterRef('installed_at_id'),
            site_id=OuterRef('_effective_site_id'),
        )
        mismatched_pks = (
            annotated
            .filter(installed_at__isnull=False, _effective_site_id__isnull=False)
            .exclude(Exists(site_linked))
            .values_list('pk', flat=True)
        )

        if value:
            return queryset.filter(pk__in=mismatched_pks)
        else:
            return queryset.exclude(pk__in=mismatched_pks)


class AssetListFilterSet(AssetFilterSet):
    """
    Asset filterset for the UI list (and its bulk edit/delete "select all"),
    which hides disposed assets unless asked for. The API keeps using
    AssetFilterSet, so integrations still see every asset by default.

    Disposed assets are included when any of these are true:
      * include_disposed=true
      * the request filters on status (status / status__n / ...)
      * the request has a quick search (q), so disposed assets stay findable
      * include_disposed is absent and the user's preference (or the
        include_disposed_assets plugin setting) says to include them
    include_disposed=false always hides them, overriding the preference.
    """
    include_disposed = django_filters.BooleanFilter(
        method='filter_include_disposed',
        label=_('Include disposed assets'),
    )

    def filter_include_disposed(self, queryset, name, value):
        # Applied in filter_queryset(), since the default depends on the
        # other params and the user's preference.
        return queryset

    def _include_disposed(self):
        data = self.data or {}
        explicit = data.get('include_disposed')
        if explicit not in (None, ''):
            return str(explicit).lower() in ('true', '1', 'on', 'yes')
        if any(key == 'status' or key.startswith('status__') for key in data):
            return True
        if data.get('q'):
            return True
        return include_disposed_default(getattr(self, 'request', None))

    def filter_queryset(self, queryset):
        queryset = super().filter_queryset(queryset)
        if not self._include_disposed():
            queryset = queryset.exclude(status=ASSET_DISPOSED_STATUS)
        return queryset


class InstalledAtLocationFilterSet(PrimaryModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer',
        queryset=Manufacturer.objects.all(),
        label='Manufacturer (ID)',
    )
    site_id = django_filters.ModelMultipleChoiceFilter(
        field_name='sites',
        queryset=Site.objects.all(),
        label='NetBox Site (ID)',
    )
    customer_name = django_filters.CharFilter(lookup_expr='icontains', label='Customer Name')
    country = django_filters.CharFilter(lookup_expr='icontains', label='Country')
    city = django_filters.CharFilter(lookup_expr='icontains', label='City')
    state = django_filters.CharFilter(lookup_expr='icontains', label='State / Region')

    class Meta:
        model = InstalledAtLocation
        fields = ('id', 'vendor_site_id', 'customer_name', 'address', 'city', 'state', 'country', 'postcode')

    def search(self, queryset, name, value):
        return queryset.filter(
            Q(vendor_site_id__icontains=value)
            | Q(customer_name__icontains=value)
            | Q(address__icontains=value)
            | Q(city__icontains=value)
            | Q(country__icontains=value)
            | Q(manufacturer__name__icontains=value)
            | Q(sites__name__icontains=value)
        ).distinct()


class HasAssetFilterMixin(NetBoxModelFilterSet):
    has_asset_assigned = django_filters.BooleanFilter(
        method='_has_asset_assigned',
        label='Has an asset assigned',
    )

    def _has_asset_assigned(self, queryset, name, value):
        params = Q(assigned_asset__isnull=False)
        if value:
            return queryset.filter(params)
        return queryset.exclude(params)


class DeviceAssetFilterSet(HasAssetFilterMixin, DeviceFilterSet):
    pass


class ModuleAssetFilterSet(HasAssetFilterMixin, ModuleFilterSet):
    pass


class InventoryItemAssetFilterSet(HasAssetFilterMixin, InventoryItemFilterSet):
    pass


#
# Contracts
#

class ContractVendorFilterSet(NetBoxModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer',
        queryset=Manufacturer.objects.all(),
        label=_('Manufacturer (ID)'),
    )
    manufacturer = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer__slug',
        queryset=Manufacturer.objects.all(),
        to_field_name='slug',
        label=_('Manufacturer (slug)'),
    )

    class Meta:
        model = ContractVendor
        fields = ('id', 'q', 'name', )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        qs_filter = (
            Q(name__icontains=value) |
            Q(manufacturer__name__icontains=value)
        )
        return queryset.filter(qs_filter).distinct()


class ContractSKUFilterSet(NetBoxModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer',
        queryset=Manufacturer.objects.all(),
        label=_('Manufacturer (ID)'),
    )
    manufacturer = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer__slug',
        queryset=Manufacturer.objects.all(),
        to_field_name='slug',
        label=_('Manufacturer (slug)'),
    )
    contract_id = django_filters.NumberFilter(
        method="filter_contract_id",
        label=_("Contract (ID)"),
    )
    asset_id = django_filters.NumberFilter(
        method="filter_asset_id",
        label=_("Asset (ID)"),
    )

    class Meta:
        model = ContractSKU
        fields = ('id', 'q', 'sku', 'contract_id', 'asset_id')

    def filter_contract_id(self, queryset, name, value):
        """Filter SKUs to those matching the selected contract's type."""
        contract = Contract.objects.filter(pk=value).only("contract_type").first()
        if not contract:
            return queryset.none()
        return queryset.filter(contract_type=contract.contract_type)

    def filter_asset_id(self, queryset, name, value):
        """Filter SKUs to those matching the manufacturer of the selected asset."""
        from .models import Asset
        asset = Asset.objects.filter(pk=value).select_related(
            'device_type__manufacturer'
        ).first()
        if not asset or not asset.device_type_id:
            return queryset
        manufacturer = asset.device_type.manufacturer
        return queryset.filter(manufacturer=manufacturer)

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        qs_filter = (
            Q(sku__icontains=value) |
            Q(manufacturer__name__icontains=value)
        )
        return queryset.filter(qs_filter).distinct()


class ContractFilterSet(NetBoxModelFilterSet):
    vendor_id = django_filters.ModelMultipleChoiceFilter(
        field_name='vendor',
        queryset=ContractVendor.objects.all(),
        label=_('Vendor (ID)'),
    )
    vendor = django_filters.ModelMultipleChoiceFilter(
        field_name='vendor__name',
        queryset=ContractVendor.objects.all(),
        to_field_name='name',
        label=_('Vendor (Name)'),
    )
    contract_type = django_filters.MultipleChoiceFilter(
        choices=ContractTypeChoices,
    )
    status = django_filters.MultipleChoiceFilter(
        choices=ContractStatusChoices,
    )
    start_date = django_filters.DateFromToRangeFilter()
    end_date = django_filters.DateFromToRangeFilter()
    renewal_date = django_filters.DateFromToRangeFilter()
    is_active = django_filters.BooleanFilter(
        method='filter_is_active',
        label='Is currently active',
    )
    is_expired = django_filters.BooleanFilter(
        method='filter_is_expired',
        label='Is expired',
    )
    needs_renewal = django_filters.BooleanFilter(
        method='filter_needs_renewal',
        label='Needs renewal',
    )
    asset_id = django_filters.NumberFilter(
        method='filter_asset_id',
        label=_('Asset (ID)'),
    )
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchases',
        queryset=Purchase.objects.all(),
        label=_('Purchase (ID)'),
    )

    class Meta:
        model = Contract
        fields = (
            'id',
            'contract_id',
            'vendor',
            'contract_type',
            'status',
            'start_date',
            'end_date',
            'renewal_date',
            'description',
            'asset_id',
        )

    def search(self, queryset, name, value):
        query = Q(
            Q(contract_id__icontains=value)
            | Q(description__icontains=value)
            | Q(vendor__name__icontains=value)
        )
        return queryset.filter(query)

    def filter_is_active(self, queryset, name, value):
        from datetime import date
        today = date.today()
        if value:
            return queryset.filter(start_date__lte=today, end_date__gte=today)
        else:
            return queryset.exclude(start_date__lte=today, end_date__gte=today)

    def filter_is_expired(self, queryset, name, value):
        from datetime import date
        today = date.today()
        if value:
            return queryset.filter(end_date__lt=today)
        else:
            return queryset.exclude(end_date__lt=today)

    def filter_needs_renewal(self, queryset, name, value):
        from datetime import date
        today = date.today()
        if value:
            return queryset.filter(renewal_date__lte=today).exclude(renewal_date__isnull=True)
        else:
            return queryset.exclude(renewal_date__lte=today).filter(renewal_date__isnull=False)

    def filter_asset_id(self, queryset, name, value):
        """
        Filter contracts to those whose vendor's manufacturer matches the asset's
        device type manufacturer. Contracts with no vendor or vendor with no
        manufacturer are included (unset = applies to all).
        """
        from .models import Asset
        asset = Asset.objects.filter(pk=value).select_related(
            'device_type__manufacturer'
        ).first()
        if not asset or not asset.device_type_id:
            return queryset
        manufacturer = asset.device_type.manufacturer
        return queryset.filter(
            Q(vendor__manufacturer=manufacturer) | Q(vendor__manufacturer__isnull=True)
        )


class ContractAssignmentFilterSet(NetBoxModelFilterSet):
    contract_id = django_filters.ModelMultipleChoiceFilter(
        field_name='contract',
        queryset=Contract.objects.all(),
        label=_('Contract'),
    )
    contract = django_filters.ModelMultipleChoiceFilter(
        field_name='contract__contract_id',
        queryset=Contract.objects.all(),
        to_field_name='contract_id',
        label=_('Contract'),
    )
    sku_id = django_filters.ModelMultipleChoiceFilter(
        field_name='sku',
        queryset=ContractSKU.objects.all(),
        label=_('SKU'),
    )
    sku = django_filters.ModelMultipleChoiceFilter(
        field_name='sku__sku',
        queryset=ContractSKU.objects.all(),
        to_field_name='sku',
        label=_('SKU'),
    )
    asset_id = django_filters.ModelMultipleChoiceFilter(
        field_name='asset',
        queryset=Asset.objects.all(),
        label=_('Asset (ID)'),
    )
    asset = django_filters.ModelMultipleChoiceFilter(
        field_name='asset__name',
        queryset=Asset.objects.all(),
        to_field_name='name',
        label=_('Asset (name)'),
    )
    asset_status = django_filters.ModelMultipleChoiceFilter(
        field_name='asset__status',
        queryset=Asset.objects.all(),
        to_field_name='status',
        label=_('Asset Status'),
    )

    class Meta:
        model = ContractAssignment
        fields = ('id', 'q', 'end_date')


    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        qs_filter = (
            Q(contract__contract_id__icontains=value) |
            Q(contract__vendor__name__icontains=value) |
            Q(sku__sku__icontains=value) |
            Q(asset__name__icontains=value)
        )
        return queryset.filter(qs_filter).distinct()

#
# Purchases
#


class SupplierFilterSet(PrimaryModelFilterSet, ContactModelFilterSet):
    class Meta:
        model = Supplier
        fields = (
            'id',
            'name',
            'slug',
            'description',
        )

    def search(self, queryset, name, value):
        query = Q(
            Q(name__icontains=value)
            | Q(slug__icontains=value)
            | Q(description__icontains=value)
        )
        return queryset.filter(query)


class PurchaseFilterSet(PrimaryModelFilterSet):
    supplier_id = django_filters.ModelMultipleChoiceFilter(
        field_name='supplier',
        queryset=Supplier.objects.all(),
        label='Supplier (ID)',
    )
    status = django_filters.MultipleChoiceFilter(
        choices=PurchaseStatusChoices,
    )
    date = django_filters.DateFromToRangeFilter()
    contact_group_id = django_filters.ModelMultipleChoiceFilter(
        queryset=ContactGroup.objects.all(),
        field_name='contact__groups',
        label='Contact Group (ID)',
    )
    contact_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Contact.objects.all(),
        field_name='contact',
        label='Contact (ID)',
    )
    contract_id = django_filters.ModelMultipleChoiceFilter(
        field_name='contracts',
        queryset=Contract.objects.all(),
        label='Contract (ID)',
    )

    class Meta:
        model = Purchase
        fields = ('id', 'supplier', 'name', 'date', 'description')

    def search(self, queryset, name, value):
        query = Q(
            Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(supplier__name__icontains=value)
        )
        return queryset.filter(query)


class OrderFilterSet(PrimaryModelFilterSet):
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchase',
        queryset=Purchase.objects.all(),
        label='Purchase (ID)',
    )
    supplier_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchase__supplier',
        queryset=Supplier.objects.all(),
        label='Supplier (ID)',
    )
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        queryset=Manufacturer.objects.all(),
        field_name='manufacturer',
        label='Manufacturer (ID)',
    )

    class Meta:
        model =Order
        fields = (
            'id',
            'name',
            'manufacturer',
            'description',
            'purchase',
        )

    def search(self, queryset, name, value):
        query = Q(
            Q(name__icontains=value)
            | Q(description__icontains=value)
            | Q(purchase__name__icontains=value)
            | Q(purchase__supplier__name__icontains=value)
            | Q(manufacturer__name__icontains=value)
        )
        return queryset.filter(query)


#
# Audit
#


class BaseFlowFilterSet(PrimaryModelFilterSet):
    """
    Internal base filterset class for audit flow models.
    """

    object_type_id = django_filters.ModelMultipleChoiceFilter(
        queryset=ObjectType.objects.public(),
    )
    object_type = ContentTypeFilter()

    class Meta:
        fields = (
            'id',
            'name',
            'description',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(name__icontains=value) | Q(description__icontains=value)
        )


class AuditFlowPageFilterSet(BaseFlowFilterSet):
    assigned_flow_id = django_filters.ModelMultipleChoiceFilter(
        queryset=AuditFlow.objects.all(),
        field_name='assigned_flows',
        label=_('Assigned Audit Flow (ID)'),
    )

    class Meta(BaseFlowFilterSet.Meta):
        model = AuditFlowPage
        fields = BaseFlowFilterSet.Meta.fields + ('assigned_flow_id',)


class AuditFlowFilterSet(BaseFlowFilterSet):
    page_id = django_filters.ModelMultipleChoiceFilter(
        queryset=AuditFlowPage.objects.all(),
        field_name='pages',
        label=_('Audit Flow Page (ID)'),
    )

    class Meta(BaseFlowFilterSet.Meta):
        model = AuditFlow
        fields = BaseFlowFilterSet.Meta.fields + (
            'enabled',
            'page_id',
        )


class AuditTrailSourceFilterSet(PrimaryModelFilterSet):
    class Meta:
        model = AuditTrailSource
        fields = (
            'id',
            'name',
            'slug',
            'description',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(name__icontains=value)
            | Q(slug__icontains=value)
            | Q(description__icontains=value)
        )


class AuditTrailFilterSet(NetBoxModelFilterSet):
    # Disable inherited filters for nonexistent fields.
    tag = None
    tag_id = None

    object_type = ContentTypeFilter()
    source_id = django_filters.ModelMultipleChoiceFilter(
        queryset=AuditTrailSource.objects.all(),
        label='Source (ID)',
    )
    source = django_filters.ModelMultipleChoiceFilter(
        field_name='source__slug',
        queryset=AuditTrailSource.objects.all(),
        to_field_name='slug',
        label=_('Source (slug)'),
    )

    class Meta:
        model = AuditTrail
        fields = (
            'id',
            'object_type_id',
            'object_id',
        )


class HardwareLifecycleFilterSet(NetBoxModelFilterSet):
    assigned_object_type_id = django_filters.ModelMultipleChoiceFilter(
        queryset=ContentType.objects.all()
    )
    device_type = django_filters.ModelMultipleChoiceFilter(
        field_name='device_type__model',
        queryset=DeviceType.objects.all(),
        to_field_name='model',
        label=_('Device Type (Model)'),
        method='filter_types',
    )
    device_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='device_type',
        queryset=DeviceType.objects.all(),
        label=_('Device Type'),
        method='filter_types',
    )
    module_type = django_filters.ModelMultipleChoiceFilter(
        field_name='module_type__model',
        queryset=ModuleType.objects.all(),
        to_field_name='model',
        label=_('Module Type (Model)'),
        method='filter_types',
    )
    module_type_id = django_filters.ModelMultipleChoiceFilter(
        field_name='module_type',
        queryset=ModuleType.objects.all(),
        label=_('Module Type'),
        method='filter_types',
    )

    class Meta:
        model = HardwareLifecycle
        fields = (
            'id',
            'assigned_object_type_id',
            'assigned_object_id',
            'end_of_sale',
            'end_of_maintenance',
            'end_of_security',
            'end_of_support',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset

        # HardwareLifecycle has no direct device_type/module_type fields — it's linked via
        # the assigned_object generic FK, so matching device/module types has to be resolved
        # to concrete pks first, then filtered against assigned_object_type/assigned_object_id.
        device_type_ct = ContentType.objects.get_for_model(DeviceType)
        module_type_ct = ContentType.objects.get_for_model(ModuleType)
        matching_device_type_ids = DeviceType.objects.filter(
            model__icontains=value
        ).values_list('pk', flat=True)
        matching_module_type_ids = ModuleType.objects.filter(
            model__icontains=value
        ).values_list('pk', flat=True)

        qs_filter = (
            Q(assigned_object_type=device_type_ct, assigned_object_id__in=matching_device_type_ids)
            | Q(assigned_object_type=module_type_ct, assigned_object_id__in=matching_module_type_ids)
            | Q(description__icontains=value)
            | Q(comments__icontains=value)
        )
        return queryset.filter(qs_filter).distinct()

    def filter_types(self, queryset, name, value):
        if not value:
            return queryset

        # Same underlying issue as search() above: HardwareLifecycle has no direct
        # device_type/module_type fields, only the assigned_object generic FK. `name` here
        # is the filter's field_name ('device_type', 'device_type__model', 'module_type', or
        # 'module_type__model' depending on which of the four filters triggered this), and
        # `value` is always a queryset/list of resolved DeviceType or ModuleType instances.
        if name.startswith('device_type'):
            content_type = ContentType.objects.get_for_model(DeviceType)
        else:
            content_type = ContentType.objects.get_for_model(ModuleType)

        return queryset.filter(
            assigned_object_type=content_type,
            assigned_object_id__in=[obj.pk for obj in value],
        )


class WarrantyTypeFilterSet(NetBoxModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name="manufacturer",
        queryset=Manufacturer.objects.all(),
        label="Manufacturer (ID)",
    )
    q = django_filters.CharFilter(method="search", label="Search")

    class Meta:
        model = WarrantyType
        fields = ("manufacturer_id", "sku")

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(sku__icontains=value)
            | Q(name__icontains=value)
            | Q(description__icontains=value)
        )


class LicenseSKUFilterSet(NetBoxModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name="manufacturer",
        queryset=Manufacturer.objects.all(),
        label="Manufacturer (ID)",
    )
    subscription_id = django_filters.NumberFilter(
        method='filter_by_subscription',
        label='Subscription (ID)',
    )
    order_id = django_filters.NumberFilter(
        method='filter_by_order',
        label='Order (ID)',
    )
    asset_id = django_filters.NumberFilter(
        method='filter_by_asset',
        label='Asset (ID)',
    )
    q = django_filters.CharFilter(method="search", label="Search")

    class Meta:
        model = LicenseSKU
        fields = ("manufacturer_id", "license_kind", "sku", "is_enterprise_wide")

    def filter_by_subscription(self, queryset, name, value):
        """Filter SKUs to the manufacturer of the given subscription."""
        try:
            sub = Subscription.objects.select_related('manufacturer').get(pk=value)
        except Subscription.DoesNotExist:
            return queryset.none()
        return queryset.filter(manufacturer=sub.manufacturer)

    def filter_by_order(self, queryset, name, value):
        """Filter SKUs to the manufacturer of the given order."""
        try:
            order = Order.objects.select_related('manufacturer').get(pk=value)
        except Order.DoesNotExist:
            return queryset.none()
        return queryset.filter(manufacturer=order.manufacturer)

    def filter_by_asset(self, queryset, name, value):
        """
        Filter SKUs to the manufacturer of the given asset's hardware type
        (device/module/inventory item/rack type). Covers the case where a
        license is being assigned straight to an asset with no subscription
        or order selected.
        """
        from .models import Asset
        asset = Asset.objects.filter(pk=value).select_related(
            'device_type__manufacturer',
            'module_type__manufacturer',
            'inventoryitem_type__manufacturer',
            'rack_type__manufacturer',
        ).first()
        if not asset or not asset.hardware_type:
            return queryset.none()
        return queryset.filter(manufacturer=asset.hardware_type.manufacturer)

    def search(self, queryset, name, value):
        if not value:
            return queryset
        return queryset.filter(
            Q(sku__icontains=value) | Q(name__icontains=value)
        )


class SubscriptionFilterSet(NetBoxModelFilterSet):
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='manufacturer',
        queryset=Manufacturer.objects.all(),
        label=_('Manufacturer (ID)'),
    )
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchase',
        queryset=Purchase.objects.all(),
        label=_('Purchase (ID)'),
    )
    order_id = django_filters.ModelMultipleChoiceFilter(
        field_name='order',
        queryset=Order.objects.all(),
        label=_('Order (ID)'),
    )
    q = django_filters.CharFilter(method='search', label=_('Search'))

    class Meta:
        model = Subscription
        fields = ('id', 'manufacturer_id', 'purchase_id', 'order_id', 'subscription_id')

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(subscription_id__icontains=value)
            | Q(description__icontains=value)
            | Q(manufacturer__name__icontains=value)
        )


def _license_active_q(today):
    """
    Q covering AssetLicense/LicenseBundle rows considered 'active' as of
    today — mirrors the is_active property shared by both models (an unset
    start_date counts as already started; an unset end_date as open-ended).
    """
    return (
        (Q(start_date__isnull=True) | Q(start_date__lte=today))
        & (Q(end_date__isnull=True) | Q(end_date__gte=today))
    )


class LicenseBundleFilterSet(NetBoxModelFilterSet):
    asset_id = django_filters.ModelMultipleChoiceFilter(
        field_name='asset',
        queryset=Asset.objects.all(),
        method='filter_asset',
        label=_('Asset (ID)'),
    )
    sku_id = django_filters.ModelMultipleChoiceFilter(
        field_name='sku',
        queryset=LicenseSKU.objects.all(),
        label=_('Bundle SKU (ID)'),
    )
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchase',
        queryset=Purchase.objects.all(),
        label=_('Purchase (ID)'),
    )
    order_id = django_filters.ModelMultipleChoiceFilter(
        field_name='order',
        queryset=Order.objects.all(),
        label=_('Order (ID)'),
    )
    is_pool = django_filters.BooleanFilter(
        field_name='asset',
        lookup_expr='isnull',
        label=_('Is a quantity pool (no single asset)'),
    )
    is_active = django_filters.BooleanFilter(
        method='filter_is_active',
        label=_('Is currently active'),
    )
    is_expired = django_filters.BooleanFilter(
        method='filter_is_expired',
        label=_('Is expired'),
    )
    is_pending = django_filters.BooleanFilter(
        method='filter_is_pending',
        label=_('Is pending (not yet started)'),
    )
    q = django_filters.CharFilter(method='search', label=_('Search'))

    class Meta:
        model = LicenseBundle
        fields = ('id', 'asset_id', 'sku_id', 'purchase_id', 'order_id', 'start_date', 'end_date', 'do_not_renew')

    def filter_asset(self, queryset, name, value):
        """
        Asset-id filter also includes pool bundles (asset is blank) when
        anything is selected — a pool is implicitly available to any asset,
        so it should surface wherever a specific asset's bundles are looked
        up (e.g. the AssetLicense form's bundle picker).
        """
        if not value:
            return queryset
        return queryset.filter(Q(asset__in=value) | Q(asset__isnull=True))

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(asset__name__icontains=value)
            | Q(asset__serial__icontains=value)
            | Q(sku__sku__icontains=value)
            | Q(sku__name__icontains=value)
            | Q(order__name__icontains=value)
        )

    def filter_is_active(self, queryset, name, value):
        from datetime import date
        active_q = _license_active_q(date.today())
        return queryset.filter(active_q) if value else queryset.exclude(active_q)

    def filter_is_expired(self, queryset, name, value):
        from datetime import date
        today = date.today()
        return queryset.filter(end_date__lt=today) if value else queryset.exclude(end_date__lt=today)

    def filter_is_pending(self, queryset, name, value):
        from datetime import date
        today = date.today()
        return queryset.filter(start_date__gt=today) if value else queryset.exclude(start_date__gt=today)


class AssetLicenseFilterSet(NetBoxModelFilterSet):
    asset_id = django_filters.ModelMultipleChoiceFilter(
        field_name='asset',
        queryset=Asset.objects.all(),
        label=_('Asset (ID)'),
    )
    subscription_id = django_filters.ModelMultipleChoiceFilter(
        field_name='subscription',
        queryset=Subscription.objects.all(),
        label=_('Subscription (ID)'),
    )
    purchase_id = django_filters.ModelMultipleChoiceFilter(
        field_name='purchase',
        queryset=Purchase.objects.all(),
        label=_('Purchase (ID)'),
    )
    order_id = django_filters.ModelMultipleChoiceFilter(
        field_name='order',
        queryset=Order.objects.all(),
        label=_('Order (ID)'),
    )
    bundle_id = django_filters.ModelMultipleChoiceFilter(
        field_name='bundle',
        queryset=LicenseBundle.objects.all(),
        label=_('Bundle (ID)'),
    )
    sku_id = django_filters.ModelMultipleChoiceFilter(
        field_name='sku',
        queryset=LicenseSKU.objects.all(),
        label=_('License SKU (ID)'),
    )
    manufacturer_id = django_filters.ModelMultipleChoiceFilter(
        field_name='sku__manufacturer',
        queryset=Manufacturer.objects.all(),
        label=_('Manufacturer (ID)'),
    )
    is_active = django_filters.BooleanFilter(
        method='filter_is_active',
        label=_('Is currently active'),
    )
    is_expired = django_filters.BooleanFilter(
        method='filter_is_expired',
        label=_('Is expired'),
    )
    is_pending = django_filters.BooleanFilter(
        method='filter_is_pending',
        label=_('Is pending (not yet started)'),
    )
    q = django_filters.CharFilter(method='search', label=_('Search'))

    class Meta:
        model = AssetLicense
        fields = (
            'id', 'asset_id', 'subscription_id', 'purchase_id', 'order_id', 'bundle_id', 'sku_id',
            'manufacturer_id', 'start_date', 'end_date', 'do_not_renew',
        )

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(asset__name__icontains=value)
            | Q(asset__serial__icontains=value)
            | Q(subscription__subscription_id__icontains=value)
            | Q(order__name__icontains=value)
            | Q(sku__sku__icontains=value)
            | Q(sku__name__icontains=value)
            | Q(license_key__icontains=value)
        )

    def filter_is_active(self, queryset, name, value):
        from datetime import date
        active_q = _license_active_q(date.today())
        return queryset.filter(active_q) if value else queryset.exclude(active_q)

    def filter_is_expired(self, queryset, name, value):
        from datetime import date
        today = date.today()
        return queryset.filter(end_date__lt=today) if value else queryset.exclude(end_date__lt=today)

    def filter_is_pending(self, queryset, name, value):
        from datetime import date
        today = date.today()
        return queryset.filter(start_date__gt=today) if value else queryset.exclude(start_date__gt=today)


#
# System of Record
#


class AssetSystemOfRecordFilterSet(NetBoxModelFilterSet):
    asset_id = django_filters.ModelMultipleChoiceFilter(
        field_name='asset',
        queryset=Asset.objects.all(),
        label=_('Asset (ID)'),
    )
    system = django_filters.MultipleChoiceFilter(
        choices=SystemOfRecordChoices,
    )
    validation_status = django_filters.MultipleChoiceFilter(
        choices=SORValidationStatusChoices,
    )
    is_stale = django_filters.BooleanFilter(
        method='filter_is_stale',
        label=_('Is stale'),
    )

    class Meta:
        model = AssetSystemOfRecord
        fields = ('id', 'asset_id', 'system', 'record_id', 'validation_status', 'last_validated')

    def search(self, queryset, name, value):
        if not value.strip():
            return queryset
        return queryset.filter(
            Q(record_id__icontains=value)
            | Q(asset__name__icontains=value)
            | Q(asset__serial__icontains=value)
            | Q(asset__asset_tag__icontains=value)
        )

    def filter_is_stale(self, queryset, name, value):
        stale = Q(last_validated__isnull=True) | Q(last_validated__lt=AssetSystemOfRecord.stale_cutoff())
        return queryset.filter(stale) if value else queryset.exclude(stale)
