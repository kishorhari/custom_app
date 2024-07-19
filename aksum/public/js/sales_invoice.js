frappe.ui.form.on("Sales Invoice", {
	refresh: function(frm) {
		if(!frm.is_new()){
            aksum.utils.dashboard_timeline(frm);
        };
		if (frm.doc.docstatus == 1 && frm.doc.is_return == 0) {
            frm.add_custom_button(__('Submit POD'), function() {
				frappe.new_doc('POD', {
                    customer: frm.doc.customer,
                    sales_invoice: frm.doc.name
                });
                // frappe.msgprint(__('Custom Button Clicked!'));
            }, __("Create"));
        }
	},
    before_save: function(frm) {
        // Initial validation flag
        // frappe.validated = true;
        // if(frm.doc.return_against == 1){
        //     frappe.call({
        //         method: "frappe.client.get_list",
        //         args: {
        //             doctype: "Sales Invoice",
        //             fields: ["name"],
        //             filters: {
        //                 return_against: frm.doc.return_against,
        //                 docstatus : 1
        //             },
        //             limit_page_length: 10
        //         },
        //         callback: function(r) {
        //             console.log(r.message)
        //             if (r.message && r.message.length > 0 && frm.doc.return_against == 1) {
        //                 // If condition is met, invalidate the save operation
        //                 frappe.validated = false;
        //                 frappe.msgprint({
        //                     title: __('Sales Return'),
        //                     message: __('Credit Note against this Invoice is already created.'),
        //                     indicator: 'red'
        //                 });
        //                 frappe.set_route("List", "Sales Invoice");
        //             }
        //         }
        //     });
        // }
    }
})