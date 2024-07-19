// Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
// For license information, please see license.txt

frappe.ui.form.on("POD", {
	refresh: function(frm) {
		if(!frm.is_new()){
            // aksum.utils.dashboard_timeline(frm);
        };
	}
})
frappe.ui.form.on('POD', {
	on_submit: function(frm) {
		// console.log("sjfksdfksdfksdf")
        frappe.call({
            method: 'frappe.client.set_value',
            args: {
                doctype: 'Sales Invoice',
                name: frm.doc.sales_invoice,
                fieldname: {
                    pod: 1,
                    pod_refrence: frm.doc.name
                }
            },
            callback: function(response) {
                if (!response.exc) {
                    frappe.msgprint(__('Sales Invoice updated with POD information.'));
                } else {
                    frappe.msgprint(__('Failed to update Sales Invoice.'));
                }
            }
        });
    }
});
