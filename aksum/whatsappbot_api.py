import frappe
import requests
import json
from frappe import _

@frappe.whitelist(allow_guest=True)
def create_yellow_ai_user(first_name,user_id,phone):
    # Define the API URL and headers
    api_url = "https://cloud.yellow.ai/cdp/api/v1/user?bot=x1710750357379"
    # testing header
    # headers = {
    #     "Content-Type": "application/json",
    #     # "X-Api-Key": "qpkhT1p7g40vS5L7Co8Yjyyh5jqr7hLaCaXT7rBk"
    # }
    # production header
    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": "xErLm-S8sCYX6lBnmg9dULRi2o-TPXDX8YuHgHYa"
    }

    # Define the payload
    payload = {
        "firstName": first_name,
        "userId": user_id,
        "phone": phone
    }

    try:
        # Make the POST request to the Yellow.ai API
        response = requests.post(api_url, json=payload, headers=headers)
        if response.status_code == 201:
            return {"status": "success", "message": "User created successfully in Yellow.ai"}
        elif response.status_code == 406:
            return {"status": "failure", "message": f"Failed to create user. Status code: {response.status_code}, Response: {response.text}"}
        else:
            return {"status": "failure", "message": f"Unexpected status code: {response.status_code}, Response: {response.text}"}
    except Exception as e:
        return {"status": "error", "message": f"An error occurred while creating the user: {str(e)}"}

# send Quotation templates to customers over WhatsApp using the Yellow.ai API
@frappe.whitelist(allow_guest=True)
def send_quotation_whatsapp(customer_number, quotation_id):
    # Get the quotation PDF link
    pdf_link = frappe.utils.get_url() + "/api/method/frappe.utils.print_format.download_pdf?doctype=Quotation&name={}&format=Standard".format(quotation_id)
    # Prepare the payload for Yellow.ai API
    payload = {
        "userId": customer_number,
        "eventName": "test_event_pdf",
        "source": "yellowmessenger",
        "payload": {
            "sender_number": customer_number,
            "pdf_link": pdf_link
        }
    }
    
    headers = {
        'Content-Type': 'application/json',
        'X-Api-Key': 'xErLm-S8sCYX6lBnmg9dULRi2o-TPXDX8YuHgHYa'
    }
    
    url = "https://cloud.yellow.ai/cdp/api/v1/event?bot=x1710750357379"
    
    response = requests.post(url, headers=headers, data=json.dumps(payload))
    # return response
    if response.status_code == 201:
        return {"status": "success", "message": "Quotation sent successfully"}
    else:
        return {"status": "error", "message": "Failed to send quotation", "details": response.text}
    
#Check Whether New Customer or Existing Customer
@frappe.whitelist(allow_guest=True)
def check_whether_existing_new(mobile_no):
    customer = frappe.get_all("Customer", filters={"mobile_no": mobile_no}, fields=["name"])
    if customer:
        return {"status": "success"}
    else:
        return {"status": "Failure"}

#Submit Enquiry in Lead Form for new lead/customer
@frappe.whitelist(allow_guest=True)
def send_enquiry_new_customer(products, location, company_name, mobile_number):
    if not products or not products.get("list"):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": _("Improper products parameter")}

    if not location or not isinstance(location, str):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": _("Improper location parameter")}

    if not company_name or not isinstance(company_name, str):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": _("Improper company_name parameter")}

    if not mobile_number or not isinstance(mobile_number, str):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": _("Improper mobile_number parameter")}

    try:
        doc = frappe.get_doc(
            {
                "doctype": "Lead",
                "company_name": company_name,
                "location": location,
                "mobile_number": mobile_number
            }
        )
        for item in products.get("list"):
            item_code = item.get("item_code")
            item_name = item.get("item_name")
            quantity = item.get("quantity")
            category = item.get("category")
            # return item
            item_doc = frappe.db.get_value("Item", item_code, ["item_name", "stock_uom"], as_dict=True)
            # return item_doc
            if not item_doc:
                if not item_name:
                    frappe.local.response.http_status_code = 404
                    return {
                        "status": "error",
                        "message": _("Improper products parameter"),
                    }
                doc.append(
                    "manually_entered_product_requirement",
                    {
                        "item_name": item_name,
                        "quantity": quantity,
                        "category": category,
                    }
                )
            else:
                doc.append(
                    "selected_product_information",
                    {
                        "item_code": item_code,
                        "item_name": item_name,
                        "qty": quantity,
                        "uom": item_doc.get("stock_uom"),
                    }
                )
        doc.insert(ignore_permissions=True, ignore_mandatory=True)
        frappe.db.commit()
        return {"status": "success","message": _("Request saved successfully")}

    except Exception as e:
        frappe.log_error(frappe.get_traceback(), "Send Enquiry Error")
        frappe.local.response.http_status_code = 500
        return {"status": "error","message": _("An error has occurred: ") + str(e)}
    
# for existing customer
@frappe.whitelist(allow_guest = True)
def send_enquiry_existing_customer(products, location,mobile_no):
    if not products or not products.get("list"):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "Improper products parameter"}

    if not location or not (isinstance(location, str)):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "Improper location parameter"}
    
    customer = frappe.get_all("Customer", filters={"mobile_no": mobile_no}, fields=["name"])
    
    if customer:
        try:
            with_items = 0
            
            doc = frappe.get_doc(
                {
                    "doctype": "Opportunity",
                    "party_name": customer[0].name,
                    "opportunity_from": "Customer",
                    "opportunity_type": "Sales",
                    "location": location,
                    "source": "Existing Customer",
                    # "opportunity_amount": "",
                }
            )
            for item in products.get("list"):
                item_doc = frappe.db.get("Item", item.get("item_code"))
                if not item_doc:
                    if not item.get("item_name"):
                        frappe.local.response.http_status_code = 404
                        return {
                            "status": "error",
                            "message": "Improper products parameter",
                        }
                    doc.append(
                        "unidentified_items",
                        {
                            "item_name": item.get("item_name"),
                            "quantity": item.get("quantity"),
                            "category": item.get("category"),
                            # "uom": item_doc.get("stock_uom"),
                        },
                    )
                    with_items = 1
                else:
                    doc.append(
                        "items",
                        {
                            "item_code": item.get("item_code"),
                            "qty": item.get("quantity"),
                            "uom": item_doc.get("stock_uom"),
                        },
                    )
                    with_items = 1
            doc.with_items = with_items
            doc.insert(ignore_permissions=True, ignore_mandatory=True)
            frappe.db.commit()
            return {"status": "success", "message": "Request saved successfully"}

        except:
            frappe.log_error("Send Enquiry Error", frappe.get_traceback())
            frappe.local.response.http_status_code = 500
            return {"status": "error", "message": "An error has occurred"}
    else:
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "User must be a customer"}