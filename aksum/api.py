# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE

from __future__ import unicode_literals
from PyPDF2 import PdfFileWriter
import json
from frappe import _, is_whitelisted
import requests
import re

import frappe
from frappe.www.printview import get_print_style
from frappe.utils.pdf import get_pdf
from frappe.utils.print_format import download_pdf, read_multi_pdf
from erpnext.accounts.report.general_ledger.general_ledger import execute as get_soa
from frappe.utils import get_url, cint
from frappe.utils.password import update_password
from frappe.contacts.doctype.contact.contact import get_default_contact
from frappe.email.doctype.email_group.email_group import add_subscribers
from frappe.website.utils import cleanup_page_name
from aksum.overrides.user import (
    authenticate_for_2factor,
    confirm_otp_token,
    add_user_details,
)

OPPORTUNITY_FIELDS = [
    "'Opportunity' as doctype",
    "name",
    "transaction_date",
    "opportunity_amount",
    "status",
]

QUOTATION_FIELDS = [
    "'Quotation' as doctype",
    "name",
    "total_qty",
    "net_total",
    "status",
]

PO_FIELDS = [
    "'Purchase Order' as doctype",
    "name",
    "grand_total",
    "schedule_date",
    "status",
]

PI_FIELDS = [
    "'Purchase Invoice' as doctype",
    "name",
    "total_qty",
    "net_total",
    "due_date",
    "status",
]

RFQ_FIELDS = ["'Request for Quotation' as doctype", "name", "schedule_date", "status"]

SQ_FIELDS = [
    "'Supplier Quotation' as doctype",
    "name",
    "total_qty",
    "net_total",
    "status",
]

SO_FIELDS = [
    "'Sales Order' as doctype",
    "name",
    "delivery_date",
    "grand_total",
    "total_qty",
    "status",
]

SI_FIELDS = [
    "'Sales Invoice' as doctype",
    "name",
    "po_no",
    "due_date",
    "net_total",
    "status",
]


@frappe.whitelist()
def fetch_acc_dimension_company():
    company = frappe.db.sql(
        """select company from `tabAccounting Dimension Detail` as adetail join `tabAccounting Dimension` as ad on ad.name = adetail.parent""",
        as_dict=1,
    )
    print("company_details", company)
    return company


@frappe.whitelist()
def reset_user_password(username, new_password):
    update_password(username, new_password, logout_all_sessions=True)


def get_contact_email(doctype, docname):
    contact = get_default_contact(doctype, docname)
    if contact:
        email_id = frappe.get_value("Contact", contact, "email_id")
        if email_id:
            return email_id
        contact_data = frappe.get_doc("Contact", contact)
        if contact_data.email_ids:
            return contact_data.email_ids[0].email_id
    return False


@frappe.whitelist()
def get_customers():
    customers = frappe.db.sql("SELECT * FROM `tabCustomer`", as_dict=1)
    for customer in customers:
        email_id = get_contact_email("Customer", customer["name"])
        if email_id:
            customer.update({"email_id": email_id})
        else:
            customer.update({"email_id": customer.email_id or ""})
    return customers


@frappe.whitelist()
def get_customer_byname(name):
    data = frappe.db.sql(
        "SELECT * FROM `tabCustomer` WHERE name='%(name)s'" % {"name": name}, as_dict=1
    )
    email_id = get_contact_email("Customer", name)
    if email_id:
        data.update({"email_id": email_id})
    else:
        data.update({"email_id": data.email_id or ""})
    return data


@frappe.whitelist()
def update_customer(name, **kw):
    customer = frappe.get_doc("Customer", name)
    del kw["cmd"]
    customer.update(kw)
    customer.save()
    return customer


@frappe.whitelist()
def get_suppliers():
    suppliers = frappe.db.sql("SELECT * FROM `tabSupplier`", as_dict=1)
    for supplier in suppliers:
        email_id = get_contact_email("Supplier", supplier["name"])
        if email_id:
            supplier.update({"email_id": email_id})
        else:
            supplier.update({"email_id": supplier.email_id or ""})
    return suppliers


@frappe.whitelist()
def get_supplier_byname(name):
    data = frappe.db.sql(
        "SELECT * FROM `tabSupplier` WHERE name='%(name)s'" % {"name": name}, as_dict=1
    )
    email_id = get_contact_email("Supplier", name)
    if email_id:
        data.update({"email_id": email_id})
    else:
        data.update({"email_id": data.email_id})
    return data


@frappe.whitelist()
def update_supplier(name, **kw):
    customer = frappe.get_doc("Supplier", name)
    del kw["cmd"]
    customer.update(kw)
    customer.save()
    return customer


@frappe.whitelist()
def get_sales_orders(name=None, start=0, length=20, from_date=None, to_date=None):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Sales Order")
    if data:
        return data
    ##############################################
    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Customer":
        if name:
            try:
                sales_order = frappe.get_doc("Sales Order", name).as_dict()
                result = {}
                for field in SO_FIELDS[1:]:
                    result[field] = sales_order.get(field)
                result["doctype"] = "Sales Order"
                return {"status": "success", "message": {"sales_orders": result}}

            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}
        sales_orders = frappe.get_all(
            "Sales Order",
            filters={"customer": docname},
            fields=SO_FIELDS,
            order_by="creation desc",
            start=start,
            page_length=length,
        )

        return {"status": "success", "message": {"sales_orders": sales_orders}}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def get_sales_order_byname(name):
    return frappe.get_doc("Sales Order", name)


@frappe.whitelist()
def get_customer_wise_sales_orders(customers):
    datas = []
    for order in frappe.get_list(
        "Sales Order", filters={"customer_name": ["in", customers]}
    ):
        datas.append(frappe.get_doc("Sales Order", order["name"]))
    return datas


@frappe.whitelist()
def get_sales_order_pdf(name):
    return download_pdf(doctype="Sales Order", name=name)


@frappe.whitelist()
def get_sales_invoices(name=None, start=0, length=20, from_date=None, to_date=None):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Sales Invoice")
    if data:
        return data
    ##############################################
    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Customer":
        if name:
            try:
                sales_invoice = frappe.get_doc("Sales Invoice", name).as_dict()
                result = {}
                for field in SI_FIELDS[1:]:
                    result[field] = sales_invoice.get(field)
                result["doctype"] = "Sales Invoice"
                return {
                    "status": "success",
                    "message": {"sales_invoices": result},
                }

            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}
        sales_invoices = frappe.get_all(
            "Sales Invoice",
            filters={"customer": docname},
            fields=SI_FIELDS,
            order_by="creation desc",
            start=start,
            page_length=length,
        )

        return {"status": "success", "message": {"sales_invoices": sales_invoices}}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def get_sales_invoice_byname(name):
    return frappe.get_doc("Sales Invoice", name)


@frappe.whitelist()
def get_customer_wise_sales_invoices(customers):
    datas = []
    for invoice in frappe.get_list(
        "Sales Invoice", filters={"customer_name": ["in", customers]}
    ):
        datas.append(frappe.get_doc("Sales Invoice", invoice["name"]))
    return datas


@frappe.whitelist()
def get_sales_invoice_pdf(name):
    return download_pdf(doctype="Sales Invoice", name=name)


@frappe.whitelist()
def get_quotations(name=None, start=0, length=20, from_date=None, to_date=None):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Quotation")
    if data:
        return data
    ##############################################
    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Customer":
        if name:
            try:
                quotation = frappe.get_doc("Quotation", name).as_dict()
                result = {}
                for field in QUOTATION_FIELDS[1:]:
                    result[field] = quotation.get(field)
                result["doctype"] = "Quotation"
                return {"status": "success", "message": {"quotations": result}}

            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}
        quotation = frappe.get_all(
            "Quotation",
            filters={"party_name": docname},
            fields=QUOTATION_FIELDS,
            order_by="creation desc",
            start=start,
            page_length=length,
        )

        return {"status": "success", "message": {"quotations": quotation}}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def get_quotation_byname(name):
    return frappe.get_doc("Quotation", name)


@frappe.whitelist()
def get_customer_wise_quotations(customers):
    datas = []
    for quotation in frappe.get_list(
        "Quotation", filters={"customer_name": ["in", customers]}
    ):
        datas.append(frappe.get_doc("Quotation", quotation["name"]))
    return datas


@frappe.whitelist()
def get_quotation_pdf(name):
    return download_pdf(doctype="Quotation", name=name)


@frappe.whitelist()
def get_purchase_orders(name=None, start=0, length=20, from_date=None, to_date=None):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Purchase Order")
    if data:
        return data
    ##############################################
    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Supplier":
        if name:
            try:
                purchase_orders = frappe.get_doc("Purchase Order", name).as_dict()
                result = {}
                for field in PO_FIELDS[1:]:
                    result[field] = purchase_orders.get(field)
                result["doctype"] = "Purchase Order"
                return {
                    "status": "success",
                    "message": {"purchase_orders": result},
                }

            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}
        purchase_orders = frappe.get_all(
            "Purchase Order",
            filters={"supplier": docname},
            fields=PO_FIELDS,
            order_by="creation desc",
            start=start,
            page_length=length,
        )

        return {"status": "success", "message": {"purchase_orders": purchase_orders}}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def get_purchase_order_byname(name):
    return frappe.get_doc("Purchase Order", name)


@frappe.whitelist()
def get_supplier_wise_purchase_orders(suppliers):
    datas = []
    for order in frappe.get_list(
        "Purchase Order", filters={"supplier_name": ["in", suppliers]}
    ):
        datas.append(frappe.get_doc("Purchase Order", order["name"]))
    return datas


@frappe.whitelist()
def get_purchase_order_pdf(name):
    return download_pdf(doctype="Purchase Order", name=name)


@frappe.whitelist()
def get_purchase_invoices(name=None, start=0, length=20, from_date=None, to_date=None):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Purchase Invoice")
    if data:
        return data
    ##############################################
    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Supplier":
        if name:
            try:
                purchase_invoices = frappe.get_doc("Purchase Invoice", name).as_dict()
                result = {}
                for field in PI_FIELDS[1:]:
                    result[field] = purchase_invoices.get(field)
                result["doctype"] = "Purchase Invoice"
                return {
                    "status": "success",
                    "message": {"purchase_invoices": result},
                }

            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}
        purchase_invoices = frappe.get_all(
            "Purchase Invoice",
            filters={"supplier": docname},
            fields=PI_FIELDS,
            order_by="creation desc",
            start=start,
            page_length=length,
        )

        return {
            "status": "success",
            "message": {"purchase_invoices": purchase_invoices},
        }
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def get_purchase_invoice_byname(name):
    return frappe.get_doc("Purchase Invoice", name)


@frappe.whitelist()
def get_supplier_wise_purchase_invoices(suppliers):
    datas = []
    for invoice in frappe.get_list(
        "Purchase Invoice", filters={"supplier_name": ["in", suppliers]}
    ):
        datas.append(frappe.get_doc("Purchase Invoice", invoice["name"]))
    return datas


@frappe.whitelist()
def get_purchase_invoice_pdf(name):
    return download_pdf(doctype="Purchase Invoice", name=name)


@frappe.whitelist()
def get_rfqs(name=None, start=0, length=20, from_date=None, to_date=None):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Request for Quotation")
    if data:
        return data
    ##############################################
    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Supplier":
        if name:
            try:
                rfqs = frappe.get_doc("Request for Quotation", name).as_dict()
                result = {}
                for field in RFQ_FIELDS[1:]:
                    result[field] = rfqs.get(field)
                result["doctype"] = "Request for Quotation"
                return {"status": "success", "message": {"rfqs": result}}

            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}

        related_rfqs = frappe.get_all(
            "Request for Quotation Supplier",
            filters={"supplier": docname},
            pluck="parent",
        )
        if related_rfqs:
            rfqs = frappe.get_all(
                "Request for Quotation",
                filters={"name": ["in", related_rfqs]},
                fields=RFQ_FIELDS,
                order_by="creation desc",
                start=start,
                page_length=length,
            )
            return {"status": "success", "message": {"rfqs": rfqs}}
        else:
            frappe.local.response.http_status_code = 404
            return {"status": "error", "message": "No such record found"}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def get_rfq_byname(name):
    return frappe.get_doc("Request for Quotation", name)


@frappe.whitelist()
def get_supplier_wise_rfq(suppliers):
    datas = []
    for rfq in frappe.get_list(
        "Request for Quotation", filters={"supplier_name": ["in", suppliers]}
    ):
        datas.append(frappe.get_doc("Request for Quotation", rfq["name"]))
    return datas


@frappe.whitelist()
def get_rfq_pdf(name):
    return download_pdf(doctype="Request for Quotation", name=name)


@frappe.whitelist()
def get_supplier_quotations(
    name=None, start=0, length=20, from_date=None, to_date=None
):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Supplier Quotation")
    if data:
        return data
    ##############################################

    # doctype, docname = get_user()
    # if doctype == "Supplier":
    #     return frappe.get_all("Supplier Quotation", {
    #         "supplier_name": docname
    #     }, fields=["*"], order_by="creation desc", start=start, page_length=length)

    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Supplier":
        if name:
            try:
                supplier_quotations = frappe.get_doc(
                    "Supplier Quotation", name
                ).as_dict()
                result = {}
                for field in SQ_FIELDS[1:]:
                    result[field] = supplier_quotations.get(field)
                result["doctype"] = "Supplier Quotation"
                return {
                    "status": "success",
                    "message": {"supplier_quotations": result},
                }
            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}
        supplier_quotations = frappe.get_all(
            "Supplier Quotation",
            filters={"supplier": docname},
            fields=SQ_FIELDS,
            order_by="creation desc",
            start=start,
            page_length=length,
        )

        return {
            "status": "success",
            "message": {"supplier_quotations": supplier_quotations},
        }
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def get_supplier_quotation_byname(name):
    return frappe.get_doc("Supplier Quotation", name)


@frappe.whitelist()
def get_supplier_wise_supplier_quotations(suppliers):
    datas = []
    for quotation in frappe.get_list(
        "Supplier Quotation", filters={"supplier_name": ["in", suppliers]}
    ):
        datas.append(frappe.get_doc("Supplier Quotation", quotation["name"]))
    return datas


@frappe.whitelist()
def get_supplier_quotation_pdf(name):
    return download_pdf(doctype="Supplier Quotation", name=name)


@frappe.whitelist()
def get_opportunities(name=None, start=0, length=20, from_date=None, to_date=None):
    # adding code for old portal linked with production server
    # remove after new portal is live
    data = check_if_satya("Opportunity")
    if data:
        return data
    ##############################################

    # doctype, docname = get_user()
    # if doctype == "Customer":
    #     return frappe.get_all("Opportunity", {
    #         "customer_name": docname
    #     }, fields=["*"], order_by="creation desc", start=start, page_length=length)

    if start:
        start = cint(start, 0)
    if length:
        length = cint(length, 20)

    doctype, docname = get_user()
    if doctype == "Customer":
        if name:
            try:
                opportunities = frappe.get_doc("Opportunity", name).as_dict()
                result = {}
                for field in OPPORTUNITY_FIELDS[1:]:
                    result[field] = opportunities.get(field)
                result["doctype"] = "Opportunity"
                return {
                    "status": "success",
                    "message": {"opportunities": result},
                }

            except:
                frappe.local.response.http_status_code = 404
                return {"status": "error", "message": "No such record found"}
        opportunities = frappe.get_all(
            "Opportunity",
            filters={"party_name": docname},
            fields=OPPORTUNITY_FIELDS,
            order_by="creation desc",
            start=start,
            page_length=length,
        )

        return {"status": "success", "message": {"opportunities": opportunities}}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}


@frappe.whitelist()
def download_pdf(doctype, name):
    try:
        doc = frappe.get_doc(doctype, name)
    except frappe.DoesNotExistError:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "No such record found"}
    try:
        frappe.flags.ignore_print_permissions = 1
        format = get_format(doctype)
        html = frappe.get_print(doctype, name, format, doc=doc, no_letterhead=0)
        frappe.local.response.filename = "{name}.pdf".format(
            name=name.replace(" ", "-").replace("/", "-")
        )
        frappe.local.response.filecontent = get_pdf(html)
        frappe.local.response.type = "pdf"
    except:
        frappe.local.response.http_status_code = 500
        frappe.log_error("Download Pdf Api Error", frappe.get_traceback())
        return {"status": "error", "message": "An unexpected error has occurred"}


@frappe.whitelist()
def send_enquiry(products, location):
    if not products or not products.get("list"):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "Improper products parameter"}

    if not location or not (isinstance(location, str)):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "Improper location parameter"}

    doctype, docname = get_user()
    if doctype == "Customer":
        try:
            with_items = 0
            doc = frappe.get_doc(
                {
                    "doctype": "Opportunity",
                    "party_name": docname,
                    "opportunity_from": "Customer",
                    "opportunity_type": "Sales",
                    "location": location,
                    "source": "Existing Customer",
                    # "opportunity_amount": "",
                }
            )
            for item in products.get("list"):
                item_doc = frappe.db.get("Item", item.get("item_code"))
                if not item_doc:
                    if not item.get("item_name"):
                        frappe.local.response.http_status_code = 404
                        return {
                            "status": "error",
                            "message": "Improper products parameter",
                        }
                    doc.append(
                        "unidentified_items",
                        {
                            "item_name": item.get("item_name"),
                            "quantity": item.get("quantity"),
                            "category": item.get("category"),
                            # "uom": item_doc.get("stock_uom"),
                        },
                    )
                    with_items = 1
                else:
                    doc.append(
                        "items",
                        {
                            "item_code": item.get("item_code"),
                            "qty": item.get("quantity"),
                            "uom": item_doc.get("stock_uom"),
                        },
                    )
                    with_items = 1
            doc.with_items = with_items
            doc.insert(ignore_permissions=True, ignore_mandatory=True)
            frappe.db.commit()
            return {"status": "success", "message": "Request saved successfully"}

        except:
            frappe.log_error("Send Enquiry Error", frappe.get_traceback())
            frappe.local.response.http_status_code = 500
            return {"status": "error", "message": "An error has occurred"}
    else:
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "User must be a customer"}


@frappe.whitelist()
def get_opportunity_byname(name):
    return frappe.get_doc("Opportunity", name)


@frappe.whitelist()
def get_customer_wise_opportunities(customers):
    datas = []
    for opportunity in frappe.get_list(
        "Opportunity", filters={"customer_name": ["in", customers]}
    ):
        datas.append(frappe.get_doc("Opportunity", opportunity["name"]))
    return datas


@frappe.whitelist()
def get_opportunity_pdf(name):
    return download_pdf(doctype="Opportunity", name=name)


@frappe.whitelist()
def get_general_ledger_pdf(
    company,
    group_by,
    from_date,
    to_date,
    currency=None,
    accounts=[],
    party_type=None,
    party=None,
):
    base_template_path = "frappe/www/printview.html"

    template_path = "aksum/templates/general_ledger.html"

    filter_data = {
        "company": company,
        "group_by": group_by,
        "from_date": from_date,
        "to_date": to_date,
        "cost_center": [],
        "project": [],
        "include_dimensions": 1,
    }
    if accounts:
        filter_data.update({"account": accounts})
    if party_type and party:
        filter_data.update({"party_type": party_type, "party": [party]})
    if currency:
        filter_data.update({"presentation_currency": currency})

    filters = frappe._dict(filter_data)

    col, res = get_soa(filters)
    for x in [0, -2, -1]:
        res[x]["account"] = res[x]["account"].replace("'", "")

    output = PdfFileWriter()
    html = frappe.render_template(
        template_path,
        {"filters": filters, "data": res},
    )

    html = frappe.render_template(
        base_template_path,
        {
            "body": html,
            "print_style": get_print_style(),
            "title": "General Ledger Statement",
        },
    )

    get_pdf(html, {"orientation": "Landscape"}, output=output)
    frappe.local.response.filename = f"General Ledger Statement.pdf"
    frappe.local.response.filecontent = read_multi_pdf(output)
    frappe.local.response.type = "download"


@frappe.whitelist(allow_guest=True)
def get_ui_resource(type):
    try:
        # add error check for if user not found or contact not found
        doctype, docname = get_user()
        fields = ["attachment as image"]
        if doctype:
            if doctype == "Customer":
                fields.append("customer_cta as cta")
            elif doctype == "Supplier":
                fields.append("supplier_cta as cta")
        else:
            fields.append("common_cta as cta")
        resources = frappe.get_all(
            "App UI Resource",
            filters={"type": type},
            order_by="idx asc",
            fields=fields,
        )
        if resources:
            for res in resources:
                res["image"] = get_url(res["image"]) if res.get("image") else ""
            return {"status": "success", "message": resources}
        else:
            frappe.local.response.http_status_code = 404
            return {"status": "error", "message": "No such resource found"}

    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}


@frappe.whitelist()
def get_profile():
    auth = frappe.local.request.headers.get("Authorization")
    doctype = ""
    docname = ""
    if auth and len(auth.split(" ")) == 2:
        api_key = auth.split(" ")[1].split(":")[0]
        user = frappe.db.get("User", {"api_key": api_key})
    else:
        if frappe.session.user != "Guest":
            user = frappe.db.get("User", {"name": frappe.session.user})
    if user:
        email = user.email
        if email:
            contact = frappe.db.get("Contact", {"email_id": email})
            if contact:
                contact = frappe.get_doc("Contact", contact.name)
                for link in contact.links:
                    if link.link_doctype in ["Customer", "Supplier"]:
                        doctype = link.link_doctype
                        docname = link.link_name
                        break
            if docname:
                saved_address = frappe.get_all(
                    "Dynamic Link",
                    filters={
                        "parenttype": "Address",
                        "link_doctype": doctype,
                        "link_name": docname,
                    },
                    pluck="parent",
                )
                address_doc = {}
                if saved_address:
                    address_doc = frappe.get_doc("Address", saved_address[0])

                doc = frappe.get_doc(doctype, docname)
                frappe.local.response.http_status_code = 200
                return {
                    "status": "success",
                    "message": {
                        "name": user.full_name,
                        "pan": doc.pan,
                        "company_name": (
                            doc.customer_name
                            if doctype == "Customer"
                            else doc.supplier_name
                        ),
                        "gst": doc.gst,
                        "phone": contact.phone or user.get("mobile_no"),
                        "cin": doc.cin,
                        "email": email,
                        "turnover": doc.turn_over,
                        "address": address_doc.get("address_line1"),
                    },
                }


@frappe.whitelist()
def update_profile(name, pan, company_name, gst, phone, cin, email, turnover, address):
    auth = frappe.local.request.headers.get("Authorization")
    doctype = ""
    docname = ""
    request_params = json.loads(frappe.local.request.data)
    params = ["pan", "company_name", "gst", "phone", "cin", "turnover", "address"]
    if auth and len(auth.split(" ")) == 2:
        api_key = auth.split(" ")[1].split(":")[0]
        user = frappe.db.get("User", {"api_key": api_key})
    else:
        if frappe.session.user != "Guest":
            user = frappe.db.get("User", {"name": frappe.session.user})

    if user:
        user = frappe.get_doc("User", user.name)
        if user.full_name != name:
            user.first_name = name
            user.save(ignore_permissions=True)
        email = user.email
        if email:
            contact = frappe.db.get("Contact", {"email_id": email})
            if contact:
                contact = frappe.get_doc("Contact", contact.name)
            for link in contact.links:
                if link.link_doctype in ["Customer", "Supplier"]:
                    doctype = link.link_doctype
                    docname = link.link_name
                    break
            if doctype and docname:
                doc = frappe.get_doc(doctype, docname)
                for p in params:
                    if request_params.get(p) and doc.get(p) != request_params.get(p):
                        doc.set(p, request_params.get(p))
                if request_params.get("turnover") and doc.get(
                    "turn_over"
                ) != request_params.get("turnover"):
                    doc.set("turn_over", request_params.get("turnover"))
                if request_params.get("address"):
                    saved_address = frappe.get_all(
                        "Dynamic Link",
                        filters={
                            "parenttype": "Address",
                            "link_doctype": doctype,
                            "link_name": docname,
                        },
                        pluck="parent",
                    )
                    if saved_address:
                        address_doc = frappe.get_doc("Address", saved_address[0])
                        address_doc.address_line1 = request_params.get("address")
                        address_doc.save(ignore_permissions=True)
                    else:
                        address_doc = frappe.get_doc(
                            {
                                "doctype": "Address",
                                "address_title": docname,
                                "address_type": "Billing",
                                "address_line1": request_params.get("address"),
                                "city": "None",
                            }
                        )
                        address_doc.append(
                            "links", {"link_doctype": doctype, "link_name": docname}
                        )
                        address_doc.save(ignore_permissions=True)
                    frappe.db.commit()
                if doctype == "Supplier":
                    doc.set("supplier_name", request_params.get("company_name"))
                elif doctype == "Customer":
                    doc.set("customer_name", request_params.get("company_name"))
                # TODO should we rename doc.name also ?
                doc.save(ignore_permissions=True)
                frappe.local.response.http_status_code = 200
                return {
                    "status": "success",
                    "message": "Profile updated successfully",
                }


@frappe.whitelist(allow_guest=True)
def contact_us(name=None, company=None, email=None, phone=None, message=None):
    try:
        doctype, docname = get_user()
        if not doctype and not docname:
            if not (name and company and email and phone):
                frappe.local.response.http_status_code = 400
                return {
                    "status": "error",
                    "message": "Mandatory parameters are missing",
                }
        if not message:
            frappe.local.response.http_status_code = 400
            return {
                "status": "error",
                "message": "Mandatory parameters are missing",
            }

        doc = frappe.get_doc(
            {
                "doctype": "Contact Us",
                "full_name": name,
                "company_name": company,
                "email_id": email,
                "phone": phone,
                "notes": json.dumps(message),
            }
        )
        if doctype and docname:
            doc.update({"linked_party": doctype, "party_name": docname})
        doc.insert(ignore_permissions=True)
        frappe.db.commit()
        return {"status": "success", "message": "Information saved successfully"}
    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}


def get_categories(parent="All Item Groups"):
    try:
        # always gets child categories
        categories = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": parent, "show_in_website": 1},
            fields=["name", "image", "slug"],
        )
        if not categories:
            category_name = find_category_from_slug(parent)
            if category_name:
                categories = frappe.get_all(
                    "Item Group",
                    filters={
                        "parent_item_group": category_name,
                        "show_in_website": 1,
                    },
                    fields=["name", "image", "route", "slug"],
                )
        if not categories and parent != "All Item Groups":
            parent_doc = frappe.db.get("Item Group", parent)
            parent_item_group = (
                parent_doc.get("parent_item_group") if parent_doc else None
            )
            if parent_item_group:
                if parent_item_group == "All Item Groups":
                    # get child categories
                    categories = frappe.get_all(
                        "Item Group",
                        filters={
                            "parent_item_group": "All Item Groups",
                            "show_in_website": 1,
                        },
                        fields=["name", "image", "slug"],
                    )
                else:
                    # get sister categories
                    categories = frappe.get_all(
                        "Item Group",
                        filters={
                            "parent_item_group": parent_item_group,
                            "show_in_website": 1,
                        },
                        fields=["name", "image", "slug"],
                    )
        for c in categories:
            if c.get("image"):
                c["image"] = get_url(c["image"])
        return categories
    except:
        return []


# @frappe.whitelist(allow_guest=True)
# def get_sub_categories(category):
#     try:
#         categories = frappe.get_all(
#             "Item Group",
#             filters={"parent_item_group": category},
#             fields=["name", "image"],
#         )
#         for c in categories:
#             if c["image"]:
#                 c["image"] = get_url() + c["image"]
#         return {"status": "success", "message": categories}
#     except:
#         frappe.local.response.http_status_code = 500
#         return {"status": "error", "message": "An error occurred"}


# @frappe.whitelist(allow_guest=True)
# def get_products_by_categories(category=None, sub_category=None):
#     try:
#         if category:
#             sub_categories = frappe.get_all(
#                 "Item Group", filters={"parent_item_group": category}, pluck="name"
#             )
#             if sub_categories:
#                 sub_categories.append(category)
#                 products = frappe.get_all(
#                     "Item", filters={"item_group": ["in", sub_categories]}, pluck="name"
#                 )
#                 return {"status": "success", "message": products}
#             else:
#                 return {"status": "success", "message": []}
#         elif sub_category:
#             products = frappe.get_all(
#                 "Item", filters={"item_group": sub_category}, pluck="name"
#             )
#             return {"status": "success", "message": products}

#     except:
#         frappe.local.response.http_status_code = 500
#         return {"status": "error", "message": "An error occurred"}


def get_item_details(items):
    try:
        result = []
        for item in items:
            # category = ""
            # sub_category = ""
            item = frappe.get_doc("Item", item)
            # if item.item_group:
            #     parent_category = frappe.get_doc(
            #         "Item Group", item.item_group
            #     ).parent_item_group

            #     if parent_category in ["", "All Item Groups"]:
            #         category = item.item_group
            #         sub_category = ""
            #     else:
            #         category = parent_category
            #         sub_category = item.item_group

            result.append(
                {
                    "item_code": item.item_code,
                    "item_name": item.item_name,
                    "category": (
                        item.item_group if item.item_group != "All Item Groups" else ""
                    ),
                    # "sub_category": sub_category,
                    "uom": item.stock_uom,
                    # "brand": item.brand,
                    # "description": item.description,
                    "image": get_url(item.image) if item.image else "",
                }
            )
        return result
    except:
        return []


def get_top_products(start, length):
    try:
        items = frappe.get_all(
            "Item",
            pluck="name",
            order_by="creation desc",
            start=start,
            page_length=length,
        )
        products = get_item_details(items)

        return products
    except:
        # frappe.local.response.http_status_code = 500
        # return {"status": "error", "message": "An error occurred"}
        return []


# @frappe.whitelist(allow_guest=True)
# def get_products(category=None, sub_category=None, top_products=False):
#     try:
#         if top_products:
#             return get_top_products()
#         if not category and not sub_category:
#             # if no parameter, return all categories
#             return {"status": "success", "message": {"categories": get_categories()}}
#         elif category and not sub_category:
#             # if category is given, return all subcategories and products
#             sub_categories = get_categories(category)
#             all_categories = [sub_category.name for sub_category in sub_categories]
#             all_categories.append(category)
#             products = frappe.get_all(
#                 "Item",
#                 filters={"item_group": ["in", all_categories]},
#                 pluck="name",
#             )
#             products = get_item_details(products)
#             return {
#                 "status": "success",
#                 "message": {
#                     "sub_categories": sub_categories,
#                     "products": products,
#                 },
#             }

#         elif sub_category:
#             # if category and subcategory are given, return all subcategory products
#             products = frappe.get_all(
#                 "Item", filters={"item_group": sub_category}, pluck="name"
#             )
#             products = get_item_details(products)
#             return {
#                 "status": "success",
#                 "message": {
#                     "products": products,
#                 },
#             }
#     except:
#         frappe.local.response.http_status_code = 500
#         return {"status": "error", "message": "An error occurred"}


@frappe.whitelist(allow_guest=True)
def get_products(category=None, start=0, length=20):
    try:
        if start:
            start = cint(start, 0)
        if length:
            length = cint(length, 20)

        if not category:
            topmost_categories = frappe.get_all(
                "Item Group",
                filters={
                    "name": ["!=", "All Item Groups"],
                    "parent_item_group": "All Item Groups",
                    "show_in_website": 1,
                },
                fields=["name", "image", "slug"],
            )
            # lower_categories = frappe.get_all(
            #     "Item Group",
            #     filters={
            #         "name": ["!=", "All Item Groups"],
            #         "parent_item_group": ["!=", "All Item Groups"],
            #     },
            #     fields=["name", "image"],
            # )
            categories = topmost_categories  # + lower_categories
            for c in categories:
                if c.get("image"):
                    c["image"] = get_url(c["image"])

            top_products = get_top_products(start, length)
            parent_chain = []
            return {
                "status": "success",
                "message": {
                    "categories": categories,
                    "products": top_products,
                    "parent_chain": parent_chain,
                },
            }

        elif category:
            # if category is given, return all subcategories and products
            category = find_category_from_slug(category)
            categories = get_categories(category)
            products = []
            sub_categories = frappe.get_all(
                "Item Group",
                filters={"parent_item_group": category, "show_in_website": 1},
                pluck="name",
            )
            sub_categories.append(category)
            products = frappe.get_all(
                "Item",
                filters={"item_group": ["in", sub_categories]},
                pluck="name",
                start=start,
                page_length=length,
            )
            products = get_item_details(products)
            parent_chain = get_parent_chain(category, [])
            return {
                "status": "success",
                "message": {
                    "categories": categories,
                    "products": products,
                    "parent_chain": parent_chain,
                },
            }
    except:
        frappe.log_error(frappe.get_traceback(), "Get Products")
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}


def get_parent_chain(parent, chain=[]):
    parent_doc = frappe.db.get("Item Group", parent)
    if parent_doc:
        if parent_doc.get("parent_item_group") == "All Item Groups":
            chain.reverse()
            return chain
        else:
            chain.append(parent_doc.get("parent_item_group"))
            return get_parent_chain(parent_doc.get("parent_item_group"), chain)


@frappe.whitelist(allow_guest=True)
def get_all_categories():
    try:
        categories = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": "All Item Groups", "show_in_website": 1},
            pluck="name",
        )
        return {"status": "success", "message": {"categories": categories}}
    except:
        return {"status": "error", "message": {"categories": []}}


@frappe.whitelist(allow_guest=True)
def get_sub_categories(category):
    try:
        categories = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": category, "show_in_website": 1},
            pluck="name",
        )
        return {"status": "success", "message": {"categories": categories}}
    except:
        return {"status": "error", "message": {"categories": []}}


def get_user():
    auth = frappe.local.request.headers.get("Authorization")
    doctype = ""
    docname = ""
    user = None
    if auth and len(auth.split(" ")) == 2:
        api_key = auth.split(" ")[1].split(":")[0]
        user = frappe.db.get("User", {"api_key": api_key})
    else:
        if frappe.session.user != "Guest":
            user = frappe.db.get("User", {"name": frappe.session.user})
    if user:
        email = user.email
        if email:
            contact = frappe.db.get("Contact", {"email_id": email})
            if contact:
                contact = frappe.get_doc("Contact", contact.name)
                for link in contact.links:
                    if link.link_doctype in ["Customer", "Supplier"]:
                        doctype = link.link_doctype
                        docname = link.link_name
                        break
    return doctype, docname


@frappe.whitelist(allow_guest=True)
def get_all_web_categories():
    try:
        categories = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": "All Item Groups", "show_in_website": 1},
            fields=["name", "image", "route", "slug"],
        )
        for c in categories:
            if c.get("image"):
                c["image"] = get_url(c["image"])

        return {"status": "success", "message": {"categories": categories}}
    except:
        return {"status": "error", "message": {"categories": []}}


@frappe.whitelist(allow_guest=True)
def get_web_sub_categories(category):
    try:
        categories = frappe.get_all(
            "Item Group",
            filters={"parent_item_group": category, "show_in_website": 1},
            fields=["name", "image", "route", "slug"],
        )
        if not categories:
            category_name = find_category_from_slug(category)
            if category_name:
                categories = frappe.get_all(
                    "Item Group",
                    filters={
                        "parent_item_group": category_name,
                        "show_in_website": 1,
                    },
                    fields=["name", "image", "route", "slug"],
                )

        for c in categories:
            if c.get("image"):
                c["image"] = get_url(c["image"])

        return {"status": "success", "message": {"categories": categories}}
    except:
        return {"status": "error", "message": {"categories": []}}


@frappe.whitelist(allow_guest=True)
def get_web_ui_resource(type=None):
    try:
        if not frappe.get_single("Web UI Integration").enabled:
            frappe.local.response.http_status_code = 404
            return {"status": "error", "message": "No such resource found"}

        # add error check for if user not found or contact not found
        # doctype, docname = get_user()
        filters = {"enabled": 1}
        if type:
            filters["type"] = type
        # if doctype:
        #     filters["role"] = doctype
        resources = frappe.get_all(
            "Web UI Resource",
            filters=filters,
            order_by="idx asc",
            fields=[
                "name as id",
                "type",
                "section_name",
                "title",
                "description",
                "image",
                "url",
                "target",
                "date",
                "reviews",
            ],
        )
        data_dict = {}
        if resources:
            for res in resources:
                res["image"] = get_url(res["image"]) if res.get("image") else ""
                if res.get("type"):
                    if res.get("type") in data_dict:
                        data_dict[res.get("type")].append(res)
                    else:
                        data_dict[res.get("type")] = [res]
            return {"status": "success", "message": data_dict}
        else:
            frappe.local.response.http_status_code = 404
            return {"status": "error", "message": "No such resource found"}

    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}


ALLOWED_MIMETYPES = ("image/png", "image/jpeg", "application/pdf")


@frappe.whitelist()
def upload_file():
    try:
        user = None
        if frappe.session.user == "Guest":
            if frappe.get_system_settings("allow_guests_to_upload_files"):
                ignore_permissions = True
            else:
                return
        else:
            user = frappe.get_doc("User", frappe.session.user)
            ignore_permissions = True

        files = frappe.request.files
        is_private = frappe.form_dict.is_private
        doctype = frappe.form_dict.doctype
        docname = frappe.form_dict.docname
        fieldname = frappe.form_dict.fieldname
        file_url = frappe.form_dict.file_url
        folder = frappe.form_dict.folder or "Home"
        method = frappe.form_dict.method
        filename = frappe.form_dict.file_name
        content = None

        if "file" in files:
            file = files["file"]
            content = file.stream.read()
            filename = file.filename

        frappe.local.uploaded_file = content
        frappe.local.uploaded_filename = filename

        if content is not None:
            import mimetypes

            filetype = mimetypes.guess_type(filename)[0]
            if filetype not in ALLOWED_MIMETYPES:
                frappe.log_error(frappe.get_traceback())
                frappe.local.response.http_status_code = 400
                return {
                    "status": "error",
                    "message": "You can only upload JPG, PNG or PDF files.",
                }

        if method:
            method = frappe.get_attr(method)
            is_whitelisted(method)
            return method()
        else:
            ret = frappe.get_doc(
                {
                    "doctype": "File",
                    "attached_to_doctype": doctype,
                    "attached_to_name": docname,
                    "attached_to_field": fieldname,
                    "folder": folder,
                    "file_name": filename,
                    "file_url": file_url,
                    "is_private": cint(is_private),
                    "content": content,
                }
            )
            ret.save(ignore_permissions=ignore_permissions)
            return ret
    except:
        frappe.log_error(frappe.get_traceback())
        frappe.local.response.http_status_code = 400
        return {
            "status": "error",
            "message": "An unexpected error occurred.",
        }


@frappe.whitelist(allow_guest=True)
def subscribe(email, email_group="Website"):
    try:
        if not frappe.db.exists("Email Group", email_group):
            frappe.get_doc({"doctype": "Email Group", "title": email_group}).insert(
                ignore_permissions=True
            )

        frappe.flags.ignore_permissions = True

        add_subscribers(email_group, email)
        frappe.db.commit()
        frappe.local.response.http_status_code = 200
        return {
            "status": "success",
            "message": "Subscribed to newsletters successfully",
        }

        # frappe.respond_as_web_page(
        # 	_("Confirmed"),
        # 	_("{0} has been successfully added to the Email Group.").format(email),
        # 	indicator_color="green",
        # )
    except:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}


@frappe.whitelist(allow_guest=True)
def search_products(txt, start=0, length=20):
    try:
        items = frappe.get_all(
            "Item",
            pluck="name",
            filters={"item_name": ("like", f"%{txt}%")},
            start=start,
            page_length=length,
        )
        items = get_item_details(items)
        frappe.local.response.http_status_code = 200
        return {
            "status": "success",
            "message": items,
        }
    except:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "message": "An unexpected error occurred",
        }


@frappe.whitelist(allow_guest=True)
def get_brands():
    try:
        brands = frappe.get_all("Brand", fields=["brand", "image", "slug"])
        brands = [
            {
                "brand": brand.get("brand"),
                "image": get_url(brand["image"]) if brand.get("image") else "",
                "slug": brand.get("slug"),
            }
            for brand in brands
        ]
        frappe.local.response.http_status_code = 200
        return {
            "status": "success",
            "message": brands,
        }
    except:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "message": "An unexpected error occurred",
        }


@frappe.whitelist(allow_guest=True)
def get_web_products(
    txt=None, category=None, business_line=None, brand=None, start=0, length=20
):
    try:
        if start:
            start = cint(start, 0)
        if length:
            length = cint(length, 20)

        filters = {}
        if txt:
            filters["item_name"] = ("like", f"%{txt}%")
        if category:
            filters["item_group"] = category
        if brand:
            brand = find_brand_from_slug(brand)
            filters["brand"] = brand
        if business_line:
            business_line = find_bline_from_slug(business_line)
            filters["business_line"] = business_line

        items = frappe.get_all(
            "Item",
            pluck="name",
            filters=filters,
            start=start,
            page_length=length,
        )
        items = get_item_details(items)
        frappe.local.response.http_status_code = 200
        return {
            "status": "success",
            "message": items,
        }
    except:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "message": "An unexpected error occurred",
        }


@frappe.whitelist(allow_guest=True)
def get_business_lines():
    try:
        blines = frappe.get_all(
            "Business Line", fields=["business_line", "slug", "image"]
        )
        for bline in blines:
            bline["image"] = get_url(bline["image"]) if bline.get("image") else ""
        frappe.local.response.http_status_code = 200
        return {
            "status": "success",
            "message": blines,
        }
    except:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "message": "An unexpected error occurred",
        }


def check_if_satya(doctype):
    data = []
    # if frappe.db.get("User", {"api_key": token})
    if frappe.session.user == "satya.allaka@aksum.co.in":
        for doc in frappe.get_list(doctype):
            data.append(frappe.get_doc(doctype, doc["name"]))
    return data


def find_category_from_slug(slug):
    category_name = frappe.get_all(
        "Item Group",
        filters={"show_in_website": 1},
        or_filters={"slug": slug, "item_group_name": slug},
        pluck="name",
    )
    if category_name:
        for c_name in category_name:
            if len(c_name) == len(slug):
                return c_name
    else:
        return ""


@frappe.whitelist(allow_guest=True)
def submit_job_application(
    full_name=None, email=None, phone=None, address=None, city=None, state=None
):
    try:
        frappe.session.user = "Administrator"
        doc = frappe.get_doc(
            {
                "doctype": "Job Applicant",
                "applicant_name": full_name,
                "email_id": email,
                "phone_number": phone,
                "current_address": address,
                "city": city,
                "state": state,
            }
        ).insert(ignore_permissions=True)
        frappe.form_dict.doctype = "Job Applicant"
        frappe.form_dict.docname = doc.name
        frappe.form_dict.fieldname = "resume_attachment"
        file_uploaded = upload_file()
        if (
            frappe.local.response.http_status_code == 400
            or file_uploaded.get("status") == "error"
        ):
            return file_uploaded
        doc.resume_attachment = file_uploaded.get("file_url")
        doc.save()
        frappe.local.response.http_status_code = 200
        return {"status": "success", "message": "Information saved successfully"}

    except:
        frappe.log_error(frappe.get_traceback())
        frappe.local.response.http_status_code = 400
        return {
            "status": "error",
            "message": "An unexpected error occurred.",
        }


@frappe.whitelist(allow_guest=True)
def get_slug_name(slug, doctype=None):
    try:
        name = ""
        if doctype == "Brand":
            name = find_brand_from_slug(slug)
        elif doctype == "Business Line":
            name = find_bline_from_slug(slug)
        else:
            name = find_category_from_slug(slug)
        frappe.local.response.http_status_code = 200
        return {
            "status": "success",
            "message": name,
        }
    except:
        frappe.log_error(frappe.get_traceback())
        frappe.local.response.http_status_code = 400
        return {
            "status": "error",
            "message": "",
        }


def find_brand_from_slug(slug):
    brand_name = frappe.get_all(
        "Brand",
        or_filters={"slug": slug, "brand": slug},
        pluck="name",
    )
    if brand_name:
        for b_name in brand_name:
            if len(b_name) == len(slug):
                return b_name
    else:
        return ""


def find_bline_from_slug(slug):
    bline_name = frappe.get_all(
        "Business Line",
        or_filters={"slug": slug, "business_line": slug},
        pluck="name",
    )
    if bline_name:
        for b_name in bline_name:
            if len(b_name) == len(slug):
                return b_name
    else:
        return ""


def get_format(doctype):
    formats = frappe.get_all(
        "Web Print Format",
        filters={"doc_type": doctype, "enabled": 1, "parent": "Web UI Integration"},
        pluck="print_format",
        limit=1,
    )

    return formats[0] if formats else None


#APIs to get the most recent order for WhatsApp Bot
@frappe.whitelist(allow_guest=True)
def most_recent_order(mobile_no, start=0, length=500):
    try:
        data = frappe.db.sql("""
            SELECT
                si.po_no as 'PO',
                si.due_date as "Payment Due Date",
                si.grand_total as 'Order Amount',
                si.outstanding_amount as 'Outstanding Amount'
            FROM `tabSales Invoice` si
            JOIN `tabContact` c ON si.contact_person = c.name
            WHERE c.mobile_no = %s
            ORDER BY si.name DESC
            LIMIT 1;
        """, (mobile_no,), as_dict=True)

        if data:
            frappe.local.response.http_status_code = 200
            return {
                "status": "Success",
                "message": data
            }
        else:
            frappe.local.response.http_status_code = 404
            return {
                "status": "Failed",
                "message": "Data Not Available"
            }
    except Exception as e:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "message": "An unexpected error occurred: " + str(e),
        }

#APIs to get all outstading order for WhatsApp Bot
@frappe.whitelist(allow_guest=True)
def outstanding_all_orders(mobile_no, start=0, length=500):
    try:
        data = frappe.db.sql("""
            SELECT
                si.po_no as 'PO',
                si.due_date as "Payment Due Date",
                si.grand_total as 'Order Amount',
                si.outstanding_amount as 'Outstanding Amount'
            FROM `tabSales Invoice` si
            JOIN `tabContact` c ON si.contact_person = c.name
            WHERE si.outstanding_amount != 0 AND c.mobile_no = %s;
        """, (mobile_no,), as_dict=True)

        if data:
            frappe.local.response.http_status_code = 200
            return {
                "status": "Success",
                "message": data
            }
        else:
            frappe.local.response.http_status_code = 404
            return {
                "status": "Failed",
                "message": "Data Not Available"
            }
    except Exception as e:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "message": "An unexpected error occurred: " + str(e),



        }

# APIs to get order status for whatsapp bot
@frappe.whitelist(allow_guest=True)
def order_status_tracking(mobile_no, start=0, length=500):
    success_responses = []
    any_condition_matched = False
    
    try:
        data = frappe.db.sql("""
            SELECT DISTINCT
                q.name AS 'quotation',
                so.name AS 'so',
                si.name AS 'si',
                so.docstatus AS 'docso',
                si.docstatus AS 'docsi'
            FROM `tabQuotation` q
            JOIN `tabContact` c ON q.contact_person = c.name 
            LEFT JOIN `tabSales Order` so ON q.party_name = so.customer
            LEFT JOIN `tabSales Invoice` si ON q.party_name = si.customer
            WHERE q.docstatus = 1 AND c.mobile_no = %s
            ORDER BY q.name DESC, so.name DESC, si.name DESC
            LIMIT 1;
        """, (mobile_no,), as_dict=True)
        
        if data:
            if data[0]['quotation']:
                success_responses.append({
                    "status": "Order Received",
                    "quotation": data[0]['quotation']
                })
                any_condition_matched = True
            if data[0]['so'] and data[0]['quotation'] and data[0]['docso'] == 1:
                success_responses.append({
                    "status": "Order Accepted",
                    "sales_order": data[0]['so']
                })
                any_condition_matched = True
            if data[0]['si'] and data[0]['so'] and data[0]['quotation'] and data[0]['docso'] == 1 and data[0]['docsi'] == 1:
                success_responses.append({
                    "status": "E-WayBill Generated",
                    "sales_invoice": data[0]['si']
                })
                any_condition_matched = True
            if data[0]['si'] and data[0]['so'] and data[0]['quotation'] and data[0]['docso'] == 1 and data[0]['docsi'] == 1:
                success_responses.append({
                    "status": "LR Copies Uploaded",
                    "sales_invoice": data[0]['si']
                })
                any_condition_matched = True
                
            if any_condition_matched:
                frappe.local.response.http_status_code = 200
                return {
                    "status": "Success",
                    "message": success_responses
                }
            else:
                frappe.local.response.http_status_code = 404
                return {
                    "status": "Failed",
                    "message": "No Matching Data Found"
                }
        else:
            frappe.local.response.http_status_code = 404
            return {
                "status": "Failed",
                "message": "Data Not Available"
            }
    except Exception as e:
        frappe.log_error(message=frappe.get_traceback())
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "message": "An unexpected error occurred: " + str(e),
        }
        
# Item code generation by item_group
@frappe.whitelist(allow_guest=True)
def new_item_code_by_item_group(item_group):
    item = frappe.db.get_all(
        'Item',
        filters={'item_group': item_group},
        fields=['name'],
        order_by='creation desc',
        limit=1
    )
    
    if item:
        latest_item_code = item[0]['name']
        match = re.search(r'(\d+)$', latest_item_code)
        if match:
            number_str = match.group(1)
            number_length = len(number_str)
            incremented_number = str(int(number_str) + 1).zfill(number_length)
            new_item_code = latest_item_code[:-number_length] + incremented_number
        else:
            # If no numeric part is found, append 'AA001'
            new_item_code = latest_item_code + 'AA001'
    else:
        # If no items are found, create a new item code with 'AA001'
        new_item_code = item_group.replace(" ", "").upper() + 'AA001'

    return new_item_code