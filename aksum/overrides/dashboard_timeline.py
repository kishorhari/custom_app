import frappe
from . import (
    opportunity,
    purchase_invoice,
    purchase_order,
    quotation,
    request_for_quotation,
    sales_invoice,
    sales_order,
    supplier_quotation,
)

@frappe.whitelist()
def get_journey(doctype, docname):
    if doctype == "Opportunity":
        return opportunity.get_journey(doctype, docname)
    elif doctype == "Request for Quotation":
        return request_for_quotation.get_journey(doctype, docname)
    elif doctype == "Supplier Quotation":
        return supplier_quotation.get_journey(doctype, docname)
    elif doctype == "Quotation":
        return quotation.get_journey(doctype, docname)
    elif doctype == "Sales Order":
        return sales_order.get_journey(doctype, docname)
    elif doctype == "Purchase Order":
        return purchase_order.get_journey(doctype, docname)
    elif doctype == "Purchase Invoice":
        return purchase_invoice.get_journey(doctype, docname)
    elif doctype == "Sales Invoice":
        return sales_invoice.get_journey(doctype, docname)
