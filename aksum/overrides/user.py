import frappe
import frappe.defaults
from frappe import _
from frappe.utils import cint, escape_html, nowdate
from frappe.website.utils import is_signup_disabled
from frappe.core.doctype.user.user import User
from frappe import STANDARD_USERS
from frappe.core.doctype.sms_settings.sms_settings import get_headers


from frappe.desk.notifications import clear_notifications

from frappe.utils.password import update_password
from frappe.website.utils import is_signup_disabled

import frappe.utils
import frappe.utils.user


import os
from base64 import b32encode, b64encode

import pyotp
from six import BytesIO, iteritems, string_types

from frappe.utils.password import decrypt, encrypt

from frappe.twofactor import (
    process_2fa_for_email,
    process_2fa_for_otp_app,
    process_2fa_for_sms,
    get_default,
    set_default,
    ExpiredLoginException,
)


class User(User):
    def on_update(self):
        # clear new password
        self.share_with_self()
        clear_notifications(user=self.name)
        frappe.clear_cache(user=self.name)
        now = frappe.flags.in_test or frappe.flags.in_install

        if self.flags.app_user:
            # checking if user is created from mobile app
            create_contact(user=self)
        else:
            self.send_password_notification(self.__new_password)

            frappe.enqueue(
                "frappe.core.doctype.user.user.create_contact",
                user=self,
                ignore_mandatory=True,
                now=now,
            )

        if self.name not in STANDARD_USERS and not self.user_image:
            frappe.enqueue(
                "frappe.core.doctype.user.user.update_gravatar", name=self.name, now=now
            )

        # Set user selected timezone
        if self.time_zone:
            frappe.defaults.set_default("time_zone", self.time_zone, self.name)

        if self.has_value_changed("enabled"):
            frappe.cache().delete_key("users_for_mentions")
            frappe.cache().delete_key("enabled_users")
        elif self.has_value_changed("allow_in_mentions") or self.has_value_changed(
            "user_type"
        ):
            frappe.cache().delete_key("users_for_mentions")

    def check_enable_disable(self):
        # do not allow disabling administrator/guest
        if not cint(self.enabled) and self.name in STANDARD_USERS:
            frappe.throw(_("User {0} cannot be disabled").format(self.name))

        if not cint(self.enabled):
            self.a_system_manager_should_exist()

        # clear sessions if disabled
        if not cint(self.enabled) and getattr(frappe.local, "login_manager", None):
            frappe.local.login_manager.logout(user=self.name)

        # toggle notifications based on the user's status
        # toggle_notifications(self.name, enable=cint(self.enabled))


@frappe.whitelist(allow_guest=True, methods=["POST"])
def sign_up(
    register_as,
    company_name,
    full_name,
    email,
    pwd,
    phone,
    otp=None,
    tmp_id=None,
    fcm_token=None,
):
    # TODO create customer/supplier
    if is_signup_disabled():
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "Sign up is disabled"}
    if not (register_as and company_name and email and pwd and phone):
        frappe.local.response.http_status_code = 406
        return {"status": "error", "message": "Mandatory parameters are missing"}

    if register_as not in ["Buyer", "Customer", "Supplier"]:
        frappe.local.response.http_status_code = 406
        return {"status": "error", "message": "Mandatory parameters are missing"}

    if register_as == "Buyer":
        register_as = "Customer"

    user = frappe.db.get("User", {"email": email})
    if user:
        if user.enabled and user.email_otp_verified:
            frappe.local.response.http_status_code = 409
            return {"status": "error", "message": "User is already registered"}
        elif (
            user.enabled
            and not user.email_otp_verified
            and (email or phone)
            and not otp
            and not tmp_id
        ):
            # return with tmp_id
            authenticate_for_2factor(user.name, email, phone)

        elif (
            user.enabled
            and not user.email_otp_verified
            and (email or phone)
            and otp
            and tmp_id
        ):
            if confirm_otp_token(otp, tmp_id):
                frappe.db.set_value(
                    "User", user.name, "email_otp_verified", 1, update_modified=False
                )
                save_device_id(user.name, fcm_token)
                res = generate_keys(user.name)
                res = add_user_details(res, user)
                frappe.local.response.http_status_code = 200
                return {"status": "success", "message": res}
            else:
                frappe.local.response.http_status_code = 400
                return {"status": "error", "message": "Otp verification failed"}
        else:
            frappe.local.response.http_status_code = 410
            return {"status": "error", "message": "User is registered but disabled"}
    else:
        if frappe.db.get_creation_count("User", 60) > 300:
            frappe.local.response.http_status_code = 429
            return {
                "status": "error",
                "message": "Too many users signed up recently, so the registration is disabled. Please try back in an hour",
            }
        if frappe.db.get("User", {"mobile_no": phone}):
            frappe.local.response.http_status_code = 405
            return {
                "status": "error",
                "message": "This mobile is linked with different user",
            }

        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": full_name,
                "enabled": 1,
                "new_password": pwd,
                "user_type": "Website User",
                "mobile_no": phone,
                "email_otp_verified": 0,
            }
        )
        user.flags.ignore_permissions = True
        user.flags.ignore_password_policy = True
        user.flags.app_user = True
        user.flags.app_user_type = register_as
        user.flags.company_name = company_name
        user.insert()
        frappe.db.commit()
        update_password(user.name, pwd)
        frappe.db.commit()

        authenticate_for_2factor(user.name, email)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def login(email, phone=None, pwd=None, otp=None, tmp_id=None, fcm_token=None):
    user = None
    if email:
        user = frappe.db.get("User", {"email": email, "enabled": 1})
    elif phone:
        user = frappe.db.get("User", {"mobile_no": phone, "enabled": 1})

    if not user:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "User not found"}

    if phone and not user.email_otp_verified:
        frappe.local.response.http_status_code = 412
        return {"status": "error", "message": "Email verification is pending"}

    if (email or phone) and not pwd and not otp and not tmp_id:
        authenticate_for_2factor(user.name, email, phone)

    elif (email or phone) and otp and tmp_id:
        if confirm_otp_token(otp, tmp_id, phone):
            if phone and not user.email_otp_verified:
                frappe.local.response.http_status_code = 412
                return {"status": "error", "message": "Email verification is pending"}

            # mark email_otp_verified
            frappe.db.set_value(
                "User", user.name, "email_otp_verified", 1, update_modified=False
            )
            save_device_id(user.name, fcm_token)
            res = generate_keys(user.name)
            res = add_user_details(res, user)
            frappe.local.response.http_status_code = 200
            return {"status": "success", "message": res}
        else:
            frappe.local.response.http_status_code = 400
            return {"status": "error", "message": "Otp verification failed"}

    elif (email or phone) and pwd:
        if authenticate(user=user.name, pwd=pwd):
            # check if verified or not
            if not user.email_otp_verified:
                # return error code 411 and trigger otp
                authenticate_for_2factor(user.name, email, phone)
                frappe.local.response.http_status_code = 411
                return
            save_device_id(user.name, fcm_token)
            res = generate_keys(user.name)
            res = add_user_details(res, user)
            frappe.local.response.http_status_code = 200
            return {"status": "success", "message": res}
        else:
            frappe.local.response.http_status_code = 400
            return {"status": "error", "message": "Wrong password"}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def reset_password(email, phone=None, pwd=None, otp=None, tmp_id=None, fcm_token=None):
    if email:
        user = frappe.db.get("User", {"email": email, "enabled": 1})
    elif phone:
        user = frappe.db.get("User", {"mobile_no": phone, "enabled": 1})

    if user:
        if (email or phone) and not pwd and not otp:
            authenticate_for_2factor(user.name, email, phone)
        elif (email or phone) and pwd and otp and tmp_id:
            if confirm_otp_token(otp, tmp_id, phone):
                update_password(user.name, pwd)
                frappe.db.commit()
                save_device_id(user.name, fcm_token)
                res = generate_keys(user.name)
                res = add_user_details(res, user)
                frappe.local.response.http_status_code = 200
                return {"status": "success", "message": res}
            else:
                frappe.local.response.http_status_code = 400
                return {"status": "error", "message": "Otp verification failed"}
        else:
            frappe.local.response.http_status_code = 400
            return {"status": "error", "message": "Received improper request"}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "User not found"}


@frappe.whitelist(methods=["POST"])
def change_password(old_password, new_password, confirm_password):
    if new_password != confirm_password:
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "New and confirm password are not same"}
    if new_password and not isinstance(new_password, str):
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "Password must be string"}

    from frappe.utils.password_strength import test_password_strength as tps

    result = tps(new_password)
    if result and result.get("score") < 2:
        frappe.local.response.http_status_code = 408
        return {"status": "error", "message": "Weak password"}

    auth = frappe.local.request.headers.get("Authorization")
    if auth and len(auth.split(" ")) == 2:
        api_key = auth.split(" ")[1].split(":")[0]
        user = frappe.db.get("User", {"api_key": api_key})
    else:
        if frappe.session.user != "Guest":
            user = frappe.db.get("User", {"name": frappe.session.user})

    if user:
        if authenticate(user=user.name, pwd=old_password):
            update_password(user.name, new_password)
            frappe.db.commit()
            frappe.local.response.http_status_code = 200
            return {
                "status": "success",
                "message": "Password changed successfully",
            }
        else:
            frappe.local.response.http_status_code = 400
            return {"status": "error", "message": "Wrong password"}

    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "User not found"}


def authenticate(user: str = None, pwd: str = None):
    if not (user and pwd):
        user, pwd = frappe.form_dict.get("usr"), frappe.form_dict.get("pwd")
    if not (user and pwd):
        return False

    user = User.find_by_credentials(user, pwd)

    if not user:
        return False

    return user.is_authenticated


def generate_keys(user):
    """
    generate api key and api secret

    :param user: str
    """
    user_details = frappe.get_doc("User", user)
    api_secret = frappe.generate_hash(length=15)
    # if api key is not set generate api key
    if not user_details.api_key:
        api_key = frappe.generate_hash(length=15)
        user_details.api_key = api_key
    user_details.api_secret = api_secret
    user_details.save(ignore_permissions=True)

    return {"api_key": user_details.api_key, "api_secret": api_secret}


def save_device_id(user, device_id):
    ids = frappe.get_all(
        "User Device",
        filters={"user": user},
        fields=["name", "device_id"],
        order_by="modified desc",
    )
    if ids and len(ids):
        if ids[0].get("device_id") != device_id:
            frappe.db.set_value(
                "User Device",
                ids[0].get("name"),
                "device_id",
                device_id,
                update_modified=True,
            )
    else:
        frappe.get_doc(
            {"doctype": "User Device", "user": user, "device_id": device_id}
        ).insert(ignore_permissions=True)
    frappe.db.commit()


def confirm_otp_token(otp=None, tmp_id=None, phone=False):
    """Confirm otp matches."""

    if not otp:
        otp = frappe.form_dict.get("otp")

    if not tmp_id:
        tmp_id = frappe.form_dict.get("tmp_id")
    hotp_token = frappe.cache().get(tmp_id + "_token")
    otp_secret = frappe.cache().get(tmp_id + "_otp_secret")
    if not otp_secret:
        raise ExpiredLoginException(_("Login session expired, refresh page to retry"))
    hotp = pyotp.HOTP(otp_secret)
    if hotp_token:
        if hotp.verify(otp, int(hotp_token)):
            frappe.cache().delete(tmp_id + "_token")
            return True
        else:
            # tracker.add_failure_attempt()
            # login_manager.fail(_("Incorrect Verification code"), login_manager.user)
            return False


def authenticate_for_2factor(user, email=False, phone=False):
    """Authenticate two factor for enabled user before login."""
    if frappe.form_dict.get("otp"):
        return
    otp_secret = get_otpsecret_for_(user)
    token = int(pyotp.TOTP(otp_secret).now())  # otp
    tmp_id = frappe.generate_hash(length=8)
    cache_2fa_data(user, token, otp_secret, tmp_id)
    verification_obj = get_verification_obj(user, token, otp_secret, email, phone)
    # Save data in local
    frappe.local.response.http_status_code = 200
    if frappe.local.response.get("exc_type"):
        del frappe.local.response["exc_type"]
    frappe.local.response["message"] = {
        "status": "success",
        "message": {"tmp_id": tmp_id},
    }


def cache_2fa_data(user, token, otp_secret, tmp_id):
    """Cache and set expiry for data."""
    verification_method = get_verification_method()

    # set increased expiry time for SMS and Email
    if verification_method in ["SMS", "Email"]:
        expiry_time = frappe.flags.token_expiry or 300
        frappe.cache().set(tmp_id + "_token", token)
        frappe.cache().expire(tmp_id + "_token", expiry_time)
    else:
        expiry_time = frappe.flags.otp_expiry or 180
    for k, v in iteritems({"_usr": user, "_otp_secret": otp_secret}):
        frappe.cache().set("{0}{1}".format(tmp_id, k), v)
        frappe.cache().expire("{0}{1}".format(tmp_id, k), expiry_time)


def get_otpsecret_for_(user):
    """Set OTP Secret for user even if not set."""
    otp_secret = get_default(user + "_otpsecret")
    if otp_secret:
        return decrypt(otp_secret)

    otp_secret = b32encode(os.urandom(10)).decode("utf-8")
    set_default(user + "_otpsecret", encrypt(otp_secret))
    frappe.db.commit()
    return otp_secret


def get_verification_method(email=None, phone=None):
    if phone:
        return "SMS"
    return "Email"


def get_verification_obj(user, token, otp_secret, email, phone):
    otp_issuer = frappe.db.get_value(
        "System Settings", "System Settings", "otp_issuer_name"
    )
    verification_method = get_verification_method(email, phone)
    verification_obj = None
    if verification_method == "SMS":
        # verification_obj = process_2fa_for_sms(user, token, otp_secret)
        send_token_via_sms(otpsecret=otp_secret, token=token, phone_no=phone)
    elif verification_method == "OTP App":
        # check if this if the first time that the user is trying to login. If so, send an email
        if not get_default(user + "_otplogin"):
            verification_obj = process_2fa_for_email(
                user, token, otp_secret, otp_issuer, method="OTP App"
            )
        else:
            verification_obj = process_2fa_for_otp_app(user, otp_secret, otp_issuer)
    elif verification_method == "Email" and email:
        verification_obj = process_2fa_for_email(user, token, otp_secret, otp_issuer)
    return verification_obj


def add_user_details(res, user):
    roles = frappe.get_all("Has Role", filters={"parent": user.name}, pluck="role")
    if "Supplier" in roles:
        role = "Supplier"
    elif "Customer" in roles:
        role = "Customer"

    res.update({"name": user.full_name, "type": role})
    return res


def create_contact(user, ignore_links=False, ignore_mandatory=False):
    from frappe.contacts.doctype.contact.contact import get_contact_name

    if user.name in ["Administrator", "Guest"]:
        return

    contact_name = get_contact_name(user.email)
    if not contact_name:
        contact = frappe.get_doc(
            {
                "doctype": "Contact",
                "first_name": user.first_name,
                "last_name": user.last_name,
                "user": user.name,
                "gender": user.gender,
                "company_name": user.flags.company_name,
            }
        )

        if user.email:
            contact.add_email(user.email, is_primary=True)

        if user.phone:
            contact.add_phone(user.phone, is_primary_phone=True)

        if user.mobile_no:
            contact.add_phone(user.mobile_no, is_primary_mobile_no=True)
        contact.insert(
            ignore_permissions=True,
            ignore_links=ignore_links,
            ignore_mandatory=ignore_mandatory,
        )
        create_customer_supplier(contact=contact, user_type=user.flags.app_user_type)

    else:
        contact = frappe.get_doc("Contact", contact_name)
        contact.first_name = user.first_name
        contact.last_name = user.last_name
        contact.gender = user.gender

        # Add mobile number if phone does not exists in contact
        if user.phone and not any(
            new_contact.phone == user.phone for new_contact in contact.phone_nos
        ):
            # Set primary phone if there is no primary phone number
            contact.add_phone(
                user.phone,
                is_primary_phone=not any(
                    new_contact.is_primary_phone == 1
                    for new_contact in contact.phone_nos
                ),
            )

        # Add mobile number if mobile does not exists in contact
        if user.mobile_no and not any(
            new_contact.phone == user.mobile_no for new_contact in contact.phone_nos
        ):
            # Set primary mobile if there is no primary mobile number
            contact.add_phone(
                user.mobile_no,
                is_primary_mobile_no=not any(
                    new_contact.is_primary_mobile_no == 1
                    for new_contact in contact.phone_nos
                ),
            )

        contact.save(ignore_permissions=True)
        frappe.db.commit()


def create_customer_supplier(contact, user_type):
    if user_type == "Customer":
        customer = frappe.get_doc(
            {
                "doctype": "Customer",
                "customer_group": "Commercial",
                "territory": "All Territories",
                "customer_type": "Company",
                "customer_name": contact.company_name,
                "email_id": contact.email_id,
                "mobile_no": contact.phone or contact.mobile_no,
                "customer_primary_contact": contact.name,
                # "company_name": escape_html(company_name)
            }
        ).insert(ignore_permissions=True)
        contact.append("links", dict(link_doctype=user_type, link_name=customer.name))
        contact.save(ignore_permissions=True)
        frappe.db.commit()
    elif user_type == "Supplier":
        supplier = frappe.get_doc(
            {
                "doctype": "Supplier",
                "supplier_group": "All Supplier Groups",
                "supplier_type": "Company",
                "supplier_name": contact.company_name,
                "supplier_primary_contact": contact.name,
                "mobile_no": contact.phone or contact.mobile_no,
                "email_id": contact.email_id,
            }
        ).insert(ignore_permissions=True)
        contact.append("links", dict(link_doctype=user_type, link_name=supplier.name))
        contact.save(ignore_permissions=True)
        frappe.db.commit()


@frappe.whitelist(methods=["POST"])
def logout():
    try:
        auth = frappe.local.request.headers.get("Authorization")
        if auth and len(auth.split(" ")) == 2:
            api_key = auth.split(" ")[1].split(":")[0]
            user = frappe.db.get("User", {"api_key": api_key})
        else:
            if frappe.session.user != "Guest":
                frappe.local.login_manager.logout(user=frappe.session.user)
                frappe.local.response.http_status_code = 200
                return {"status": "success", "message": "Logged out successfully"}

        if user:
            # reset auth keys
            generate_keys(user.get("name"))

            # delete firebase token
            device_ids = frappe.get_all(
                "User Device",
                filters={"user": user.get("name")},
                pluck="name",
                order_by="modified desc",
            )
            if len(device_ids) > 1:
                frappe.log_error(
                    title="Multiple device id for a user",
                    message=f"Multiple device id found for {user.get('name')}\n {device_ids}",
                )
            if device_ids:
                id_doc = frappe.get_doc("User Device", device_ids[0])
                id_doc.device_id = ""
                id_doc.save(ignore_permissions=True)
                frappe.db.commit()
            frappe.local.response.http_status_code = 200
            return {"status": "success", "message": "Logged out successfully"}

    except:
        frappe.local.response.http_status_code = 500
        return {"status": "error", "message": "An unexpected error occurred"}


@frappe.whitelist(allow_guest=True)
def web_login(email=None, phone=None, pwd=None, otp=None, tmp_id=None, fcm_token=None):
    user = None
    if email:
        user = frappe.db.get("User", {"email": email, "enabled": 1})
    elif phone:
        user = frappe.db.get("User", {"mobile_no": phone, "enabled": 1})

    if not user:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "User not found"}

    if phone and not user.email_otp_verified:
        frappe.local.response.http_status_code = 412
        return {"status": "error", "message": "Email verification is pending"}

    if (email or phone) and not pwd and not otp and not tmp_id:
        authenticate_for_2factor(user.name, email, phone)

    elif (email or phone) and otp and tmp_id:
        if confirm_otp_token(otp, tmp_id, phone):
            if phone and not user.email_otp_verified:
                frappe.local.response.http_status_code = 412
                return {"status": "error", "message": "Email verification is pending"}

            # mark email_otp_verified
            frappe.db.set_value(
                "User", user.name, "email_otp_verified", 1, update_modified=False
            )
            save_device_id(user.name, fcm_token)
            # res = generate_keys(user.name)
            res = {}
            login_manager = frappe.auth.LoginManager()
            login_manager.user = user.name
            # login_manager.authenticate(user=user.name, pwd=pwd)
            login_manager.post_login()
            res = add_user_details(res, user)
            res["sid"] = frappe.session.sid
            frappe.local.response.http_status_code = 200
            return {"status": "success", "message": res}
        else:
            frappe.local.response.http_status_code = 400
            return {"status": "error", "message": "Otp verification failed"}

    elif (email or phone) and pwd:
        login_manager = frappe.auth.LoginManager()
        try:
            login_manager.authenticate(user=user.name, pwd=pwd)
            login_manager.post_login()
            if not user.email_otp_verified:
                # return error code 411 and trigger otp
                authenticate_for_2factor(user.name, email, phone)
                frappe.local.response.http_status_code = 411
                return
            save_device_id(user.name, fcm_token)
            # res = generate_keys(user.name)
            res = {}
            res = add_user_details(res, user)
            res["sid"] = frappe.session.sid
            frappe.local.response.http_status_code = 200
            return {"status": "success", "message": res}
        except:
            frappe.local.response.http_status_code = 400
            return {"status": "error", "message": "Wrong password"}


@frappe.whitelist(allow_guest=True, methods=["POST"])
def web_signup(
    register_as,
    company_name,
    full_name,
    email,
    pwd,
    phone,
    otp=None,
    tmp_id=None,
    fcm_token=None,
):
    # TODO create customer/supplier
    if is_signup_disabled():
        frappe.local.response.http_status_code = 400
        return {"status": "error", "message": "Sign up is disabled"}
    if not (register_as and company_name and email and pwd and phone):
        frappe.local.response.http_status_code = 406
        return {"status": "error", "message": "Mandatory parameters are missing"}

    if register_as not in ["Buyer", "Customer", "Supplier"]:
        frappe.local.response.http_status_code = 406
        return {"status": "error", "message": "Mandatory parameters are missing"}

    if register_as == "Buyer":
        register_as = "Customer"

    user = frappe.db.get("User", {"email": email})
    if user:
        if user.enabled and user.email_otp_verified:
            frappe.local.response.http_status_code = 409
            return {"status": "error", "message": "User is already registered"}
        elif (
            user.enabled
            and not user.email_otp_verified
            and (email or phone)
            and not otp
            and not tmp_id
        ):
            # return with tmp_id
            authenticate_for_2factor(user.name, email, phone)

        elif (
            user.enabled
            and not user.email_otp_verified
            and (email or phone)
            and otp
            and tmp_id
        ):
            if confirm_otp_token(otp, tmp_id):
                frappe.db.set_value(
                    "User", user.name, "email_otp_verified", 1, update_modified=False
                )
                save_device_id(user.name, fcm_token)
                res = {}
                login_manager = frappe.auth.LoginManager()
                login_manager.user = user.name
                login_manager.post_login()
                res["sid"] = frappe.session.sid
                res = add_user_details(res, user)
                frappe.local.response.http_status_code = 200
                return {"status": "success", "message": res}
            else:
                frappe.local.response.http_status_code = 400
                return {"status": "error", "message": "Otp verification failed"}
        else:
            frappe.local.response.http_status_code = 410
            return {"status": "error", "message": "User is registered but disabled"}
    else:
        if frappe.db.get_creation_count("User", 60) > 300:
            frappe.local.response.http_status_code = 429
            return {
                "status": "error",
                "message": "Too many users signed up recently, so the registration is disabled. Please try back in an hour",
            }
        if frappe.db.get("User", {"mobile_no": phone}):
            frappe.local.response.http_status_code = 405
            return {
                "status": "error",
                "message": "This mobile is linked with different user",
            }

        user = frappe.get_doc(
            {
                "doctype": "User",
                "email": email,
                "first_name": full_name,
                "enabled": 1,
                "new_password": pwd,
                "user_type": "Website User",
                "mobile_no": phone,
                "email_otp_verified": 0,
            }
        )
        user.flags.ignore_permissions = True
        user.flags.ignore_password_policy = True
        user.flags.app_user = True
        user.flags.app_user_type = register_as
        user.flags.company_name = company_name
        user.insert()
        frappe.db.commit()
        update_password(user.name, pwd)
        frappe.db.commit()

        authenticate_for_2factor(user.name, email)


@frappe.whitelist(allow_guest=True, methods=["POST"])
def web_reset_password(
    email, phone=None, pwd=None, otp=None, tmp_id=None, fcm_token=None
):
    if email:
        user = frappe.db.get("User", {"email": email, "enabled": 1})
    elif phone:
        user = frappe.db.get("User", {"mobile_no": phone, "enabled": 1})

    if user:
        if (email or phone) and not pwd and not otp:
            authenticate_for_2factor(user.name, email, phone)
        elif (email or phone) and pwd and otp and tmp_id:
            if confirm_otp_token(otp, tmp_id, phone):
                update_password(user.name, pwd)
                frappe.db.commit()
                # save_device_id(user.name, fcm_token)
                # res = generate_keys(user.name)
                res = {}
                frappe.local.login_manager.logout(user=frappe.session.user)
                login_manager = frappe.auth.LoginManager()
                login_manager.user = user.name
                login_manager.post_login()
                res = add_user_details(res, user)
                res["sid"] = frappe.session.sid
                frappe.local.response.http_status_code = 200
                return {"status": "success", "message": res}
            else:
                frappe.local.response.http_status_code = 400
                return {"status": "error", "message": "Otp verification failed"}
        else:
            frappe.local.response.http_status_code = 400
            return {"status": "error", "message": "Received improper request"}
    else:
        frappe.local.response.http_status_code = 404
        return {"status": "error", "message": "User not found"}


def send_token_via_sms(otpsecret, token=None, phone_no=None):
    """Send token as sms to user."""
    if not phone_no:
        return False

    ss = frappe.get_doc("SMS Settings", "SMS Settings")
    if not ss.sms_gateway_url:
        return False

    hotp = pyotp.HOTP(otpsecret)
    args = {
        ss.message_parameter: "Your OTP is: {}. Do not share it with anyone. For web access, visit us at aksum.co.in".format(
            hotp.at(int(token))
        )
    }

    for d in ss.get("parameters"):
        args[d.parameter] = d.value

    args[ss.receiver_parameter] = phone_no

    sms_args = {
        "params": args,
        "gateway_url": ss.sms_gateway_url,
        "use_post": ss.use_post,
    }
    frappe.enqueue(
        method=send_request,
        queue="short",
        timeout=300,
        event=None,
        is_async=True,
        job_name=None,
        now=False,
        **sms_args,
    )
    return True


def send_request(gateway_url, params, headers=None, use_post=False, use_json=False):
    import requests

    if not headers:
        headers = get_headers()
    kwargs = {"headers": headers}

    if use_json:
        kwargs["json"] = params
    elif use_post:
        kwargs["data"] = params
    else:
        kwargs["params"] = params

    if use_post:
        response = requests.post(gateway_url, **kwargs)
    else:
        response = requests.get(gateway_url, **kwargs)
    response.raise_for_status()
    create_sms_log(params, response)
    return response.status_code


def create_sms_log(args, response):
    sl = frappe.new_doc("SMS Log")
    sl.sent_on = nowdate()
    sl.message = args["message"]
    sl.no_of_requested_sms = 1
    sl.requested_numbers = args["to"]
    sl.no_of_sent_sms = 1
    sl.sent_to = args["to"]
    sl.response = response.text
    sl.flags.ignore_permissions = True
    sl.save()
