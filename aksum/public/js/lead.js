frappe.ui.form.on('Opportunity Item', {
    rate: function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];

        row.amount = (row.qty || 0) * (row.rate || 0);
        row.base_rate = row.rate;
        row.base_amount = row.amount;

        frm.refresh_field('selected_product_information');
    },
    qty: function (frm, cdt, cdn) {
        let row = locals[cdt][cdn];

        row.amount = (row.qty || 0) * (row.rate || 0);
        row.base_rate = row.rate;
        row.base_amount = row.amount;

        frm.refresh_field('selected_product_information');
    }
});
