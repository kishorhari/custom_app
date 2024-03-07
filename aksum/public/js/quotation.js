frappe.ui.form.on("Quotation", {
    refresh: function (frm) {
        if (!frm.is_new()) {
            aksum.utils.dashboard_timeline(frm);
        };
    },
    // onload_post_render: function (frm) {
    //     if (frm.is_new() && frm.doc.party_name) {
    //         frm.trigger("party_name");
    //     }
    // },
})