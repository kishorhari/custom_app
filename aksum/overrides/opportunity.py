import frappe
from erpnext.crm.doctype.opportunity.opportunity import Opportunity, get_item_details
from .notification import get_device_id
from frappe.model.mapper import get_mapped_doc


class CustomOpportunity(Opportunity):
    def get_firebase_recipients(self):
        recipients = []
        if self.opportunity_from == "Customer" and self.party_name:
            recipients.append(get_device_id("Customer", self.party_name))
        return recipients

    def before_save(self):
        unidentified_items = self.unidentified_items
        identified_items = self.items
        for item in unidentified_items:
            if item.linked_item:
                found = None
                for iitem in identified_items:
                    if item.linked_item == iitem.item_code:
                        found = True
                if not found:
                    item_details = get_item_details(item.linked_item)
                    item_details.update(
                        {"item_code": item.linked_item, "qty": item.quantity}
                    )
                    self.append("items", item_details)
                    frappe.msgprint(
                        msg="Linked Unidentified Items has been added", title="Info"
                    )


def get_permission_query_conditions(user):
    if not user:
        user = frappe.session.user

    admin_roles = [
        "Administrator",
        "System Manager",
        "Purchase Manager",
        "Sales Manager",
    ]

    support_roles = ["Purchase User"]
    user_roles = frappe.get_roles(user)

    if any(role in admin_roles for role in user_roles):
        return None
    elif any(role in support_roles for role in user_roles):
        return """`tabOpportunity`._assign like '%{user}%' """.format(user=user)
    else:
        return None


@frappe.whitelist()
def get_journey(doctype, docname):
    # opportunity
    res = {
        "Opportunity": [],
        "Request for Quotation": [],
        "Supplier Quotation": [],
        "Quotation": [],
        "Sales Order": [],
        "Purchase Order": [],
        "Purchase Invoice": [],
        "Sales Invoice": [],
    }
    rfq = []
    sq = []
    q = []
    so = []
    po = []
    pi = []
    si = []

    res["Opportunity"] = [docname]

    rfq = frappe.get_all(
        "Request for Quotation", filters={"opportunity": docname}, pluck="name"
    )
    rfq = list(set(rfq))
    res["Request for Quotation"] = rfq

    if rfq:
        sq = frappe.get_all(
            "Supplier Quotation",
            filters={"request_for_quotation": ["in", rfq]},
            pluck="name",
        )
        sq = list(set(sq))
        res["Supplier Quotation"] = sq

    if sq:
        q = frappe.get_all(
            "Quotation", filters={"supplier_quotation": ["in", sq]}, pluck="name"
        )
        q = list(set(q))
        res["Quotation"] = q

        po = frappe.get_all(
            "Purchase Order Item", {"supplier_quotation": ["in", sq]}, pluck="parent"
        )
        po = list(set(po))
        res["Purchase Order"] = po

    if q:
        so = frappe.get_all(
            "Sales Order Item", {"prevdoc_docname": ["in", q]}, pluck="parent"
        )
        so = list(set(so))
        res["Sales Order"] = so

    if so:
        po = frappe.get_all(
            "Purchase Order Item", {"sales_order": ["in", so]}, pluck="parent"
        )
        po = list(set(po))
        res["Purchase Order"] += po
        res["Purchase Order"] = list(set(res["Purchase Order"]))

    if po:
        pi = frappe.get_all(
            "Purchase Invoice Item", {"purchase_order": ["in", po]}, pluck="parent"
        )
        pi = list(set(pi))
        res["Purchase Invoice"] = pi

    if pi:
        si = frappe.get_all(
            "Sales Invoice", {"custom_purchase_invoice": ["in", pi]}, pluck="name"
        )
        si = list(set(si))
        res["Sales Invoice"] = si

    return res


@frappe.whitelist()
def make_request_for_quotation(source_name, target_doc=None):
    def update_item(obj, target, source_parent):
        target.conversion_factor = 1.0

    def check_for_items():
        doc = frappe.get_doc("Opportunity", source_name)
        unidentified_items = doc.unidentified_items
        identified_items = doc.items
        for item in unidentified_items:
            if not item.linked_item:
                frappe.throw("Please add Linked Item before proceeding")
            else:
                found = None
                for iitem in identified_items:
                    if item.linked_item == iitem.item_code:
                        found = True
                if not found:
                    frappe.throw("Please add all Items before proceeding")

    check_for_items()

    doclist = get_mapped_doc(
        "Opportunity",
        source_name,
        {
            "Opportunity": {"doctype": "Request for Quotation"},
            "Opportunity Item": {
                "doctype": "Request for Quotation Item",
                "field_map": [
                    ["name", "opportunity_item"],
                    ["parent", "opportunity"],
                    ["uom", "uom"],
                ],
                "postprocess": update_item,
            },
        },
        target_doc,
    )

    return doclist
