import frappe
from erpnext.selling.doctype.sales_order.sales_order import SalesOrder
from frappe import _
from frappe.model.mapper import get_mapped_doc
from frappe.utils import flt, getdate, nowdate
from frappe.desk.form.load import get_attachments
from .notification import get_device_id


def get_permission_query_conditions(user):
    if not user:
        user = frappe.session.user

    admin_roles = ["Administrator", "System Manager",
                   "Purchase Manager", "Sales Manager"]

    support_roles = ["Purchase User"]
    user_roles = frappe.get_roles(user)

    if any(role in admin_roles for role in user_roles):
        return None
    elif any(role in support_roles for role in user_roles):
        return """`tabSales Order`._assign like '%{user}%' """\
            .format(user=user)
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
        "Sales Invoice": []
    }
    rfq = []
    sq = []
    q = []
    so = [docname]
    po = []
    pi = []
    si = []

    res["Sales Order"] = so

    if so:
        po = frappe.get_all("Purchase Order Item", {"sales_order": ["in", so]}, pluck="parent")
        po = list(set(po))
        res["Purchase Order"] = po
    
    if po:
        pi = frappe.get_all("Purchase Invoice Item", {"purchase_order": ["in", po]}, pluck="parent")
        pi = list(set(pi))
        res["Purchase Invoice"] = pi
    
    if pi:
        si = frappe.get_all("Sales Invoice", {"custom_purchase_invoice": ["in", pi]}, pluck="name")
        si = list(set(si))
        res["Sales Invoice"] = si


    so_items = frappe.get_doc("Sales Order", docname).items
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

        po = frappe.get_all("Purchase Order Item", {"supplier_quotation": ["in", sq]}, pluck="parent")
        po = list(set(po))
        res["Purchase Order"] += po
        res["Purchase Order"] = list(set(res["Purchase Order"]))

        rfq = frappe.get_all("Supplier Quotation Item", filters={
            "parent": ["in", sq]
        } , pluck="request_for_quotation")

        rfq = list(set(rfq))
        res["Request for Quotation"] = rfq
    
    if rfq:
        res["Opportunity"] = []
        for r in rfq:
            op = frappe.get_value("Request for Quotation", r, "opportunity")
            res["Opportunity"].append(op)

    return res



class CustomSalesOrder(SalesOrder):
    def before_submit(self):
        if not get_attachments("Sales Order", self.name):
            frappe.throw("Please attach relevant document before submitting.")
        frappe.get_doc("Assignment Rule", "Sales Order").do_assignment(doc=self.as_dict())

    def get_firebase_recipients(self):
        recipients = []
        if self.customer:
            recipients.append(get_device_id("Customer", self.customer))
        return recipients

@frappe.whitelist()
def make_purchase_order(source_name, target_doc=None):
    args = frappe.flags.args
    if args and args.get("supplier_quotation"):
        source_name = args.get("supplier_quotation")
    def set_missing_values(source, target):
        target.run_method("set_missing_values")
        target.run_method("get_schedule_dates")
        target.run_method("calculate_taxes_and_totals")

    def update_item(obj, target, source_parent):
        target.stock_qty = flt(obj.qty) * flt(obj.conversion_factor)

    doclist = get_mapped_doc(
        "Supplier Quotation",
        source_name,
        {
            "Supplier Quotation": {
                "doctype": "Purchase Order",
                "validation": {
                    "docstatus": ["=", 1],
                },
            },
            "Supplier Quotation Item": {
                "doctype": "Purchase Order Item",
                "field_map": [
                    ["name", "supplier_quotation_item"],
                    ["parent", "supplier_quotation"],
                    ["material_request", "material_request"],
                    ["material_request_item", "material_request_item"],
                    ["sales_order", "sales_order"],
                ],
                "postprocess": update_item,
            },
            "Purchase Taxes and Charges": {
                "doctype": "Purchase Taxes and Charges",
            },
        },
        target_doc,
        set_missing_values,
    )
    for item in doclist.items:
        if not item.sales_order:
            item.sales_order = args.get("sales_order")
        sales_order = frappe.get_doc("Sales Order", item.sales_order)
        if sales_order:
            for so_item in sales_order.items:
                if so_item.get("item_code") == item.get("item_code"):
                    item.qty = so_item.get("qty")
    doclist.set_onload("ignore_price_list", True)
    return doclist


@frappe.whitelist()
def get_linked_sq(docname):
    journey = get_journey("Sales Order", docname)
    result = []
    for sq in journey.get("Supplier Quotation"):
        if sq:
            supplier = frappe.db.get("Supplier Quotation", sq).get("supplier")
            result.append({
                "supplier": supplier or "",
                "supplier_quotation": sq
            })
    return result