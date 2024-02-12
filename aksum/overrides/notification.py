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
                super().send(doc)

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
        fcm_settings = frappe.get_single("FCM Notification Settings")
        if not fcm_settings.enabled:
            return
        subject = self.subject
        if "{" in subject:
            subject = frappe.render_template(self.subject, context)

        message = frappe.render_template(self.message, context)
        data = {
            "doctype": doc.get("doctype"),
            "docname": doc.get("name"),
            "page": "My Accounts",
            "click_action": "FLUTTER_NOTIFICATION_CLICK",
        }
        device_ids = doc.get_firebase_recipients()
        if not device_ids:
            return
        for device_id in device_ids:
            if not device_id:
                continue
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
    if req.status_code not in [200, "200"]:
        frappe.log_error(
            title="Firebase Notification Error",
            message=f"Firebase Notification failed for \n{body} \n\n{req.json()}",
        )
    else:
        frappe.log_error(
            title="Firebase Notification Success",
            message=f"Firebase Notification sent for \n{body} \n\n{req.json()}",
        )


def get_device_id(party, party_name):
    users = frappe.db.sql(
        f"""
		select `tabContact`.user from `tabContact`, `tabDynamic Link`
			where `tabContact`.name = `tabDynamic Link`.parent and `tabDynamic Link`.link_name = '{party_name}'
			and `tabDynamic Link`.link_doctype = '{party}' order by `tabContact`.modified desc
		""",
        as_dict=1,
    )
    if len(users) > 1:
        frappe.log_error(
            title="Multiple users for a party",
            message=f"Multiple users found for {party} - {party_name}\n {users}",
        )
    if users:
        id_list = frappe.get_all(
            "User Device",
            filters={"user": users[0].get("user")},
            pluck="device_id",
            order_by="modified desc",
        )
        if len(id_list) > 1:
            frappe.log_error(
                title="Multiple device id for a user",
                message=f"Multiple device id found for {users[0]}\n {id_list}",
            )
        return id_list[0] if id_list else None
    return None
