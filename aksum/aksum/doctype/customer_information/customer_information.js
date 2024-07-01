// Copyright (c) 2024, Aksum Trademart Pvt Ltd and contributors
// For license information, please see license.txt

// frappe.ui.form.on('Customer Information', {
// 	refresh: function(frm) {
// 		frappe.call({
//             method: 'aksum.aksum.doctype.customer_information.customer_information.send_client_information',
// 			args:{
// 				"customer": cur_frm.doc.customer
// 			}, 
//             callback: function(response_data) {
// 				console.log("hari", response_data)
//                 // Handle the response
//                 if (response_data.message) {
// 					console.log("i am here",response_data.message['job_id'])
// 					let job_id = response_data.message['job_id']
// 					frm.set_value("job_id",job_id)
//                     // Process the response message

//                 }
//             }
//         });

// 	},
// 	cibil_verification:function(frm){
// 		frappe.call({
//             method: 'aksum.aksum.doctype.customer_information.customer_information.send_cibil_otp',
// 			args:{
// 				"job_id": cur_frm.doc.job_id
// 			}, 
//             callback: function(response_data) {
// 				console.log("line no 32 cibil api", response_data)
//                 // Handle the response
//                 if (response_data.message) {
// 					console.log("line no 35 cibil api",response_data.message)
					

//                 }
//             }
//         });

// 	}
// });