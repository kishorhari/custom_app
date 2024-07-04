# Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
import requests
import json
from frappe import _
from frappe.utils import formatdate
from frappe.model.document import Document
from frappe.utils.file_manager import save_file

class CustomerInformation(Document):
	pass

@frappe.whitelist()
def send_client_information(customer):
    customer_info = frappe.db.get_value('Customer Information', {'customer': customer}, [
        'customer_name', 'cin', 'legal_type', 'bank_name', 'bank_type', 'address', 'state', 'pin_code', 'mobile',
        'email', 'dob', 'gender', 'gst_no', 'added_on', 'modified_on', 'company_name'
    ])

    if customer_info:
        data = {
            "first_name": customer_info[0],
            "middle_name": "Kumar",
            "last_name": "Kishor",
            "cin": customer_info[1],
            "legal_type": customer_info[2],
            "bank_name": customer_info[3],
            "bank_type": customer_info[4],
            "address": customer_info[5],
            "state": customer_info[6],
            "pincode": customer_info[7],
            "mobile": customer_info[8],
            "email": customer_info[9],
            "dob": formatdate(customer_info[10], "dd-mm-yyyy"),
            "gender": customer_info[11],
            "gst_no": customer_info[12],
            "added_on": formatdate(customer_info[13], "dd-mm-yyyy"),
            "modified_on": formatdate(customer_info[14], "dd-mm-yyyy"),
            "company_name": customer_info[15]
        }
        api_url = "https://aksum.proeffico.com/addclient"
        headers = {"Content-Type": "application/json"}
        try:
            response = requests.post(api_url, json=data, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            frappe.log_error("Error in POST API: " + str(e))
            return None
    else:
        frappe.log_error("Customer Information not found")
        return None

# Send CIBIL OTP   
@frappe.whitelist()
def send_cibil_otp(job_id):
    url = "https://aksum.proeffico.com/sendCiBILOTP"
    payload = {
        "job_id": job_id
    }

    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()

        data = response.json()
        return data
        if "referenceId" in data and "responseMessage" in data:
            return {
                "referenceId": data["referenceId"],
                "responseMessage": data["responseMessage"],
                "job_id": data["job_id"]
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))

    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to send OTP: {0}").format(str(e)))

# Verify Cibil OTP
@frappe.whitelist()    
def verify_cibil_otp(job_id, reference_id, otp):
    url = "https://aksum.proeffico.com/verifyCibilOTP"
    payload = {
        "job_id": job_id,
        "referenceId": reference_id,
        "otp": otp
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        
        if "responseMessage" in data:
            return {
                "responseMessage": data["responseMessage"],
                "job_id": data["job_id"]
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to verify OTP").format(str(e)))
        
# Sned GST OTP   
@frappe.whitelist()
def send_gst_otp(job_id):
    url = "https://aksum.proeffico.com/sendCiBILOTP"
    payload = {
        "job_id": job_id
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        
        if "referenceId" in data and "responseMessage" in data:
            return {
                "referenceId": data["referenceId"],
                "responseMessage": data["responseMessage"],
                "job_id": data["job_id"]
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to send OTP: {0}").format(str(e)))
        
# verify GST OTP   
@frappe.whitelist(allow_guest=True)
def verify_gst_otp(gstin, otp, job_id):
    return verify_gst_otp
    url = "https://aksum.proeffico.com/verifygstOTP"
    payload = {
        "gstin": [gstin],
        "otp": [otp],
        "job_id": job_id
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        
        if "referenceId" in data and "responseMessage" in data:
            return {
                "referenceId": data["referenceId"],
                "responseMessage": data["responseMessage"],
                "job_id": data.get("job_id", job_id)  # Use returned job_id or the input one if not returned
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to verify OTP: {0}").format(str(e)))

# Check eligibility
@frappe.whitelist(allow_guest=True)
def eligibility_check(job_id, bank_file, gst_otp_verified, cibil_otp_verified, referenceid_cibil, webhookurl):
    url = "https://aksum.proeffico.com/eligibiltyCheck"
    
    # Save the file to the file system
    file_doc = save_file(bank_file.filename, bank_file.read(), None, is_private=1)
    
    # Prepare the payload
    payload = {
        "job_id": job_id,
        "bank_file": file_doc.file_url,
        "gst_otp_verified": gst_otp_verified,
        "cibil_otp_verified": cibil_otp_verified,
        "referenceid_cibil": referenceid_cibil,
        "webhookurl": webhookurl
    }
    
    files = {'bank_file': (bank_file.filename, open(file_doc.file_url, 'rb'))}
    
    try:
        response = requests.post(url, data=payload, files=files)
        response.raise_for_status()
        
        data = response.json()
        
        return {
            "status": "success",
            "data": data
        }
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to send request: {0}").format(str(e)))