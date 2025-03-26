frappe.ui.form.on("Sales Invoice", {
	refresh: function(frm) {
		// if(!frm.is_new()){
        //     aksum.utils.dashboard_timeline(frm);
        // };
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
    tc_name: function(frm) {
        // frm.set_value("custom_item_terms", "");
        // calculate_overdue_interest(frm);
    },
    before_save: function(frm) {
        // frm.set_value("custom_item_terms", "");
        // calculate_overdue_interest(frm);
    }
});

function calculate_overdue_interest(frm) {
    // Fetch Terms & Conditions
    frappe.call({
        method: "frappe.client.get",
        args: {
            doctype: "Terms and Conditions",
            name: frm.doc.tc_name
        },
        callback: function(response) {
            console.log("sdfsdf",response.message.custom_item_terms)
            if (response.message) {
                let interest_terms = response.message.custom_item_terms || [];
                let interest_table = generate_interest_table(frm.doc.items, interest_terms);

                // Append the generated table inside the HTML Editor field
                let existing_html = frm.doc.custom_item_terms || "";
                frm.set_value("custom_item_terms", existing_html + "<br>" + interest_table);
            }
        }
    });
}

// Function to generate the interest table
function generate_interest_table(items, interest_terms) {
    if (!interest_terms.length) return "<p>No interest terms defined.</p>";

    let table_html = `
    <table border='1' cellspacing='0' cellpadding='5' 
        style="border-collapse: collapse; text-align: justify; width: 100%; padding: 0px 0px 0px 0px !important;width:100%; white-space: nowrap;font-size: 9.4px;">
        <thead>
            <tr>
                <th><b>Item</b></th>
                <th><b>On Due Date Amount</b></th>`;

    interest_terms.forEach(term => {
        table_html += `<th><b>After ${term.days} Days (Rate ${term.percent_applicable}%)</b></th>`;
    });

    table_html += `</tr></thead><tbody>`;

    items.forEach(item => {
        let total_amount = item.amount;
        let row_html = `<tr>
            <td>${item.item_code}</td>
            <td>${total_amount.toFixed(2)}</td>`;

        interest_terms.forEach(term => {
            let interest_amount = (total_amount * (1 + term.percent_applicable / 100)).toFixed(2);
            row_html += `<td>${interest_amount}</td>`;
        });

        row_html += `</tr>`;
        table_html += row_html;
    });

    table_html += `</tbody></table>`;

    return table_html;
}
