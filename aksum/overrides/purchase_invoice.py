import frappe
from frappe import _
from frappe.model.mapper import get_mapped_doc
from frappe.utils import flt
from frappe.desk.form.load import get_attachments
from erpnext.accounts.doctype.purchase_invoice.purchase_invoice import PurchaseInvoice
from .notification import get_device_id


def get_permission_query_conditions(user):
    if not user:
        user = frappe.session.user

    admin_roles = ["Administrator", "System Manager",
                   "Purchase Manager", "Sales Manager", "Accounts Manager"]

    support_roles = ["Sales User", "Accounts User"]
    user_roles = frappe.get_roles(user)

    if any(role in admin_roles for role in user_roles):
        return None
    elif any(role in support_roles for role in user_roles):
        return """`tabPurchase Invoice`._assign like '%{user}%' """\
            .format(user=user)
    else:
        return None
    

@frappe.whitelist()
def make_sales_invoice(source_name, target_doc=None, ignore_permissions=True):
    customer = None

    def set_missing_values(source, target):
        if customer:
            target.customer = customer.name
            target.customer_name = customer.customer_name

        target.flags.ignore_permissions = ignore_permissions
        target.run_method("set_missing_values")
        target.run_method("calculate_taxes_and_totals")

    def update_item(obj, target, source_parent):
        target.cost_center = None
        target.stock_qty = flt(obj.qty) * flt(obj.conversion_factor)

    doclist = get_mapped_doc(
        "Purchase Invoice",
        source_name,
        {
            "Purchase Invoice": {
                "doctype": "Sales Invoice",
                "validation": {"docstatus": ["=", 1]},
            },
            "Purchase Invoice Item": {
                "doctype": "Sales Invoice Item",
                "postprocess": update_item,
                # "condition": lambda row: not row.is_alternative,
            },
            "Sales Taxes and Charges": {
                "doctype": "Sales Taxes and Charges",
                "add_if_empty": True,
            },
            "Sales Team": {"doctype": "Sales Team", "add_if_empty": True},
        },
        target_doc,
        set_missing_values,
        ignore_permissions=ignore_permissions,
    )

    doclist.set_onload("ignore_price_list", True)

    links = get_journey(None, source_name)
    if links.get("Sales Order") and links.get("Sales Order")[0]:
        sales_order = frappe.get_doc("Sales Order", links["Sales Order"][0])
        customer = sales_order.customer
        doclist.customer = customer
        for item in doclist.items:
            for so_item in sales_order.items:
                if item.get("item_code") == so_item.get("item_code"):
                    item.update({
                        "price_list_rate":so_item.get("price_list_rate"),
                        "base_price_list_rate":so_item.get("base_price_list_rate"),
                        "margin_type":so_item.get("margin_type"),
                        "margin_rate_or_amount":so_item.get("margin_rate_or_amount"),
                        "rate_with_margin":so_item.get("rate_with_margin"),
                        "discount_percentage":so_item.get("discount_percentage"),
                        "discount_amount":so_item.get("discount_amount"),
                        "base_rate_with_margin":so_item.get("base_rate_with_margin"),
                        "rate":so_item.get("rate"),
                    })
    return doclist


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
    so = []
    po = []
    pi = [docname]
    si = []

    res["Purchase Invoice"] = pi

    if pi:
        si = frappe.get_all(
            "Sales Invoice", {"custom_purchase_invoice": ["in", pi]}, pluck="name"
        )
        si = list(set(si))
        res["Sales Invoice"] = si

    po = frappe.get_all(
        "Purchase Invoice Item", {"parent": docname}, pluck="purchase_order"
    )
    po = list(set(po))
    res["Purchase Order"] = po

    if po:
        so = frappe.get_all(
            "Purchase Order Item", {"parent": ["in", po]}, pluck="sales_order"
        )
        so = list(set(so))
        res["Sales Order"] = so

    if so:
        for s in so:
            if s:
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

@frappe.whitelist()
def create_job_work(party_type, party):
    # Fetch the Purchase Invoice document
    pi_doc = frappe.get_doc("Purchase Invoice", party)

    job_work = frappe.new_doc("Job Work")
    job_work.purchase_invoice = pi_doc.name
    job_work.party_type = party_type
    job_work.party = party

    # Add items from Purchase Invoice to Job Work
    for item in pi_doc.items:
        job_work.append("items", {
            "item_code": item.item_code,
            "qty": item.qty,
            "uom": item.uom,
            "stock_qty": item.stock_qty,
            "base_rate": item.base_rate,
            "base_amount": item.base_amount,
            "stock_qty": item.stock_qty,
            "rate": item.rate,
            "amount": item.amount,
        })

    job_work.insert()
    frappe.db.commit()

    return job_work.name

class CustomPurchaseInvoice(PurchaseInvoice):
    def before_submit(self):
        if not get_attachments("Purchase Invoice", self.name):
            frappe.throw("Please attach relevant document before submitting.")
        frappe.get_doc("Assignment Rule", "Purchase Invoice").do_assignment(doc=self.as_dict())
        
    def before_insert(self):
        # Duplicate Bill No. check at the time of creation (insert only)
        if self.bill_no and self.supplier:
            duplicate = frappe.db.exists(
                "Purchase Invoice",
                {
                    "bill_no": self.bill_no,
                    "supplier": self.supplier,
                    "docstatus": ["!=", 2],
                }
            )
            if duplicate:
                frappe.throw(
                    f"Duplicate Bill No.: '{self.bill_no}' already exists for Supplier '{self.supplier}' in Purchase Invoice {duplicate}.",
                    frappe.DuplicateEntryError,
                )

    def get_firebase_recipients(self):
        recipients = []
        if self.supplier:
            recipients.append(get_device_id("Supplier", self.supplier))
        return recipients