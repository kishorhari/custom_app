// Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
// For license information, please see license.txt
frappe.ui.form.on('Customer Information', {
	refresh: function(frm) {
        // Add custom button "Sbmit" for submit the request
        frm.add_custom_button(__('Submit'), function() {
            frappe.call({
                method: 'aksum.aksum.doctype.customer_information.customer_information.send_client_information',
                args:{
                    "customer": cur_frm.doc.customer
                }, 
                callback: function(response_data) {
                console.log("lineno 12", response_data)
                    // Handle the response
                    if (response_data.message) {
                        console.log("i am here",response_data.message['job_id'])
                        let job_id = response_data.message['job_id']
                        frm.set_value("job_id",job_id)
                        frm.save();
                    }
                }
             });
        })
        // Custom button for check eligibility
        if (frm.doc.cibil_otp_verified == 'Y' && frm.doc.gst_otp_verified == 'Y') {
            if (!frm.custom_buttons['Check Eligibility']) {
                frm.add_custom_button(__('Check Eligibility'), function() {
                    // call check eligibility api
                    frappe.msgprint(__('Eligibility Checked'));
                    frappe.call({
                        method: 'aksum.aksum.doctype.customer_information.customer_information.eligibility_check',
                        args: {
                            job_id: frm.doc.job_id,
                            file_url: "http://localhost:8000/private/files/Iris-YesBank-06%20Wed,2024%2013-36-44%20pm.pdf",
                            gst_otp_verified: frm.doc.gst_otp_verified,
                            cibil_otp_verified: frm.doc.cibil_otp_verified,
                            referenceid_cibil: frm.doc.reference_id,
                            webhookurl: frm.doc.webhookurl
                        },
                        callback: function(r) {
                            console.log("response",r.message)
                            if (r.message.status === 'success') {
                                frappe.msgprint(__('Eligibility checked successfully'));
                                console.log(r.message.data);
                            } else {
                                frappe.msgprint(__('Eligibility check failed'));
                            }
                        },
                        error: function(r) {
                            frappe.msgprint(__('Failed to check eligibility: ') + r.message);
                        }
                    });
                })
            }
        }
	

	},
	// CIBIL OTP Generation
    cibil_otp: function(frm) {
        console.log("Initiating CIBIL verification");
        frappe.call({
            method: 'aksum.aksum.doctype.customer_information.customer_information.send_cibil_otp',
            args: {
                "job_id": frm.doc.job_id
            },
            callback: function(response_data) {
                console.log("CIBIL API response:", response_data);
                
                if (response_data.message['referenceId']) {
                    console.log("CIBIL API response message:", response_data.message);
                    frappe.msgprint({
                        title: __('CIBIL Verification'),
                        message: __('OTP sent successfully'),
                        indicator: 'green'
                    });
                    frm.set_value("reference_id",response_data.message['referenceId'])
                    frm.save();
                } else {
                    console.log("CIBIL API response has no message");
                    frappe.msgprint({
                        title: __('CIBIL Verification'),
                        message: __('Failed to send OTP. Please try again.'),
                        indicator: 'red'
                    });
                }
            },
            error: function(error) {
                console.log("CIBIL API call error:", error);
                frappe.msgprint({
                    title: __('CIBIL Verification'),
                    message: __('Failed to send OTP. Please check the logs for more details.'),
                    indicator: 'red'
                });
            }
        });
    },
	// Verify CIBIL OTP
	verify_cibil:function(frm){
		frappe.call({
            method: 'aksum.aksum.doctype.customer_information.customer_information.verify_cibil_otp',
			args:{
				"job_id": cur_frm.doc.job_id,
				"otp":cur_frm.doc.enter_otp_for_cibil,
                "reference_id": cur_frm.doc.reference_id
			}, 
            callback: function(response_data) {
				console.log("line no 32 cibil api", response_data)
                // Handle the response
                if (response_data.message['referenceId']) {
                    frappe.msgprint({
                        title: __('CIBIL OTP Verification'),
                        message: __('CIBIL OTP verify successfully'),
                        indicator: 'green'
                    });
                frm.set_value("cibil_otp_verified","Y")
                frm.save()
                } else {
                    console.log("CIBIL API response has no message");
                    frappe.msgprint({
                        title: __('CIBIL OTP Verification'),
                        message: __('Failed to Verify CIBIL OTP. Please try again.'),
                        indicator: 'red'
                    });
                }
            }
        });
	},	
    // GSTMulti OTP Generation
	gst_multi_otp:function(frm){
		console.log("here i am",cur_frm.doc.gst_user_name)
		frappe.call({
            method: 'aksum.aksum.doctype.customer_information.customer_information.send_gst_otp_multi',
			args:{
				"job_id": cur_frm.doc.job_id,
                "gst_user_name": cur_frm.doc.gst_user_name
			},
            callback: function(response_data) {
                console.log("GST API response:", response_data);
                
                if (response_data.message) {
                    console.log("GST API response message:", response_data.message);
                    frappe.msgprint({
                        title: __('GSTMulti OTP Generate'),
                        message: __('OTP sent successfully'),
                        indicator: 'green'
                    });

                } else {
                    console.log("GST API response has no message");
                    frappe.msgprint({
                        title: __('GSTMulti OTP Generate'),
                        message: __('Failed to send OTP. Please try again.'),
                        indicator: 'red'
                    });
                }
            },
            error: function(error) {
                console.log("GST API call error:", error);
                frappe.msgprint({
                    title: __('GSTMulti OTP Generate'),
                    message: __('Failed to send OTP. Please check the logs for more details.'),
                    indicator: 'red'
                });
            }
        });
	},

    // GSTMulti OTP Verification
	verify_otp:function(frm){
		console.log("here i am",cur_frm.doc.gst_user_name)
		frappe.call({
            method: 'aksum.aksum.doctype.customer_information.customer_information.verify_gst_otp_multi',
			args:{
				"gstin":cur_frm.doc.gst_no,
                "job_id": cur_frm.doc.job_id,
                "otp":cur_frm.doc.enter_otp
			},
            callback: function(response_data) {
                console.log("GST API response:", response_data);
                
                if (response_data.message) {
                    console.log("GST API response message:", response_data.message);
                    frappe.msgprint({
                        title: __('GSTMulti OTP Generate'),
                        message: __('OTP sent successfully'),
                        indicator: 'green'
                    });
                frm.set_value("gst_otpm_verified","Y")     
                } else {
                    console.log("GST API response has no message");
                    frappe.msgprint({
                        title: __('GSTMulti OTP Generate'),
                        message: __('Failed to send OTP. Please try again.'),
                        indicator: 'red'
                    });
                }
            },
            error: function(error) {
                console.log("GST API call error:", error);
                frappe.msgprint({
                    title: __('GSTMulti OTP Generate'),
                    message: __('Failed to send OTP. Please check the logs for more details.'),
                    indicator: 'red'
                });
            }
        });
	},
	// GST OTP Generation
	gst_otp:function(frm){
		console.log("here i am")
		frappe.call({
            method: 'aksum.aksum.doctype.customer_information.customer_information.send_gst_otp',
			args:{
				"job_id": cur_frm.doc.job_id,
                "gst_user_name": cur_frm.doc.gst_user_name
			},
            callback: function(response_data) {
                console.log("GST API response:", response_data);
                
                if (response_data.message) {
                    console.log("GST API response message:", response_data.message);
                    frappe.msgprint({
                        title: __('GST Verification'),
                        message: __('OTP sent successfully'),
                        indicator: 'green'
                    });

                } else {
                    console.log("GST API response has no message");
                    frappe.msgprint({
                        title: __('GST Verification'),
                        message: __('Failed to send OTP. Please try again.'),
                        indicator: 'red'
                    });
                }
            },
            error: function(error) {
                console.log("GST API call error:", error);
                frappe.msgprint({
                    title: __('GST Verification'),
                    message: __('Failed to send OTP. Please check the logs for more details.'),
                    indicator: 'red'
                });
            }
        });
	},
    // Verify GST OTP
    verify:function(frm){
        frappe.call({
            method: 'aksum.aksum.doctype.customer_information.customer_information.verify_gst_otp',
            args:{
                "gstin":cur_frm.doc.gst_no,
                "job_id": cur_frm.doc.job_id,
                "otp":cur_frm.doc.enter_otp_for_gst
            }, 
            callback: function(response_data) {
                console.log("insidegstverify", response_data)

                // Handle the response
                if (response_data.message['responseCode'] == "SAC041") {
                    frm.set_value("gst_otp_verified","Y")
                    frm.save()
                    frappe.msgprint({
                        title: __('GST OTP Verification'),
                        message: __('GST OTP verify successfully'),
                        indicator: 'green'
                    });
                // frm.set_value("gst_otp_verified","Yes")
                } else {
                    console.log("GST API response has no message");
                    frappe.msgprint({
                        title: __('GST OTP Verification'),
                        message: __('Failed to Verify GST OTP. Please try again.'),
                        indicator: 'red'
                    });
                }
            }
        });
    }
});