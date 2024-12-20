from . import __version__ as app_version

app_name = "aksum"
app_title = "Aksum"
app_publisher = "Aksum Trademart Pvt Ltd"
app_description = "Aksum Core Application"
app_email = "co-founder@aksum.co.in"
app_license = "MIT"

# Includes in <head>
# ------------------

# include js, css files in header of desk.html
# app_include_css = "/assets/aksum/css/aksum.css"
app_include_js = "/assets/aksum/js/aksum.js"

# include js, css files in header of web template
# web_include_css = "/assets/aksum/css/aksum.css"
# web_include_js = "/assets/aksum/js/aksum.js"

# include custom scss in every website theme (without file extension ".scss")
# website_theme_scss = "aksum/public/scss/website"

# include js, css files in header of web form
# webform_include_js = {"doctype": "public/js/doctype.js"}
# webform_include_css = {"doctype": "public/css/doctype.css"}

# include js in page
# page_js = {"page" : "public/js/file.js"}

# include js in doctype views
doctype_js = {
    "Purchase Invoice" : "public/js/purchase_invoice.js",
    "Sales Invoice" : "public/js/sales_invoice.js",
    "Opportunity": "public/js/opportunity.js",
    "Request for Quotation": "public/js/request_for_quotation.js",
    "Supplier Quotation": "public/js/supplier_quotation.js",
    "Quotation": "public/js/quotation.js",
    "Sales Order": "public/js/sales_order.js",
    "Purchase Order": "public/js/purchase_order.js",
    "Journal Entry": "public/js/journal_entry.js",
    "Item": "public/js/item.js",
    "Customer": "public/js/customer.js"
}
# doctype_list_js = {"doctype" : "public/js/doctype_list.js"}
# doctype_tree_js = {"doctype" : "public/js/doctype_tree.js"}
# doctype_calendar_js = {"doctype" : "public/js/doctype_calendar.js"}

# Home Pages
# ----------

# application home page (will override Website Settings)
# home_page = "login"

# website user home page (by Role)
# role_home_page = {
#	"Role": "home_page"
# }

# Generators
# ----------

# automatically create page for each record of this doctype
# website_generators = ["Web Page"]

# Jinja
# ----------

# add methods and filters to jinja environment
# jinja = {
#	"methods": "aksum.utils.jinja_methods",
#	"filters": "aksum.utils.jinja_filters"
# }

# Installation
# ------------

# before_install = "aksum.install.before_install"
# after_install = "aksum.install.after_install"

# Uninstallation
# ------------

# before_uninstall = "aksum.uninstall.before_uninstall"
# after_uninstall = "aksum.uninstall.after_uninstall"

# Integration Setup
# ------------------
# To set up dependencies/integrations with other apps
# Name of the app being installed is passed as an argument

# before_app_install = "aksum.utils.before_app_install"
# after_app_install = "aksum.utils.after_app_install"

# Integration Cleanup
# -------------------
# To clean up dependencies/integrations with other apps
# Name of the app being uninstalled is passed as an argument

# before_app_uninstall = "aksum.utils.before_app_uninstall"
# after_app_uninstall = "aksum.utils.after_app_uninstall"

# Desk Notifications
# ------------------
# See frappe.core.notifications.get_notification_config

# notification_config = "aksum.notifications.get_notification_config"

# Permissions
# -----------
# Permissions evaluated in scripted ways

permission_query_conditions = {
	"Quotation": "aksum.overrides.quotation.get_permission_query_conditions",
    "Opportunity": "aksum.overrides.opportunity.get_permission_query_conditions",
    "Sales Order": "aksum.overrides.sales_order.get_permission_query_conditions",
    "Purchase Invoice": "aksum.overrides.purchase_invoice.get_permission_query_conditions",
    "Sales Invoice": "aksum.overrides.sales_invoice.get_permission_query_conditions",    
}
#
# has_permission = {
#	"Event": "frappe.desk.doctype.event.event.has_permission",
# }

# DocType Class
# ---------------
# Override standard doctype classes

override_doctype_class = {
	"Quotation": "aksum.overrides.quotation.CustomQuotation",
    "Sales Order": "aksum.overrides.sales_order.CustomSalesOrder",
    "Purchase Invoice": "aksum.overrides.purchase_invoice.CustomPurchaseInvoice",
    "Sales Invoice": "aksum.overrides.sales_invoice.CustomSalesInvoice",
    "User": "aksum.overrides.user.User",
    "Notification": "aksum.overrides.notification.CustomNotification",
    "Opportunity": "aksum.overrides.opportunity.CustomOpportunity",
    "Request for Quotation": "aksum.overrides.request_for_quotation.CustomRequestforQuotation",
    "Supplier Quotation": "aksum.overrides.supplier_quotation.CustomSupplierQuotation",
    "Purchase Order": "aksum.overrides.purchase_order.CustomPurchaseOrder",
    "Item Group": "aksum.overrides.item_group.CustomItemGroup",
    "Brand": "aksum.overrides.brand.CustomBrand"
}

# Document Events
# ---------------
# Hook on document methods and events

# doc_events = {
#	"*": {
#		"on_update": "method",
#		"on_cancel": "method",
#		"on_trash": "method"
#	}
# }

# Scheduled Tasks
# ---------------

# scheduler_events = {
#	"all": [
#		"aksum.tasks.all"
#	],
#	"daily": [
#		"aksum.tasks.daily"
#	],
#	"hourly": [
#		"aksum.tasks.hourly"
#	],
#	"weekly": [
#		"aksum.tasks.weekly"
#	],
#	"monthly": [
#		"aksum.tasks.monthly"
#	],
# }

# Testing
# -------

# before_tests = "aksum.install.before_tests"

# Overriding Methods
# ------------------------------
#
override_whitelisted_methods = {
	"erpnext.buying.doctype.supplier_quotation.supplier_quotation.make_quotation": "aksum.overrides.supplier_quotation.make_quotation",
    "erpnext.crm.doctype.opportunity.opportunity.make_request_for_quotation": "aksum.overrides.opportunity.make_request_for_quotation"
}
#
# each overriding function accepts a `data` argument;
# generated from the base implementation of the doctype dashboard,
# along with any modifications made in other Frappe apps
# override_doctype_dashboards = {
#	"Task": "aksum.task.get_dashboard_data"
# }

# exempt linked doctypes from being automatically cancelled
#
# auto_cancel_exempted_doctypes = ["Auto Repeat"]

# Ignore links to specified DocTypes when deleting documents
# -----------------------------------------------------------

# ignore_links_on_delete = ["Communication", "ToDo"]

# Request Events
# ----------------
# before_request = ["aksum.utils.before_request"]
# after_request = ["aksum.utils.after_request"]

# Job Events
# ----------
# before_job = ["aksum.utils.before_job"]
# after_job = ["aksum.utils.after_job"]

# User Data Protection
# --------------------

# user_data_fields = [
#	{
#		"doctype": "{doctype_1}",
#		"filter_by": "{filter_by}",
#		"redact_fields": ["{field_1}", "{field_2}"],
#		"partial": 1,
#	},
#	{
#		"doctype": "{doctype_2}",
#		"filter_by": "{filter_by}",
#		"partial": 1,
#	},
#	{
#		"doctype": "{doctype_3}",
#		"strict": False,
#	},
#	{
#		"doctype": "{doctype_4}"
#	}
# ]

# Authentication and authorization
# --------------------------------

auth_hooks = [
	"aksum.auth.validate"
]

cors = {
    "allow_origins": "*",
    "allow_methods": ["GET", "POST"],
    "allow_headers": ["Content-Type", "Authorization"],
}
