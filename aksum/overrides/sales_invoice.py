import base64
import qrcode
import frappe
from erpnext.accounts.doctype.sales_invoice.sales_invoice import SalesInvoice
from frappe.desk.form.load import get_attachments
from .notification import get_device_id
from frappe.utils.file_manager import save_file
from frappe.utils import now


def get_permission_query_conditions(user):
    if not user:
        user = frappe.session.user

    admin_roles = ["Administrator", "System Manager",
                   "Purchase Manager", "Sales Manager", "Accounts Manager"]

    support_roles = ["Sales User"]
    user_roles = frappe.get_roles(user)

    if any(role in admin_roles for role in user_roles):
        return None
    elif any(role in support_roles for role in user_roles):
        return """`tabSales Invoice`._assign like '%{user}%' """\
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
    so = []
    po = []
    pi = []
    si = [docname]

    res["Sales Invoice"] = si

    if si:
        pi = frappe.get_value("Sales Invoice", docname, "custom_purchase_invoice")
        res["Purchase Invoice"] = [pi]

    if pi:
        po = frappe.get_all(
            "Purchase Invoice Item", {"parent": pi}, pluck="purchase_order"
        )
        po = list(set(po))
        res["Purchase Order"] = po

    if po:
        so = frappe.get_all(
            "Purchase Order Item", {"parent": ["in", po]}, pluck="sales_order"
        )
        so = list(set(so))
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

        po = frappe.get_all("Purchase Order Item", {"supplier_quotation": ["in", sq]}, pluck="parent")
        po = list(set(po))
        res["Purchase Order"] += po
        res["Purchase Order"] = list(set(res["Purchase Order"]))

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


class CustomSalesInvoice(SalesInvoice):
    def before_submit(self):
        if not get_attachments("Sales Invoice", self.name):
            frappe.throw("Please attach relevant document before submitting.")
        frappe.get_doc("Assignment Rule", "Sales Invoice").do_assignment(doc=self.as_dict())
    
    def get_firebase_recipients(self):
        recipients = []
        if self.customer:
            recipients.append(get_device_id("Customer", self.customer))
        return recipients


# QR-Code functionalify attached and save into the ERP
def attach_qr_code_to_invoice(sales_invoice_name, signed_qr_code):
    try:
        # Step 1: Generate QR Code
        qr = qrcode.QRCode(version=1, box_size=10, border=5)
        qr.add_data(signed_qr_code)
        qr.make(fit=True)

        img = qr.make_image(fill='black', back_color='white')

        file_path = f"/tmp/{sales_invoice_name}.png"
        img.save(file_path)
        with open(file_path, "rb") as f:
            file_content = f.read()

        file_doc = save_file(
            fname=f"{sales_invoice_name}.png",
            content=file_content,
            dt="Sales Invoice",
            dn=sales_invoice_name,
            folder="Home/Attachments",
            is_private=0
        )
        frappe.db.set_value("Sales Invoice", sales_invoice_name, "qrcode_image", file_doc.file_url)

        return f"QR Code successfully attached to {sales_invoice_name}"

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "QR Code Attachment Error")
        return f"Failed to attach QR Code: {str(e)}"