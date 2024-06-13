frappe.ui.form.on("Quotation", {
    refresh: function (frm) {
        if (!frm.is_new()) {
            aksum.utils.dashboard_timeline(frm);
        };
    },
    // onload_post_render: function (frm) {
    //     if (frm.is_new() && frm.doc.party_name) {
    //         frm.trigger("party_name");
    //     }
    // },
    // refresh:function(frm){
    before_submit:function(frm){
        let formatted_phone = '91' + cur_frm.doc.contact_mobile;
        frappe.call({
            method: 'aksum.whatsappbot_api.create_yellow_ai_user',
			args:{
				"first_name": cur_frm.doc.customer_name,
                "user_id": formatted_phone,
                "phone": formatted_phone
			}, 
            callback: function(response_data) {
                // console.log("response usr creation",response_data)
				// console.log("response status user creation", response_data.message['status'])
                // Handle the response
                if (response_data.message) {
                    frappe.call({
                        method: 'aksum.whatsappbot_api.send_quotation_whatsapp',
                        args:{
                            "customer_number": "919818872834",
                            "quotation_id": cur_frm.doc.name
                        }, 
                        callback: function(response_data) {
                            console.log("response send pdf", response_data)  
                            console.log("response send pdf", response_data.message['status'],response_data.message['status_code'])
                            // Handle the response
                            if (response_data.message) {
                                frappe.msgprint({
                                    title: __('WhatsApp Quotation'),
                                    indicator: 'green',
                                    message: __('Quotation has been sent to the Customer WhatsApp')
                                });
                                console.log("i am here",response_data.message['status'])
                            }
                        }
                    }); 
					console.log("i am here",response_data.message['status'])
				}
            }
        });
    }
})