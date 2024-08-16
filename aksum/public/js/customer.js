// Add "Initiate Credit Check" button in Create Button
frappe.ui.form.on("Customer", {
    refresh: function(frm) {
        frm.add_custom_button(__('Initiate Credit Check'), function() {
            if (!frm.doc.gst || !frm.doc.cin) {
                frappe.msgprint(__('GST and CIN cannot be blank.'));
            } else {
                frappe.new_doc('Customer Information', {
                    customer: frm.doc.name,
                    cin: frm.doc.cin,
                    gst_no: frm.doc.gst,
                    company_name: frm.doc.name
                });
            }
        }, __("Create"));
    }
});