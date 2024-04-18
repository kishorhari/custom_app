frappe.ui.form.on("Journal Entry", {
    before_submit: function(frm) {
        console.log("here i am",frm.attachments.get_attachments().length)
        // // attachments for greter then or equal to 10000 of credi/debit amount is mendatory
        // if(frm.attachments.get_attachments().length === 0 && frm.doc.total_debit >= 10000 && frm.doc.total_credit >=10000) {
        //     frappe.throw("Please attach relevant document before submitting.")
        // }
    }
})