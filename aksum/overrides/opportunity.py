import frappe
from erpnext.crm.doctype.opportunity.opportunity import Opportunity
from .notification import get_device_id


class CustomOpportunity(Opportunity):
    def get_firebase_recipients(self):
        recipients = []
        if self.opportunity_from == "Customer" and self.party_name:
            recipients.append(get_device_id("Customer", self.party_name))
        return recipients


def get_permission_query_conditions(user):
    if not user:
        user = frappe.session.user

    admin_roles = [
        "Administrator",
        "System Manager",
        "Purchase Manager",
        "Sales Manager",
    ]

    support_roles = ["Purchase User"]
    user_roles = frappe.get_roles(user)

    if any(role in admin_roles for role in user_roles):
        return None
    elif any(role in support_roles for role in user_roles):
        return """`tabOpportunity`._assign like '%{user}%' """.format(user=user)
    else:
        return None


@frappe.whitelist()
def get_journey(doctype, docname):
    # opportunity
    res = {
        "Opportunity": [],
        "Request for Quotation": [],
        "Supplier Quotation": [],
        "Quotation": [],
        "Sales Order": [],
        "Purchase Order": [],
        "Purchase Invoice": [],
        "Sales Invoice": [],
    }
    rfq = []
    sq = []
    q = []
    so = []
    po = []
    pi = []
    si = []

    res["Opportunity"] = [docname]

    rfq = frappe.get_all(
        "Request for Quotation", filters={"opportunity": docname}, pluck="name"
    )
    rfq = list(set(rfq))
    res["Request for Quotation"] = rfq

    if rfq:
        sq = frappe.get_all(
            "Supplier Quotation",
            filters={"request_for_quotation": ["in", rfq]},
            pluck="name",
        )
        sq = list(set(sq))
        res["Supplier Quotation"] = sq

    if sq:
        q = frappe.get_all(
            "Quotation", filters={"supplier_quotation": ["in", sq]}, pluck="name"
        )
        q = list(set(q))
        res["Quotation"] = q

        po = frappe.get_all(
            "Purchase Order Item", {"supplier_quotation": ["in", sq]}, pluck="parent"
        )
        po = list(set(po))
        res["Purchase Order"] = po

    if q:
        so = frappe.get_all(
            "Sales Order Item", {"prevdoc_docname": ["in", q]}, pluck="parent"
        )
        so = list(set(so))
        res["Sales Order"] = so

    if so:
        po = frappe.get_all(
            "Purchase Order Item", {"sales_order": ["in", so]}, pluck="parent"
        )
        po = list(set(po))
        res["Purchase Order"] += po
        res["Purchase Order"] = list(set(res["Purchase Order"]))

    if po:
        pi = frappe.get_all(
            "Purchase Invoice Item", {"purchase_order": ["in", po]}, pluck="parent"
        )
        pi = list(set(pi))
        res["Purchase Invoice"] = pi

    if pi:
        si = frappe.get_all(
            "Sales Invoice", {"custom_purchase_invoice": ["in", pi]}, pluck="name"
        )
        si = list(set(si))
        res["Sales Invoice"] = si

    return res
