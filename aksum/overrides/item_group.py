import frappe
from erpnext.setup.doctype.item_group.item_group import ItemGroup
from frappe.website.utils import cleanup_page_name


class CustomItemGroup(ItemGroup):
    def before_save(self):
        if not self.slug:
            self.slug = cleanup_page_name(self.item_group_name)