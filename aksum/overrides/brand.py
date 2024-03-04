from erpnext.setup.doctype.brand.brand import Brand
from frappe.website.utils import cleanup_page_name


class CustomBrand(Brand):
    def before_save(self):
        if not self.slug:
            self.slug = cleanup_page_name(self.brand).replace("_", "-")
