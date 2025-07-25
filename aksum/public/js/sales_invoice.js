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
    before_save: function(frm) {
        if (frm.is_new() && frm.doc.tc_name) {
            frm.set_value("custom_item_terms", "");
            calculate_overdue_interest(frm);
        }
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
            console.log("sdfsdf",response.message.item_terms)
            if (response.message) {
                let interest_terms = response.message.item_terms || [];
                let interest_table = generate_interest_table(frm.doc.items, interest_terms);

                // Append the generated table inside the HTML Editor field
                let existing_html = frm.doc.custom_item_terms || "";
                frm.set_value("custom_item_terms", existing_html + "<br>" + interest_table);
            }
        }
    });
}

function generate_interest_table(items, interest_terms) {
    if (!interest_terms.length) return "<p>No interest terms defined.</p>";

    let table_html = `
    <table border='1' cellspacing='0' cellpadding='5' 
        style="border-collapse: collapse; text-align: justify; width: 100%; padding: 0px !important; white-space: nowrap; font-size: 9.4px;">
        <thead>
            <tr>
                <th><b>Item</b></th>
                <th><b>On Due Date Amount</b></th>`;

    interest_terms.forEach(term => {
        table_html += `<th><b>After ${term.days} Days</b></th>`;
    });

    table_html += `</tr></thead><tbody>`;

    // Initialize totals
    let total_due_amount = 0;
    let interest_totals = Array(interest_terms.length).fill(0);

    items.forEach(item => {
        let total_amount = item.amount;
        total_due_amount += total_amount;

        let row_html = `<tr>
            <td>${item.item_code}</td>
            <td>${total_amount.toFixed(2)}</td>`;

        interest_terms.forEach((term, index) => {
            let interest_amount = total_amount * (1 + term.percent_applicable / 100);
            interest_totals[index] += interest_amount;
            row_html += `<td>${interest_amount.toFixed(2)}</td>`;
        });

        row_html += `</tr>`;
        table_html += row_html;
    });

    // Add total row
    table_html += `<tr>
        <td><b>Total</b></td>
        <td><b>${total_due_amount.toFixed(2)}</b></td>`;

    interest_totals.forEach(total => {
        table_html += `<td><b>${total.toFixed(2)}</b></td>`;
    });

    table_html += `</tr>`;

    table_html += `</tbody></table>`;
    return table_html;
}

// Fetch due date from Payment Terms
frappe.ui.form.on('Sales Invoice', {
    onload: function(frm) {
        console.log("line no 141")
        // Set default due_date as today's date (only on new)
        if (frm.is_new() && !frm.doc.due_date) {
            console.log("here i am")
            frm.set_value('due_date', frappe.datetime.get_today());
        }
    },

    validate: function(frm) {
        // If Payment Terms exist, update due_date from first payment_schedule
        if (frm.doc.payment_schedule && frm.doc.payment_schedule.length > 0) {
            frm.set_value('due_date', frm.doc.payment_schedule[0].due_date);
        }
    }
});

