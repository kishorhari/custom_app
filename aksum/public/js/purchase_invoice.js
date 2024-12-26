frappe.ui.form.on("Purchase Invoice", {
    refresh: function (frm) {
        frm.add_custom_button(__('Sales Invoice'), () => {
            frm.events.make_sales_invoice(frm);
        }, __('Create'));

        frm.add_custom_button(__('Job Work Challan'), function() {
            if (frm.doc.items.length > 0) {
                
                const items = frm.doc.items.map(item => ({
                    item_code: item.item_code,
                    qty: item.qty,
                    rate: item.rate,
                    amount: item.amount,
                }));
                console.log("item", items)
                frappe.new_doc('Job Work', {
                    party_type: frm.doc.doctype,
                    party: frm.doc.name,
                    items: items
                });
            } else {
                frappe.msgprint(__('No items found in this Purchase Invoice.'));
            }
        }, __('Create'));

        if(!frm.is_new()){
            aksum.utils.dashboard_timeline(frm);
        };
    },

    make_sales_invoice: function (frm) {
        frappe.model.open_mapped_doc({
            method: "aksum.overrides.purchase_invoice.make_sales_invoice",
            frm: frm,
            freeze_message: __("Creating Sales Invoice ...")
        })
    }
})