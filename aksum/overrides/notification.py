import frappe, json
from frappe.email.doctype.notification.notification import Notification, get_context
import requests
from frappe import enqueue
import re


class CustomNotification(Notification):
    def send(self, doc):
        """Build recipients and send Notification"""

        context = get_context(doc)
        context = {"doc": doc, "alert": self, "comments": None}
        if doc.get("_comments"):
            context["comments"] = json.loads(doc.get("_comments"))

        if self.is_standard:
            self.load_standard_properties(context)
        try:
            if self.channel == "Firebase Notification":
                self.send_firebase_notification(doc, context)
            else:
                super().send()

        except Exception:
            frappe.log_error(
                title="Failed to send notification", message=frappe.get_traceback()
            )

        if self.set_property_after_alert:
            allow_update = True
            if (
                doc.docstatus == 1
                and not doc.meta.get_field(
                    self.set_property_after_alert
                ).allow_on_submit
            ):
                allow_update = False
            try:
                if allow_update and not doc.flags.in_notification_update:
                    fieldname = self.set_property_after_alert
                    value = self.property_value
                    if (
                        doc.meta.get_field(fieldname).fieldtype
                        in frappe.model.numeric_fieldtypes
                    ):
                        value = frappe.utils.cint(value)

                    doc.reload()
                    doc.set(fieldname, value)
                    doc.flags.updater_reference = {
                        "doctype": self.doctype,
                        "docname": self.name,
                        "label": "via Notification",
                    }
                    doc.flags.in_notification_update = True
                    doc.save(ignore_permissions=True)
                    doc.flags.in_notification_update = False
            except Exception:
                frappe.log_error(
                    title="Document update failed", message=frappe.get_traceback()
                )

    def send_firebase_notification(self, doc, context):
        subject = self.subject
        if "{" in subject:
            subject = frappe.render_template(self.subject, context)

        # attachments = self.get_attachment(doc)

        message = frappe.render_template(self.message, context)
        data = {"doctype": doc.get("doctype"), "docname": doc.get("docname")}
        device_ids = doc.get_firebase_recipients()
        for device_id in device_ids:
            enqueue(
                process_notification,
                queue="default",
                now=False,
                device_id=device_id,
                title=subject,
                message=message,
                data=data,
            )


def convert_message(message):
    CLEANR = re.compile("<.*?>")
    cleanmessage = re.sub(CLEANR, "", message)
    # cleantitle = re.sub(CLEANR, "",title)
    return cleanmessage


def process_notification(device_id, title, message, data):
    if message:
        message = convert_message(message)
    if title:
        title = convert_message(title)

    fcm_settings = frappe.get_single("FCM Notification Settings")
    if not fcm_settings.enabled:
        return
    url = fcm_settings.api_url
    body = {
        "to": device_id,
        "notification": {"body": message, "title": title},
        "data": data,
    }

    server_key = fcm_settings.server_key
    auth = f"Bearer {server_key}"
    req = requests.post(
        url=url,
        data=json.dumps(body),
        headers={
            "Authorization": auth,
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
    )
    frappe.log_error(req.text)
