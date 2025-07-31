import frappe
from frappe import _

@frappe.whitelist(allow_guest=False)
def get_items():
    try:
        # Authorization check
        if not frappe.session.user or frappe.session.user == "Guest":
            frappe.throw(_("Unauthorized"), frappe.PermissionError)

        # Fetch items where item_group is not "Service"
        items = frappe.get_all(
            "Item",
            filters={"item_group": ["!=", "Service"],"disabled":0},
            fields=[
                "item_code",
                "item_name",
                "gst_hsn_code as hsn",
                "stock_uom as uom"
            ]
        )

        # Append item tax templates from child table
        for item in items:
            tax_templates = frappe.get_all(
                "Item Tax",
                filters={"parent": item["item_code"]},
                fields=["item_tax_template"]
            )
            item["item_tax_templates"] = [t["item_tax_template"] for t in tax_templates]

        return {
            "status": "success",
            "code": 200,
            "message": "Items fetched successfully.",
            "data": items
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
        frappe.log_error(frappe.get_traceback(), "Get Items API Error")
        frappe.local.response.http_status_code = 500
        return {
            "status": "error",
            "code": 500,
            "message": f"Internal server error: {str(e)}",
            "data": []
        }