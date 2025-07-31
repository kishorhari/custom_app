import frappe
from frappe import _
from frappe.utils.response import build_response
from werkzeug.wrappers import Response
import json

@frappe.whitelist(allow_guest=False)
def get_suppliers():
    try:
        # Check if user has correct role
        if not frappe.session.user or frappe.session.user == "Guest":
            frappe.throw(_("Unauthorized"), frappe.PermissionError)

        # Fetch suppliers
        suppliers = frappe.db.get_all(
            "Supplier",
            filters={"supplier_group": ["!=", "Service"]},
            fields=[
                "name as supplier_name",
                "supplier_type",
                "gst_category",
                "gstin",
                "supplier_primary_contact",
                "mobile_no",
                "email_id"
            ]
        )

        enriched_suppliers = []

        for s in suppliers:
            # Get category from Product Category Child
            category_entries = frappe.get_all(
                "Product Category",
                filters={"parent": s["supplier_name"], "parentfield": "category"},
                fields=["item_group"]
            )
            category_list = [d.item_group for d in category_entries]

            # Get zone from Zone Child
            zone_entries = frappe.get_all(
                "Zone Child",
                filters={"parent": s["supplier_name"], "parentfield": "zone"},
                fields=["zone"]
            )
            zone_list = [d.zone for d in zone_entries]

            s["category"] = category_list
            s["zone"] = zone_list

            enriched_suppliers.append(s)

        return {
            "status": "success",
            "code": 200,
            "message": "Suppliers fetched successfully.",
            "data": enriched_suppliers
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
        frappe.log_error(frappe.get_traceback(), "Get Suppliers API Error")
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "code": 500,
            "message": f"Internal server error: {str(e)}",
            "data": []
        }
