frappe.ui.form.on("Quotation", {
    refresh: function (frm) {
        if(!frm.is_new()){
            aksum.utils.dashboard_timeline(frm);
        };
    }
})