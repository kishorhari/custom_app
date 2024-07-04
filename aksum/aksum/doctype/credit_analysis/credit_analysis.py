import frappe
import requests
from frappe.utils.nestedset import NestedSet

class CreditAnalysis(NestedSet):
    pass

@frappe.whitelist()
def get_credit_analysis_tree():
    def fetch_node(name):
        doc = frappe.get_doc("Credit Analysis", name)
        children = frappe.get_all("Credit Analysis", filters={"parent_credit_analysis": name}, fields=["name"])

        # Fetch credit_condition child table entries
        credit_conditions = []
        if hasattr(doc, 'credit_condition'):
            for cond in doc.credit_condition:
                credit_conditions.append({
                    "max": cond.max,
                    "min": cond.min,
                    "score": cond.score
                })

        # Convert non-serializable fields to serializable types
        weightage = doc.get("weightage_value") if doc.get("weightage_value") is not None else None

        return {
            "name": doc.name,
            "category_id": doc.category_id,
            "weightage": weightage,
            "condition": credit_conditions,
            "children": [fetch_node(child.name) for child in children]
        }
    
    # Find all root nodes where parent_credit_analysis is None
    root_nodes = frappe.get_all("Credit Analysis", filters={"old_parent": ""}, fields=["name"])
    
    if root_nodes:
        # Fetch the entire tree starting from each root node
        tree = [fetch_node(root.name) for root in root_nodes]
        payload = {"tree": tree}

        # Uncomment the return payload line to debug the payload structure
        # return payload

        # Send POST request to specified URL without authentication
        url = f"https://aksum.proeffico.com/insertWeightage"

        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()  # Check if the request was successful
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"message": str(e)}

    else:
        return {"message": "No root nodes found"}
