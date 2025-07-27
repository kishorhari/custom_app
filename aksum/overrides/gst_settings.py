import frappe
from frappe import _
from india_compliance.gst_india.doctype.gst_settings.gst_settings import GSTSettings as BaseGSTSettings
from india_compliance.gst_india.constants import GST_ACCOUNT_FIELDS

class CustomGSTSettings(BaseGSTSettings):
    def validate_gst_accounts(self):
        account_list = []
        company_wise_account_types = {}

        for row in self.gst_accounts:
            # Validate Duplicate Accounts
            for fieldname in GST_ACCOUNT_FIELDS:
                account = row.get(fieldname)
                if not account:
                    continue

                if account in account_list:
                    frappe.throw(
                        _("Row #{0}: Account {1} appears multiple times").format(
                            row.idx,
                            frappe.bold(account),
                        )
                    )

                account_list.append(account)

            # Allow duplicate Input and Output only
            exempt_types = ["Input", "Output"]
            if row.account_type in exempt_types:
                continue

            # Validate Duplicate Account Types for each Company
            account_types = company_wise_account_types.setdefault(row.company, [])
            if row.account_type in account_types:
                frappe.throw(
                    _(
                        "Row #{0}: Account Type {1} appears multiple times for {2}"
                    ).format(
                        row.idx,
                        frappe.bold(row.account_type),
                        frappe.bold(row.company),
                    )
                )

            account_types.append(row.account_type)
