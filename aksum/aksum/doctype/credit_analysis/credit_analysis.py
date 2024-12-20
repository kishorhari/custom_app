import frappe
import requests
import json
from frappe.utils.nestedset import NestedSet
from frappe import _

class CreditAnalysis(NestedSet):
    pass

@frappe.whitelist(allow_guest = True)
def get_credit_analysis_tree():
    def fetch_node(name, is_root=False):
        doc = frappe.get_doc("Credit Analysis", name)
        children = frappe.get_all("Credit Analysis", filters={"parent_credit_analysis": name}, fields=["name"])
        
        # Fetch credit_condition child table entries for non-root nodes
        credit_conditions = []
        if not is_root and hasattr(doc, 'credit_condition'):
            for cond in doc.credit_condition:
                credit_conditions.append({
                    "max": cond.max,
                    "min": cond.min,
                    "score": cond.score
                })

        # Convert non-serializable fields to serializable types
        weightage = doc.get("weightage_value") if doc.get("weightage_value") is not None else None

        node = {
            "name": doc.name,
            "category_id": doc.category_id,
            "weightage": weightage,
        }
        
        if not is_root:
            node["condition"] = credit_conditions
        
        if children:
            node["children"] = [fetch_node(child.name) for child in children]

        return node
    
    # Find all root nodes where parent_credit_analysis is None
    root_nodes = frappe.get_all("Credit Analysis", filters={"old_parent": ""}, fields=["name"])
    
    if root_nodes:
        # Fetch the entire tree starting from each root node
        tree = [fetch_node(root.name, is_root=True) for root in root_nodes]
        payload = {"tree": tree}

        # Uncomment the return payload line to debug the payload structure
        return payload

        # Send POST request to specified URL without authentication
        url = f"https://aksum.proeffico.com/insertWeightage"

        try:
            response = requests.post(url, data=payload)
            # return response
            response.raise_for_status()  # Check if the request was successful
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"message": str(e)}

    else:
        return {"message": "No root nodes found"}

# To show the category details
@frappe.whitelist(allow_guest=True)
def get_categories_details(name):
    try:
        doc = frappe.get_doc("Credit Analysis", name)
        categories_details = {
            "category_id": doc.category_id,
            "weightage_value": doc.weightage_value,
            "parent": doc.parent_credit_analysis
        }
        # Add CORS headers manually
        frappe.local.response["Content-Type"] = "application/json"
        frappe.local.response["Access-Control-Allow-Origin"] = "*"
        frappe.local.response["Access-Control-Allow-Methods"] = "GET, POST"
        frappe.local.response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        
        if categories_details:
            return {"status": "success", "message": categories_details}
        else:
            frappe.local.response.http_status_code = 404
            return {"status": "error", "message": "No such resource found"}

    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}
    
# To show the sub-category details
@frappe.whitelist(allow_guest=True)
def get_subcategories_details(name):
    try:
        doc = frappe.get_doc("Credit Analysis", name)
        sub_categories = {
            "weightage_value": doc.weightage_value,
            "parent": doc.parent_credit_analysis
        }
        credit_conditions = []
        for cond in doc.credit_condition:
            credit_conditions.append({
                "min": cond.min,
                "max": cond.max,
                "score": cond.score
            })
        sub_categories["credit_conditions"] = credit_conditions
        frappe.local.response["Content-Type"] = "application/json"
        frappe.local.response["Access-Control-Allow-Origin"] = "*"
        frappe.local.response["Access-Control-Allow-Methods"] = "GET, POST"
        frappe.local.response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        if sub_categories:
            return {"status": "success", "message": sub_categories}
        else:
            frappe.local.response.http_status_code = 404
            return {"status": "error", "message": "No such resource found"}

    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}


# To update the weighate for credit category
@frappe.whitelist(allow_guest=False)
def update_categories_details(name, category_id=None, weightage_value=None, parent=None):
    try:
        doc = frappe.get_doc("Credit Analysis", name)

        if category_id:
            doc.category_id = category_id
        if weightage_value:
            doc.weightage_value = weightage_value
        if parent:
            doc.parent_credit_analysis = parent
        frappe.local.response["Content-Type"] = "application/json"
        frappe.local.response["Access-Control-Allow-Origin"] = "*"
        frappe.local.response["Access-Control-Allow-Methods"] = "GET, POST"
        frappe.local.response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        doc.save(ignore_permissions=True)
        frappe.db.commit()
        
        return {
            "message": _("Credit Analysis record updated successfully"),
            "name": doc.name
        }
    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}
    
# To update conditions for subcategories
@frappe.whitelist(allow_guest=True)
def update_subcategories_details(name, weightage_value=None, parent=None, conditions = None):
    try:
        doc = frappe.get_doc("Credit Analysis", name)

        if weightage_value:
            doc.weightage_value = weightage_value
        if parent:
            doc.parent_credit_analysis = parent
        
        if conditions:
            # Clear existing child table entries
            doc.credit_condition = []
            
            # conditions is expected to be a JSON string; parse it
            conditions_data = json.loads(conditions) if isinstance(conditions, str) else conditions
            
            for cond in conditions_data:
                doc.append("credit_condition", {
                    "min": cond.get("min"),
                    "max": cond.get("max"),
                    "score": cond.get("score")
                })
        frappe.local.response["Content-Type"] = "application/json"
        frappe.local.response["Access-Control-Allow-Origin"] = "*"
        frappe.local.response["Access-Control-Allow-Methods"] = "GET, POST"
        frappe.local.response["Access-Control-Allow-Headers"] = "Content-Type, Authorization"
        # Save the updated document
        doc.save(ignore_permissions=True)
        frappe.db.commit()

        return {
            "status": "success",
            "message": _("Credit Analysis record updated successfully"),
            "name": doc.name
        }
    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An error occurred"}
