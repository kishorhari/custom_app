
// Auto Amount calcuation in Item Child table
frappe.ui.form.on('Opportunity Item', {
    rate: function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        row.amount = (row.qty || 0) * (row.rate || 0);
        frm.refresh_field('selected_product_information');
    },
    qty: function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];
        row.amount = (row.qty || 0) * (row.rate || 0);
        frm.refresh_field('selected_product_information');
    }
});
