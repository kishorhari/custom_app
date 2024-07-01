import frappe
import json
from frappe import _

@frappe.whitelist(allow_guest=True)
def handle_webhook():
    try:
        # Get the request data
        data = frappe.local.form_dict
        if 'data' in data:
            try:
                data = json.loads(data['data'])
            except json.JSONDecodeError:
                frappe.throw(_("Invalid JSON data"))

        # Extract job_id and Data from the JSON payload
        job_id = data.get('Job_id')
        job_data = data.get('Data', {})

        # Check if a document with the same job_id already exists
        existing_doc = frappe.get_doc('Customer Information', {'job_id': job_id})

        if existing_doc:
            # Update the existing document
            existing_doc.webhook_response = json.dumps(job_data)
            existing_doc.save(ignore_permissions=True)
            frappe.db.commit()
            return {'status': 'success', 'message': _('Data updated successfully')}
        else:
            # Create a new document in your custom Doctype
            doc = frappe.get_doc({
                'doctype': 'Customer Information',
                'webhook_response': json.dumps(job_data)
            })

            # Insert the document
            doc.insert(ignore_permissions=True)
            frappe.db.commit()
            return {'status': 'success', 'message': _('Data received successfully')}

    except Exception as e:
        frappe.log_error(message=str(e), title="Webhook Handler Error")
        return {'status': 'error', 'message': str(e)}
