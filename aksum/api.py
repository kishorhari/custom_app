# Copyright (c) 2015, Frappe Technologies Pvt. Ltd. and Contributors
# License: MIT. See LICENSE

from __future__ import unicode_literals
from PyPDF2 import PdfFileWriter

import frappe
from frappe.contacts.doctype.contact.contact import get_default_contact
from frappe.www.printview import get_print_style
from frappe.utils.pdf import get_pdf
from frappe.utils.print_format import download_pdf, read_multi_pdf
from frappe.utils.password import update_password
from erpnext.accounts.report.general_ledger.general_ledger import execute as get_soa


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
def get_sales_orders():
    datas = []
    for order in frappe.get_list("Sales Order"):
        datas.append(frappe.get_doc("Sales Order", order["name"]))
    return datas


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
def get_sales_invoices():
    datas = []
    for order in frappe.get_list("Sales Invoice"):
        datas.append(frappe.get_doc("Sales Invoice", order["name"]))
    return datas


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
def get_quotations():
    datas = []
    for order in frappe.get_list("Quotation"):
        datas.append(frappe.get_doc("Quotation", order["name"]))
    return datas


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
def get_purchase_orders():
    datas = []
    for order in frappe.get_list("Purchase Order"):
        datas.append(frappe.get_doc("Purchase Order", order["name"]))
    return datas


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
def get_purchase_invoices():
    datas = []
    for order in frappe.get_list("Purchase Invoice"):
        datas.append(frappe.get_doc("Purchase Invoice", order["name"]))
    return datas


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
def get_rfqs():
    datas = []
    for order in frappe.get_list("Request for Quotation"):
        datas.append(frappe.get_doc("Request for Quotation", order["name"]))
    return datas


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
def get_supplier_quotations():
    datas = []
    for order in frappe.get_list("Supplier Quotation"):
        datas.append(frappe.get_doc("Supplier Quotation", order["name"]))
    return datas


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
def get_opportunities():
    datas = []
    for order in frappe.get_list("Opportunity"):
        datas.append(frappe.get_doc("Opportunity", order["name"]))
    return datas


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
