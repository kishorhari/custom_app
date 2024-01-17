import frappe
from .notification import get_device_id
from erpnext.buying.doctype.purchase_order.purchase_order import PurchaseOrder


class CustomPurchaseOrder(PurchaseOrder):
    def get_firebase_recipients(self):
        recipients = []
        if self.supplier:
            recipients.append(get_device_id("Supplier", self.supplier))
        return recipients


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
    q = []
    so = []
    po = [docname]
    pi = []
    si = []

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

    po_items = frappe.get_doc("Purchase Order", docname).items
    for item in po_items:
        if item.get("sales_order"):
            so.append(item.get("sales_order"))
        if item.get("supplier_quotation"):
            sq.append(item.get("supplier_quotation"))
    so = list(set(so))
    sq = list(set(sq))

    res["Sales Order"] = so

    for s in so:
        so_items = frappe.get_doc("Sales Order", s).items
        for item in so_items:
            q.append(item.get("prevdoc_docname"))
        q = list(set(q))
        res["Quotation"] = q

    if q:
        for i in q:
            sq.append(frappe.get_value("Quotation", i, "supplier_quotation"))
        sq = list(set(sq))

    if sq:
        res["Supplier Quotation"] = sq

        rfq = frappe.get_all(
            "Supplier Quotation Item",
            filters={"parent": ["in", sq]},
            pluck="request_for_quotation",
        )

        rfq = list(set(rfq))
        res["Request for Quotation"] = rfq

    if rfq:
        res["Opportunity"] = []
        for r in rfq:
            op = frappe.get_value("Request for Quotation", r, "opportunity")
            res["Opportunity"].append(op)

    return res
