frappe.ui.form.on("Sales Invoice", {
	refresh: function(frm) {
		if(!frm.is_new()){
            aksum.utils.dashboard_timeline(frm);
        };
	}
})