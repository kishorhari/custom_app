import frappe
import requests
import json

@frappe.whitelist(allow_guest=True)
def create_yellow_ai_user(first_name, user_id, phone):
    # Define the API URL and headers
    api_url = "https://cloud.yellow.ai/cdp/api/v1/user?bot=x1711013499054"
    headers = {
        "Content-Type": "application/json",
        "X-Api-Key": "qpkhT1p7g40vS5L7Co8Yjyyh5jqr7hLaCaXT7rBk"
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
        
        # Check if the request was successful
        if response.status_code == 200:
            return {"status": "success", "message": "User created successfully in Yellow.ai"}
        else:
            return {"status": "failure", "message": f"Failed to create user. Status code: {response.status_code}, Response: {response.text}"}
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
        'X-Api-Key': 'qpkhT1p7g40vS5L7Co8Yjyyh5jqr7hLaCaXT7rBk'
    }
    
    url = "https://cloud.yellow.ai/cdp/api/v1/event?bot=x1711013499054"
    
    response = requests.post(url, headers=headers, data=json.dumps(payload))
    
    if response.status_code == 200:
        return {"status": "success", "message": "Quotation sent successfully"}
    else:
        return {"status": "error", "message": "Failed to send quotation", "details": response.text}