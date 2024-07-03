# Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
from frappe.utils.nestedset import NestedSet

class CreditAnalysis(NestedSet):
	pass

@frappe.whitelist()
def get_credit_analysis_tree():
    def fetch_node(name):
        doc = frappe.get_doc("Credit Analysis", name)
        children = frappe.get_all("Credit Analysis", filters={"parent_credit_analysis": name}, fields=["name"])
        return {
            "name": doc.name,
            "category_id": doc.category_id,
            "weightage": doc.get("weightage_value"),
            "condition": doc.get("credit_condition"),
            "children": [fetch_node(child.name) for child in children]
        }
    # Find all root nodes where parent_credit_analysis is None
    root_nodes = frappe.get_all("Credit Analysis", filters={"old_parent": ""}, fields=["name"])
    # return root_nodes
    if root_nodes:
        # Fetch the entire tree starting from each root node
        tree = [fetch_node(root.name) for root in root_nodes]
        payload = {"tree": tree}

        # Send POST request to specified URL without authentication
        base_url = frappe.db.get_single_value('URL Settings', 'base_url')
        url = f"https://aksum.proeffico.com/insertWeightage"

        try:
            response = requests.post(url, json=payload)
            response.raise_for_status()  # Check if the request was successful
            return response.json()
        except requests.exceptions.RequestException as e:
            return {"message": str(e)}

    else:
        return {"message": "No root nodes found"}