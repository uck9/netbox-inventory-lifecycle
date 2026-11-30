import django.db.models.deletion
from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('netbox_inventory', '0057_alter_asset_owner_alter_auditflow_owner_and_more'),
        ('tenancy', '0022_add_comments_to_organizationalmodel'),
    ]

    operations = [
        migrations.AddField(
            model_name='purchase',
            name='contact',
            field=models.ForeignKey(
                blank=True,
                help_text='Person responsible for this purchase (e.g. receives asset tagging follow-ups)',
                null=True,
                on_delete=django.db.models.deletion.PROTECT,
                related_name='+',
                to='tenancy.contact',
            ),
        ),
    ]
