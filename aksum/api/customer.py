import frappe
from frappe import _
from frappe.utils.response import build_response
from werkzeug.wrappers import Response
import json

@frappe.whitelist(allow_guest=False)
def get_customers():
    try:
        # Ensure user is logged in
        if not frappe.session.user or frappe.session.user == "Guest":
            frappe.throw(_("Unauthorized"), frappe.PermissionError)

        customers = frappe.db.get_all(
            "Customer",
            filters={"disabled":0},
            fields=[
                "name as customer_name",
                "customer_type",
                "gst_category",
                "customer_group",
                "tax_category",
                "gstin",
                "customer_primary_contact",
                "mobile_no",
                "email_id"
            ]
        )

        return {
            "status": "success",
            "code": 200,
            "message": "Customers fetched successfully.",
            "data": customers
        }

    except frappe.PermissionError:
        frappe.local.response.http_status_code = 401
        return {
            "status": "error",
            "code": 401,
            "message": "Unauthorized. Please provide valid API credentials.",
            "data": []
        }

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Get Customers API Error")
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "code": 500,
            "message": f"Internal server error: {str(e)}",
            "data": []
        }
