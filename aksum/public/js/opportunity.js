frappe.ui.form.on("Opportunity", {
    refresh: function (frm) {
        // if (!frm.is_new()) {
        //     aksum.utils.dashboard_timeline(frm);
        // };
    }
    // before_save: function (frm) {
    //     if (frm.doc.with_items != 1){
    //         frappe.throw(`"With Items" should be enabled`);
    //     };
    // }
})