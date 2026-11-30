from django.contrib import messages
from django.contrib.auth.mixins import LoginRequiredMixin
from django.core.exceptions import ValidationError
from django.db import transaction
from django.shortcuts import get_object_or_404, redirect
from django.views import View

from ..models import Asset
from ..utils import sync_asset_identifiers_to_hw

__all__ = ('AssetResyncHardwareView',)


class AssetResyncHardwareView(LoginRequiredMixin, View):
    """
    Push the asset's asset tag and serial onto the hardware it is attached to,
    fixing a mismatch without having to detach and reattach the asset.
    POST only. Needs view permission on the asset and change permission on the
    hardware object (that is what gets edited).
    """

    def post(self, request, pk):
        asset = get_object_or_404(Asset.objects.restrict(request.user, 'view'), pk=pk)
        url = asset.get_absolute_url()
        hw = asset.hardware
        if hw is None:
            messages.error(request, 'This asset is not attached to any hardware.')
            return redirect(url)

        hw_model = type(hw)
        if not hw_model.objects.restrict(request.user, 'change').filter(pk=hw.pk).exists():
            messages.error(request, f'You do not have permission to change {hw_model._meta.verbose_name} {hw}.')
            return redirect(url)

        try:
            with transaction.atomic():
                changed = sync_asset_identifiers_to_hw(asset)
        except ValidationError as e:
            messages.error(request, ' '.join(e.messages))
            return redirect(url)

        if changed:
            labels = ' and '.join({'asset_tag': 'asset tag', 'serial': 'serial'}[f] for f in changed)
            messages.success(request, f'Synced {labels} from asset to {hw_model._meta.verbose_name} {hw}.')
        else:
            messages.info(request, f'{hw_model._meta.verbose_name.capitalize()} {hw} already matches this asset.')
        return redirect(url)
