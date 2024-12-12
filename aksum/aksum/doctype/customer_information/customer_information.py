# Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
import requests
import json
from frappe import _
from frappe.utils import formatdate
from frappe.model.document import Document
from frappe.utils.file_manager import save_file
from frappe.utils import get_site_url

class CustomerInformation(Document):
	pass

# Submit client information
@frappe.whitelist()
def send_client_information(customer):
    customer_info = frappe.db.get_value('Customer Information', {'customer': customer}, [
        'first_name', 'middle_name', 'last_name', 'pan', 'cin', 'legal_type', 'bank_name', 'bank_type', 'address', 'state', 'state_code','pin_code', 'mobile',
        'email', 'dob', 'gender', 'gst_no', 'added_on', 'modified_on', 'company_name','it_username','it_password'
    ], as_dict=True)

    if customer_info:
        data = {
            "first_name": customer_info.first_name,
            "middle_name": customer_info.middle_name or "",
            "last_name": customer_info.last_name,
            "pan":customer_info.pan,
            "cin": customer_info.cin,
            "legal_type": customer_info.legal_type,
            "bank_name": customer_info.bank_name,
            "bank_type": customer_info.bank_type,
            "address": customer_info.address,
            "state": customer_info.state,
            "stateCode": customer_info.state_code,
            "pincode": customer_info.pin_code,
            "mobile": customer_info.mobile,
            "email": customer_info.email,
            "dob": formatdate(customer_info.dob, "dd-mm-yyyy") if customer_info.dob else "",
            "gender": customer_info.gender,
            "gst_no": customer_info.gst_no,
            "added_on": formatdate(customer_info.added_on, "dd-mm-yyyy") if customer_info.added_on else "",
            "modified_on": formatdate(customer_info.modified_on, "dd-mm-yyyy") if customer_info.modified_on else "",
            "company_name": customer_info.company_name,
            "usernameITR": customer_info.it_username,
            "passwordITR": customer_info.it_password
        }
        api_url = "https://aksum.proeffico.com/addclient"
        headers = {"Content-Type": "application/json"}
        try:
            response = requests.post(api_url, json=data, headers=headers)
            response.raise_for_status()
            return response.json()
        except requests.exceptions.RequestException as e:
            frappe.log_error(f"Error in POST API: {str(e)}")
            return None
    else:
        frappe.log_error(f"Customer Information not found for customer: {customer}")
        return None

# Send GSTOTPMULTI
@frappe.whitelist()
def send_gst_otp_multi(job_id,gst_user_name):
    url = "https://aksum.proeffico.com/sendgstOTPMulti"
    payload = {
        "job_id": job_id,
        "username": gst_user_name
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        # return data["responseMessage"]
        if "responseMessage" in data:
            return {
                "responseMessage": data["responseMessage"]
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to send OTP: {0}").format(str(e)))

# Verify GSTOTPMULTI
@frappe.whitelist(allow_guest=True)
def verify_gst_otp_multi(gstin, otp, job_id):
    
    # return verify_gst_otp
    url = "https://aksum.proeffico.com/verifygstOTPMulti"
    payload = {
        "gstin": gstin,
        "otp": otp,
        "job_id": job_id
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        if "responseCode" in data and "responseMessage" in data:
            return {
                "responseCode": data["responseCode"],
                "responseMessage": data["responseMessage"],
                "job_id": data.get("job_id", job_id)  # Use returned job_id or the input one if not returned
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to verify OTP: {0}").format(str(e)))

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
        # return data["data"]["referenceId"]
        frappe.log_error(title="API Response Debug", message=f"Response Data: {data}")
        if "data" in data and "referenceId" in data["data"]:
            return {
                "referenceId": data["data"]["referenceId"],
                "responseMessage": data.get("responseMessage"),
                "job_id": job_id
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
        "reference_id": reference_id,
        "otp": otp
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        # return data
        if "data" in data and "referenceId" in data["data"]:
            # return data["data"]["referenceId"]
            return {
                "referenceId": data["data"]["referenceId"]
                # "responseCode": data["data"]["responseCode"]
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to verify OTP").format(str(e)))
        
# Sned GST OTP   
@frappe.whitelist()
def send_gst_otp(job_id,gst_user_name):
    url = "https://aksum.proeffico.com/sendgstOTP"
    payload = {
        "job_id": job_id,
        "username": gst_user_name
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        
        data = response.json()
        # return data["responseMessage"]
        if "responseMessage" in data:
            return {
                "responseMessage": data["responseMessage"]
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to send OTP: {0}").format(str(e)))
        
# verify GST OTP   
@frappe.whitelist(allow_guest=True)
def verify_gst_otp(gstin, otp, job_id):
    
    # return verify_gst_otp
    url = "https://aksum.proeffico.com/verifygstOTP"
    payload = {
        "gstin": gstin,
        "otp": otp,
        "job_id": job_id
    }
    
    try:
        response = requests.post(url, json=payload)
        response.raise_for_status()
        data = response.json()
        
        if "responseCode" in data and "responseMessage" in data:
            return {
                "responseCode": data["responseCode"],
                "responseMessage": data["responseMessage"],
                "job_id": data.get("job_id", job_id)  # Use returned job_id or the input one if not returned
            }
        else:
            frappe.throw(_("Unexpected response structure from the API."))
    
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to verify OTP: {0}").format(str(e)))

# Check eligibility
@frappe.whitelist(allow_guest=True)
def eligibility_check(job_id, file_url, gst_otp_verified, cibil_otp_verified, referenceid_cibil, webhookurl):
    
    url = "https://aksum.proeffico.com/eligibiltyCheck"
    
    # base_url = get_site_url(frappe.local.site)
    # base_url = "http://localhost:8000"
    # complete_file_url = base_url + file_url
    # return complete_file_url    
    # Prepare the payload
    payload = {
        "job_id": job_id,
        "gst_otp_verified": gst_otp_verified,
        "cibil_otp_verified": cibil_otp_verified,
        "referenceid_cibil": referenceid_cibil,
        "file_url": file_url,
        "webhookurl": webhookurl
    }
    
    try:
        response = requests.post(url, data=payload)
        response.raise_for_status()
        return response
        # Log the response status and content
        frappe.logger().info("Response status code: {0}".format(response.status_code))
        frappe.logger().info("Response content: {0}".format(response.text))
        
        # Check if response content is empty
        if not response.content:
            frappe.throw(_("The response from the server is empty."))
        
        data = response.json()
        return {
            "status": "success",
            "data": data
        }
    except requests.exceptions.RequestException as e:
        frappe.throw(_("Failed to send request: {0}").format(str(e)))
    except ValueError as e:
        frappe.throw(_("Failed to decode JSON response: {0}").format(str(e)))
    except IOError as e:
        frappe.throw(_("Failed to read file: {0}").format(str(e)))