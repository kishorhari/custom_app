import frappe
from erpnext.selling.doctype.quotation.quotation import Quotation
from .notification import get_device_id


def get_permission_query_conditions(user):
    if not user:
        user = frappe.session.user

    admin_roles = [
        "Administrator",
        "System Manager",
        "Purchase Manager",
        "Sales Manager",
    ]

    support_roles = ["Sales User"]
    user_roles = frappe.get_roles(user)

    if any(role in admin_roles for role in user_roles):
        return None
    elif any(role in support_roles for role in user_roles):
        return """`tabQuotation`._assign like '%{user}%' """.format(user=user)
    else:
        return None


@frappe.whitelist()
def get_journey(doctype, docname):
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
    q = [docname]
    so = []
    po = []
    pi = []
    si = []

    res["Quotation"] = q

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
        res["Purchase Order"] = po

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

    sq = frappe.get_value("Quotation", docname, "supplier_quotation")

    if sq:
        res["Supplier Quotation"] = [sq]
        po = frappe.get_all(
            "Purchase Order Item", {"supplier_quotation": ["in", [sq]]}, pluck="parent"
        )
        po = list(set(po))
        res["Purchase Order"] += po
        res["Purchase Order"] = list(set(res["Purchase Order"]))

        rfq = frappe.get_all(
            "Supplier Quotation Item",
            filters={"parent": sq},
            pluck="request_for_quotation",
        )

        rfq = list(set(rfq))
        res["Request for Quotation"] = rfq

    if rfq:
        res["Opportunity"] = []
        for r in rfq:
            op = frappe.get_value("Request for Quotation", r, "opportunity")
            if op:
                res["Opportunity"].append(op)

    return res


class CustomQuotation(Quotation):
    def before_submit(self):
        frappe.get_doc("Assignment Rule", "Quotation").do_assignment(doc=self.as_dict())

    def get_firebase_recipients(self):
        recipients = []
        if self.quotation_to and self.party_name:
            recipients.append(get_device_id(self.quotation_to, self.party_name))
        return recipients
