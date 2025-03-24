// display billing address
frappe.ui.form.on("Job Work", "invoice_to",
    function(frm, cdt, cdn) {
        if(frm.doc.invoice_to){
            return frm.call({
                method: "frappe.contacts.doctype.address.address.get_address_display",
                args: {"address_dict": frm.doc.invoice_to 

                },
                callback: function(r) {
                    if(r.message)
                        frm.set_value("address", r.message);
                    }
                });
            }
        else{
            frm.set_value("address", "");
        }
    }
);

// display shipping address
frappe.ui.form.on("Job Work", "ship_to",
    function(frm, cdt, cdn) {
        if(frm.doc.ship_to){
            return frm.call({
                method: "frappe.contacts.doctype.address.address.get_address_display",
                args: {"address_dict": frm.doc.ship_to 

                },
                callback: function(r) {
                    if(r.message)
                        frm.set_value("ship_address", r.message);
                    }
                });
            }
        else{
            frm.set_value("address", "");
        }
    }
);

// Create button for select item from any of SI & PI
frappe.ui.form.on('Job Work', {
    refresh: function (frm) {
        // Add the main dropdown button
        frm.add_custom_button(__('Get Item From'), null, null, 'btn-primary')
            .addClass('dropdown-toggle')
            .attr('data-toggle', 'dropdown');

        const dropdown = $(`<ul class="dropdown-menu" style="min-width: 120px;">
            <li><a class="dropdown-item" data-action="purchase_order">Purchase Order</a></li>
        </ul>`);

        frm.custom_buttons['Get Item From'].parent().addClass('btn-group').append(dropdown);

        dropdown.on('click', 'a', function () {
            const action = $(this).attr('data-action');
            if (action === 'purchase_order') {
                get_invoices('Purchase Order', frm);
            } 
            // else if (action === 'Purchase Receipt') {
            //     get_invoices('Purchase Invoice', frm);
            // }
        });
    }
});


function get_invoices(invoice_type, frm) {
    frappe.call({
        method: 'frappe.client.get_list',
        args: {
            doctype: invoice_type,
            fields: ['name', 'supplier', 'transaction_date'],
            limit_page_length: 10
        },
        callback: function (r) {
            if (r.message && r.message.length > 0) {
                // Show a dialog with the list of invoices
                const dialog = new frappe.ui.Dialog({
                    title: `Select ${invoice_type}`,
                    fields: [
                        {
                            fieldname: 'invoice_list',
                            fieldtype: 'Table',
                            label: 'Invoices',
                            fields: [
                                {
                                    fieldname: 'invoice_name',
                                    label: 'Invoice Name',
                                    fieldtype: 'Data',
                                    in_list_view: 1
                                },
                                {
                                    fieldname: 'supplier',
                                    label: 'Supplier',
                                    fieldtype: 'Data',
                                    in_list_view: 1
                                },
                                {
                                    fieldname: 'posting_date',
                                    label: 'Posting Date',
                                    fieldtype: 'Date',
                                    in_list_view: 1
                                }
                            ],
                            data: r.message.map(invoice => ({
                                invoice_name: invoice.name,
                                supplier: invoice.supplier || '',
                                posting_date: invoice.posting_date
                            })),
                            get_data: () => []
                        }
                    ],
                    primary_action_label: 'Map Items',
                    primary_action: function (data) {
                        const selected_invoice = data.invoice_list[0]; // Assuming only one can be selected
                        if (selected_invoice) {
                            frappe.call({
                                method: 'frappe.client.get',
                                args: {
                                    doctype: invoice_type,
                                    name: selected_invoice.invoice_name
                                },
                                callback: function (r) {
                                    if (r.message) {
                                        const invoice_items = r.message.items || [];
                                        console.log("invoice item",invoice_items)
                                        invoice_items.forEach(item => {
                                            const child = frm.add_child('items');
                                            frappe.model.set_value(child.doctype, child.name, 'item_code', item.item_code);
                                            frappe.model.set_value(child.doctype, child.name, 'description', item.description);
                                            frappe.model.set_value(child.doctype, child.name, 'qty', item.qty);
                                            frappe.model.set_value(child.doctype, child.name, 'rate', item.rate);
                                            frappe.model.set_value(child.doctype, child.name, 'uom', item.uom);
                                        });
                                        frm.refresh_field('items');
                                        frappe.msgprint(`${invoice_type} items mapped successfully.`);
                                    }
                                }
                            });
                        }
                        dialog.hide();
                    }
                });

                dialog.show();
            } else {
                frappe.msgprint(`No ${invoice_type}s found.`);
            }
        }
    });
}


frappe.ui.form.on('Job Work Item', {
    rate: function (frm, cdt, cdn) {
        calculate_amount_and_totals(frm, cdt, cdn);
    },
    qty: function (frm, cdt, cdn) {
        calculate_amount_and_totals(frm, cdt, cdn);
    }
});

frappe.ui.form.on('Job Work', {
    job_work_items_add: function (frm) {
        update_totals(frm);
    },
    job_work_items_add: function (frm) {
        update_totals(frm);
    }
});

// Function to calculate Amount in the child table and update totals
function calculate_amount_and_totals(frm, cdt, cdn) {
    const row = locals[cdt][cdn];
    row.amount = (row.rate || 0) * (row.qty || 0);
    frm.refresh_field('job_work_items');
    update_totals(frm);
}

// Function to update Total Qty and Grand Total in the parent form
function update_totals(frm) {
    let total_qty = 0;
    let grand_total = 0;

    (frm.doc.job_work_items || []).forEach(item => {
        total_qty += item.qty || 0;
        grand_total += item.amount || 0;
    });

    frm.set_value('qty', total_qty);
    frm.set_value('grand_total', grand_total);
}