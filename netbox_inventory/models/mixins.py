from django.core.exceptions import ValidationError
from django.db import models
from django.utils.translation import gettext_lazy as _

from netbox.models import PrimaryModel


class PurchaseLinkMixin(models.Model):
    """
    Optional "purchase paperwork" linkage shared by the license pool/assignment
    models (Subscription, LicenseBundle, AssetLicense).

    A record may be tied to a Purchase, an Order within that purchase, both,
    or neither — Order is never required to reach a Purchase. When both are
    set, clean_purchase_order() enforces that the order actually belongs to
    the chosen purchase, so the two can't silently drift apart.

    Classes using this mixin must also define their own `order` FK to
    netbox_inventory.Order (related_name varies per model), and call
    self.clean_purchase_order() from their own clean().
    """
    purchase = models.ForeignKey(
        to='netbox_inventory.Purchase',
        on_delete=models.SET_NULL,
        null=True,
        blank=True,
        related_name='%(class)ss',
        verbose_name=_('Purchase'),
        help_text=_('Purchase this record was bought under (optional, independent of Order).'),
    )

    class Meta:
        abstract = True

    def clean_purchase_order(self):
        if self.purchase_id and self.order_id and self.order.purchase_id != self.purchase_id:
            raise ValidationError({
                'order': _(
                    f'Selected order ({self.order}) does not belong to the selected '
                    f'purchase ({self.purchase}).'
                ),
            })


class NamedModel(PrimaryModel):
    """
    Named models represent something that can be identified by its name. An additional
    description and comments can be set.
    """

    name = models.CharField(
        verbose_name=_('name'),
        max_length=100,
        unique=True,
    )

    class Meta:
        abstract = True
        ordering = ('name',)

    def __str__(self):
        return self.name
