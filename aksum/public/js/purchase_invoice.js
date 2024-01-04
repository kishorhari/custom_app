frappe.ui.form.on("Purchase Invoice", {
    refresh: function (frm) {
        frm.add_custom_button(__('Sales Invoice'), () => {
            frm.events.make_sales_invoice(frm);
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