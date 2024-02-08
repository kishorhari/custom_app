import frappe


def validate():
    form_dict = frappe.local.form_dict
    # authorization_header_sid = frappe.get_request_header("sid", str())
    authorization_header_sid = frappe.get_request_header("Authorization", str())
    if authorization_header_sid:
        user = frappe.db.sql(
            f""" select user from `tabSessions` where sid='{authorization_header_sid}' and status='Active' """,
            as_dict=True,
        )
        if user:
            frappe.set_user(user[0].get("user"))
            frappe.session.sid = authorization_header_sid
            frappe.local.form_dict = form_dict
