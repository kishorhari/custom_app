import frappe
from frappe import _

@frappe.whitelist(allow_guest=False)
def get_suppliers():
    try:
        if not frappe.session.user or frappe.session.user == "Guest":
            frappe.throw(_("Unauthorized"), frappe.PermissionError)

        suppliers = frappe.get_all(
            "Supplier",
            filters={
                "supplier_group": ["!=", "Service"],
                "disabled": 0,
                },
            fields=[
                "name",
                "supplier_type",
                "gst_category",
                "gstin",
                "supplier_primary_contact"
            ]
        )

        enriched_data = []

        for s in suppliers:
            contact_name = mobile = email = ""

            if s.supplier_primary_contact:
                contact = frappe.db.get_value(
                    "Contact",
                    s.supplier_primary_contact,
                    ["name", "mobile_no", "email_id"],
                    as_dict=True
                )
                if contact:
                    contact_name = contact.name
                    mobile = contact.mobile_no
                    email = contact.email_id

            # Get Product Category from "Product Category Child"
            category_list = frappe.get_all(
                "Product Category",
                filters={"parent": s.name, "parentfield": "category"},
                fields=["item_group"]
            )
            category_values = [d.item_group for d in category_list]

            # Get Zone from "Zone Child"
            zone_list = frappe.get_all(
                "Zone Child",
                filters={"parent": s.name, "parentfield": "zone"},
                fields=["zone"]
            )
            zone_values = [d.zone for d in zone_list]

            enriched_data.append({
                "supplier_name": s.name,
                "supplier_type": s.supplier_type,
                "gst_category": s.gst_category,
                "gstin": s.gstin,
                "supplier_primary_contact": s.supplier_primary_contact,
                "contact_name": contact_name,
                "mobile_no": mobile,
                "email_id": email,
                "category": category_values,
                "zone": zone_values
            })

        return {
            "status": "success",
            "code": 200,
            "message": "Suppliers fetched successfully.",
            "data": enriched_data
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