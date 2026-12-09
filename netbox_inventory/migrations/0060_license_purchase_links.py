# Hand-written (makemigrations disabled in this install; see 0046 for why).
#
# 1. Adds an optional `purchase` FK to Subscription, LicenseBundle, and
#    AssetLicense, independent of (but validated against, in model.clean())
#    the existing optional `order` FK.
# 2. Makes LicenseBundle.asset nullable, so a LicenseBundle can represent
#    either an asset-scoped bundle SKU (e.g. Palo Alto) or a quantity pool
#    bought under a purchase/order with no single asset attached (e.g. Cisco
#    NCS bundles).

import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('netbox_inventory', '0059_purchase_contracts'),
    ]

    operations = [
        migrations.AddField(
            model_name='subscription',
            name='purchase',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='%(class)ss', to='netbox_inventory.purchase'),
        ),
        migrations.AddField(
            model_name='licensebundle',
            name='purchase',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='%(class)ss', to='netbox_inventory.purchase'),
        ),
        migrations.AddField(
            model_name='assetlicense',
            name='purchase',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.SET_NULL, related_name='%(class)ss', to='netbox_inventory.purchase'),
        ),
        migrations.AlterField(
            model_name='licensebundle',
            name='asset',
            field=models.ForeignKey(blank=True, null=True, on_delete=django.db.models.deletion.CASCADE, related_name='license_bundles', to='netbox_inventory.asset'),
        ),
    ]
