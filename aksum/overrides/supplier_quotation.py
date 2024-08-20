import frappe
from frappe.model.mapper import get_mapped_doc
from erpnext.buying.doctype.supplier_quotation.supplier_quotation import (
    SupplierQuotation,
)
from .notification import get_device_id


class CustomSupplierQuotation(SupplierQuotation):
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
    sq = [docname]
    q = []
    so = []
    po = []
    pi = []
    si = []

    res["Supplier Quotation"] = sq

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

    rfq = frappe.get_all(
        "Supplier Quotation Item",
        filters={"parent": docname},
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


@frappe.whitelist()
def make_quotation(source_name, target_doc=None):
    doclist = get_mapped_doc(
        "Supplier Quotation",
        source_name,
        {
            "Supplier Quotation": {
                "doctype": "Quotation",
                "field_map": {
                    "name": "supplier_quotation",
                },
            },
            "Supplier Quotation Item": {
                "doctype": "Quotation Item",
                "condition": lambda doc: frappe.db.get_value(
                    "Item", doc.item_code, "is_sales_item"
                )
                == 1,
                "add_if_empty": True,
            },
        },
        target_doc,
    )

    sq = frappe.get_doc("Supplier Quotation", source_name)
    for sqitem in sq.items:
        for docitem in doclist.items:
            if sqitem.item_code == docitem.item_code:
                docitem.price_list_rate = sqitem.rate

    rfq = frappe.get_all(
        "Supplier Quotation Item",
        filters={"parent": source_name},
        pluck="request_for_quotation",
    )
    opp = None
    if rfq:
        opp = frappe.get_value("Request for Quotation", rfq[0], "opportunity")
        customer_name = frappe.get_value("Opportunity", opp, "party_name")
        if opp:
            doclist.party_name = frappe.get_value("Opportunity", opp, "party_name")
            doclist.terms_and_conditions_for_customer = frappe.db.get("Opportunity", opp).get("terms_and_conditions_for_customer")
            customer_doc = frappe.get_doc("Customer", customer_name)
            doclist.contact_person = customer_doc.customer_primary_contact
            doclist.contact_display = customer_doc.customer_primary_contact
            doclist.contact_mobile = customer_doc.mobile_no
            doclist.contact_email = customer_doc.email_id
            return doclist
    return doclist
