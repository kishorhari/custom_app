import frappe
from .notification import get_device_id
from erpnext.buying.doctype.request_for_quotation.request_for_quotation import RequestforQuotation


class CustomRequestforQuotation(RequestforQuotation):
    def get_firebase_recipients(self):
        recipients = []
        for supplier in self.suppliers:
            recipients.append(get_device_id("Supplier", supplier.supplier))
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
        "Sales Invoice": []
    }
    res["Request for Quotation"] = [docname]
    op = []
    sq = []
    q = []
    so = []
    po = []
    pi = []
    si = []

    op = frappe.get_value("Request for Quotation", docname, "opportunity")
    res["Opportunity"] = [op]

    rfq = docname
    
    if rfq:
        sq = frappe.get_all("Supplier Quotation", filters={
            "request_for_quotation": ["in", rfq]
        }, pluck="name")
        sq = list(set(sq))
        res["Supplier Quotation"] = sq

    if sq:
        q = frappe.get_all("Quotation", filters={
            "supplier_quotation": ["in", sq]
        }, pluck="name")
        q = list(set(q))
        res["Quotation"] = q

        po = frappe.get_all(
            "Purchase Order Item", {"supplier_quotation": ["in", sq]}, pluck="parent"
        )
        po = list(set(po))
        res["Purchase Order"] = po
    
    if q:
        so = frappe.get_all("Sales Order Item", {"prevdoc_docname": ["in", q]}, pluck="parent")
        so = list(set(so))
        res["Sales Order"] = so

    if so:
        po = frappe.get_all("Purchase Order Item", {"sales_order": ["in", so]}, pluck="parent")
        po = list(set(po))
        res["Purchase Order"] += po
        res["Purchase Order"] = list(set(res["Purchase Order"]))
    
    if po:
        pi = frappe.get_all("Purchase Invoice Item", {"purchase_order": ["in", po]}, pluck="parent")
        pi = list(set(pi))
        res["Purchase Invoice"] = pi
    
    if pi:
        si = frappe.get_all("Sales Invoice", {"custom_purchase_invoice": ["in", pi]}, pluck="name")
        si = list(set(si))
        res["Sales Invoice"] = si

    return res