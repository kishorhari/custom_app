frappe.ui.form.on("Quotation", {
    refresh: function (frm) {
        if (!frm.is_new()) {
            aksum.utils.dashboard_timeline(frm);
        }
    },
    // onload_post_render: function (frm) {
    //     if (frm.is_new() && frm.doc.party_name) {
    //         frm.trigger("party_name");
    //     }
    // },
    before_submit: function (frm) {
        if (frm.doc.send_quote_whatsapp == 1) {
            let formatted_phone = '91' + frm.doc.contact_mobile;
            frappe.call({
                method: 'aksum.whatsappbot_api.create_yellow_ai_user',
                args: {
                    "first_name": frm.doc.customer_name,
                    "user_id": formatted_phone,
                    "phone": formatted_phone
                },
                callback: function (response_data) {
                    // If user already exists or creation is successful
                    if (response_data.message || response_data.error_code === 'USER_ALREADY_EXISTS') {
                        send_quotation_via_whatsapp(frm, formatted_phone);
                    }
                }
            });
        }
    }
});

function send_quotation_via_whatsapp(frm, formatted_phone) {
    frappe.call({
        method: 'aksum.whatsappbot_api.send_quotation_whatsapp',
        args: {
            "customer_number": formatted_phone,
            "quotation_id": frm.doc.name
        },
        callback: function (response_data) {
            // Handle the response
            if (response_data.message) {
                frappe.msgprint({
                    title: __('WhatsApp Quotation'),
                    indicator: 'green',
                    message: __('Quotation has been sent to the Customer WhatsApp')
                });
            }
        }
    });
}