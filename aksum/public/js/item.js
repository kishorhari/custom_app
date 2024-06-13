frappe.ui.form.on("Item", {
    item_group: function (frm) {
        if(cur_frm.is_new()){
            let item_group = cur_frm.doc.item_group;
            frappe.call({
                method: "aksum.api.new_item_code_by_item_group",
                args: {
                    item_group: item_group
                },
                callback: function (r) {
                    if (r.message) {
                        let transformed_item_group = r.message;
                        console.log(transformed_item_group);
                        cur_frm.set_value("item_code",transformed_item_group)
                        // cur_frm.set_value("item_name","")
                    }
                }
            });
        }   
    }
})