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
        frappe.validated = true;
        if(frm.doc.return_against == 1){
            frappe.call({
                method: "frappe.client.get_list",
                args: {
                    doctype: "Sales Invoice",
                    fields: ["name"],
                    filters: {
                        reference_number: frm.doc.reference_number,
                        docstatus : 1
                    },
                    limit_page_length: 10
                },
                callback: function(r) {
                    console.log(r.message)
                    if (r.message && r.message.length > 0 && frm.doc.return_against) {
                        // If condition is met, invalidate the save operation
                        frappe.validated = false;
                        frappe.msgprint({
                            title: __('Sales Return'),
                            message: __('Credit Note against this Invoice is already created.'),
                            indicator: 'red'
                        });
                        frappe.set_route("List", "Sales Invoice");
                    }
                }
            });
        }
    }
})


// Add terms and condtion if amount in paid by due date
frappe.ui.form.on('Sales Invoice', {
    refresh: function(frm) {
        if (frm.doc.items && frm.doc.items.length) {
            let interest_terms = [
                { days: 30, percent_applicable: 1 },
                { days: 60, percent_applicable: 2 },
                { days: 90, percent_applicable: 2.5 }
            ];

            let items = frm.doc.items.map(item => ({
                item_code: item.item_code,
                amount: item.amount
            }));

            let table_html = generate_interest_table(items, interest_terms);

            // Set the generated table inside the custom HTML field
            frm.set_value('custom_item_terms', table_html);
        }
    }
});

// Function to generate the interest table
function generate_interest_table(items, interest_terms) {
    if (!interest_terms.length) return "No interest terms defined.";

    let table_html = `
    <table border="1" cellspacing="0" cellpadding="5" 
        style="border-collapse: collapse; width: 100%; text-align: center; table-layout: fixed;">
        <thead>
            <tr>
                <th style="font-weight: bold; width: 20%; white-space: nowrap;">Item</th>
                <th style="font-weight: bold; width: 20%; white-space: nowrap;">On Due Date Amount</th>`;

    interest_terms.forEach(term => {
        table_html += `
            <th style="font-weight: bold; width: 20%; white-space: nowrap;">After ${term.days} Days <br> (Rate ${term.percent_applicable}%)</th>`;
    });

    table_html += `</tr></thead><tbody>`;

    items.forEach(item => {
        let total_amount = item.amount;
        let row_html = `<tr>
            <td style="text-align: center;">${item.item_code}</td>
            <td style="text-align: center;">${total_amount.toFixed(2)}</td>`;

        interest_terms.forEach(term => {
            let interest_amount = (total_amount * (1 + term.percent_applicable / 100)).toFixed(2);
            row_html += `<td style="text-align: center;">${interest_amount}</td>`;
        });

        row_html += `</tr>`;
        table_html += row_html;
    });

    table_html += `</tbody></table>`;

    return table_html;
}