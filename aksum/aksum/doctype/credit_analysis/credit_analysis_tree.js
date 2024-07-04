frappe.treeview_settings['Credit Analysis'] = {
    // get_tree_nodes: 'aksum.aksum.doctype.credit_analysis.credit_analysis.get_children',
    breadcrumb: 'aksum',
    title: __('Credit Analysis'),
    onload: function(treeview) {
        treeview.page.add_inner_button(__('Submit'), function() {
            frappe.call({
                method: "aksum.aksum.doctype.credit_analysis.credit_analysis.get_credit_analysis_tree",
                callback: function(response) {
                    console.log("sdfadf",response)
                    if (response.message) {
                        frappe.msgprint({
                            title: __('Data Submit'),
                            indicator: 'green',
                            message: __('Data Submitted successfully.')
                        });
                        console.log(response.message);
                    } else {
                        frappe.msgprint({
                            title: __('Error'),
                            indicator: 'red',
                            message: __('Failed to Submit data.')
                        });
                    }
                },
                error: function(error) {
                    frappe.msgprint({
                        title: __('Error'),
                        indicator: 'red',
                        message: __('Failed to submit data. See console for details.')
                    });
                    console.error(error);
                }
            });
            // frappe.msgprint(__('Custom button clicked!'));
        }).addClass('btn-primary').insertBefore(treeview.page.btn_secondary);
    }
};
