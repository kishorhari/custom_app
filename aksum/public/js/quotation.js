frappe.ui.form.on("Quotation", {
    refresh: function (frm) {
        // if (!frm.is_new()) {
        //     aksum.utils.dashboard_timeline(frm);
        // }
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
                    console.log(response_data.message['status']);
            
                    // If user creation is successful or fails due to user already existing
                    if (response_data.message['status'] == "failure" || response_data.message['status'] == "success") {
                        send_quotation_via_whatsapp(frm, formatted_phone, function (error, response) {
                            if (error) {
                                console.error("Error sending quotation via WhatsApp:", error);
                                
                            } else {
                                console.log("Quotation sent via WhatsApp successfully:", response);
                                
                            }
                        });
                    }
                }
            });
        }
    }
});

function send_quotation_via_whatsapp(frm, formatted_phone, callback) {
    frappe.call({
        method: 'aksum.whatsappbot_api.send_quotation_whatsapp',
        args: {
            "customer_number": formatted_phone,
            "quotation_id": frm.doc.name
        },
        callback: function (response_data) {
            if (response_data.message) {
                frappe.msgprint({
                    title: __('WhatsApp Quotation'),
                    indicator: 'green',
                    message: __('Quotation sent via WhatsApp successfully')
                });
                callback(null, response_data.message);
            } else {
                callback('Failed to send quotation via WhatsApp', null);
            }
        }
    });
}