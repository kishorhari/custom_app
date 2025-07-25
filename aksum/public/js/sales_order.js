frappe.ui.form.on("Sales Order", {
    refresh: function (frm) {
        if (!frm.is_new()) {
            aksum.utils.dashboard_timeline(frm);
        };
    }
})
frappe.require('erpnext/selling/sales_order.js', function() {
    erpnext.selling.SalesOrderController = erpnext.selling.SalesOrderController.extend({
        make_purchase_order: function () {
            frappe.call({
                method: "aksum.overrides.sales_order.get_linked_sq",
                args: {
                    doctype: cur_frm.doc.doctype,
                    docname: cur_frm.doc.name
                },
                callback: function (r) {
                    if (r.message) {
                        var dialog = new frappe.ui.Dialog({
                            title: __("Select Items"),
                            size: "medium",
                            fields: [
                                {
                                    fieldname: 'supplier_quotations', fieldtype: 'Table', label: 'Select Supplier Quotation',
                                    fields: [
                                        {
                                            fieldtype: 'Data',
                                            fieldname: 'supplier',
                                            label: __('Supplier'),
                                            read_only: 1,
                                            in_list_view: 1
                                        },
                                        {
                                            fieldtype: 'Data',
                                            fieldname: 'supplier_quotation',
                                            label: __('Supplier Quotation'),
                                            read_only: 1,
                                            in_list_view: 1
                                        },
                                    ],
                                    cannot_add_rows: true,
                                    cannot_delete_rows: true,
                                    in_editable_grid: false,

                                }
                            ],
                            primary_action_label: 'Create Purchase Order',
                            primary_action(args) {
                                if (!args) return;

                                let selected_items = dialog.fields_dict.supplier_quotations.grid.get_selected_children();
                                if (selected_items.length == 0) {
                                    frappe.throw({ message: 'Please select Items from the Table', title: __('Items Required'), indicator: 'blue' })
                                }
                                if (selected_items.length > 1) {
                                    frappe.throw({ message: 'Please select only one Item from the Table', title: __('Items Required'), indicator: 'blue' })
                                }

                                selected_items[0]["sales_order"] = cur_frm.doc.name;
                                frappe.model.open_mapped_doc({
                                    method: "aksum.overrides.sales_order.make_purchase_order",
                                    frm: cur_frm,
                                    args: selected_items[0],
                                });
                                dialog.hide();
                            }
                        });
                        dialog.show();

                        dialog.fields_dict["supplier_quotations"].df.data = r.message;
                        dialog.get_field("supplier_quotations").refresh();
                    }
                }
            })
        },
    })
})

$.extend(cur_frm.cscript, new erpnext.selling.SalesOrderController({ frm: cur_frm }));