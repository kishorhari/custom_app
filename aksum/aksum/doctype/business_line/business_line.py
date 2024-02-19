# Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
# For license information, please see license.txt

# import frappe
from frappe.model.document import Document
from frappe.website.utils import cleanup_page_name

class BusinessLine(Document):
	def before_save(self):
		if not self.slug:
			self.slug = cleanup_page_name(self.name)
