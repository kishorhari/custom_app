# Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
# For license information, please see license.txt

import frappe
import requests
import json
from frappe import _
from frappe.utils import formatdate
from frappe.model.document import Document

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

@frappe.whitelist()
def send_cibil_otp(job_id):
    url = "https://aksum.proeffico.com/sendCiBILOTP"
    payload = {
        "job_id": job_id
    }
    headers = {
        "Content-Type": "application/json"
    }
    
    try:
        response = requests.post(url, json=payload, headers=headers)
        response.raise_for_status()
        return response.json()  # Return the JSON response if successful
    except requests.exceptions.RequestException as e:
        frappe.throw(f"Failed to send OTP: {e}")