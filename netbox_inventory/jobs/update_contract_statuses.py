from datetime import date

from core.choices import JobIntervalChoices
from netbox.jobs import JobRunner, system_job

from netbox_inventory.models import Contract

DAILY_MINUTES = getattr(JobIntervalChoices, "INTERVAL_DAILY", 1440)


@system_job(interval=DAILY_MINUTES)
class UpdateContractStatuses(JobRunner):
    """
    Roll contract statuses forward as their dates pass (Draft -> Active ->
    Expired). Without this a status only changes when the contract is next
    saved. Renewed and Cancelled contracts are never touched.
    """

    class Meta:
        name = "Netbox Inventory - Update Contract Statuses"
        description = "Set Draft/Active/Expired contract status from the contract dates"

    def run(self, *args, **kwargs):
        today = date.today()
        changed = 0
        contracts = Contract.objects.filter(status__in=Contract.DATE_MANAGED_STATUSES)
        for contract in contracts:
            old_status = contract.status
            if contract.date_derived_status(today) in (None, old_status):
                continue
            if hasattr(contract, "snapshot"):
                contract.snapshot()
            contract.update_status_based_on_dates(today)
            contract.save()
            changed += 1
            self.logger.info(f"{contract.contract_id}: {old_status} -> {contract.status}")
        self.logger.info(f"Checked {contracts.count()} contracts, updated {changed}")
