frappe.provide("aksum");
frappe.provide("aksum.utils");

function arrayRemove(arr) {
    return arr.filter(function (e) {
        return e != null;
    });
}

$.extend(aksum.utils, {
    dashboard_timeline: function (frm) {
        frappe.call({
            method: "aksum.overrides.dashboard_timeline.get_journey",
            args: {
                doctype: frm.doc.doctype,
                docname: frm.doc.name
            },
            callback: function (r) {
                if (r.message) {
                    $(".stepper-wrapper").empty();
                    let styl = `
                        <style>
                            .stepper-wrapper {
                            margin-top: auto;
                            display: flex;
                            justify-content: space-between;
                            margin-bottom: 20px;
                            }
                            .stepper-item {
                            position: relative;
                            display: flex;
                            flex-direction: column;
                            align-items: center;
                            flex: 1;
                            cursor: pointer; 
                
                            @media (max-width: 768px) {
                                font-size: 12px;
                            }
                            }
                
                            .stepper-item::before {
                            position: absolute;
                            content: "";
                            border-bottom: 2px solid #ccc;
                            width: 100%;
                            top: 65px;
                            left: -50%;
                            z-index: 0;
                            }
                
                            .stepper-item::after {
                            position: absolute;
                            content: "";
                            border-bottom: 2px solid #ccc;
                            width: 100%;
                            top: 65px;
                            left: 50%;
                            z-index: 0;
                            }
                
                            .stepper-item .step-counter {
                            position: relative;
                            z-index: 1;
                            display: flex;
                            justify-content: center;
                            align-items: center;
                            width: 40px;
                            height: 40px;
                            border-radius: 50%;
                            background: #ccc;
                            margin-bottom: 6px;
                            }
                
                            .stepper-item.active {
                            font-weight: bold;
                            }
                
                            .stepper-item.active .step-counter {
                                font-weight: bold;
                                background-color: #918a90;
                    
                            }

                            .stepper-item .step-check {
                                font-weight: bold;
                                position: relative;
                                z-index: 0;
                                display: flex;
                                justify-content: center;
                                align-items: center;
                                width: 40px;
                                height: 40px;
                                margin-bottom: 6px;
                    
                            }

                            .stepper-item .step-name {
                                text-align: center;                  
                            }
                
                            .stepper-item:first-child::before {
                            content: none;
                            }
                            .stepper-item:last-child::after {
                            content: none;
                            }
                
                        </style>`
                    let elems = `
                        <div class="stepper-wrapper">
                        <div class="stepper-item  doc-o">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Opportunity"]).length}</div>
                            <div class="step-name">Opportunity</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        <div class="stepper-item  doc-rfq">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Request for Quotation"]).length}</div>
                            <div class="step-name">RFQ</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        <div class="stepper-item doc-sq">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Supplier Quotation"]).length}</div>
                            <div class="step-name">Supplier Quotation</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        <div class="stepper-item doc-q">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Quotation"]).length}</div>
                            <div class="step-name">Sales Quotation</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        <div class="stepper-item doc-so">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Sales Order"]).length}</div>
                            <div class="step-name">Sales Order</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        <div class="stepper-item doc-po">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Purchase Order"]).length}</div>
                            <div class="step-name">Purchase Order</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        <div class="stepper-item doc-pi">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Purchase Invoice"]).length}</div>
                            <div class="step-name">Purchase Invoice</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        <div class="stepper-item doc-si">
                            <div class="step-check"></div>
                            <div class="step-counter">${arrayRemove(r.message["Sales Invoice"]).length}</div>
                            <div class="step-name">Sales Invoice</div>
                            <div class="step-subtask">
                                <div class="step-subtask-name"></div>
                                <div class="step-subtask-check"></div>
                            </div>
                        </div>
                        </div>`
                    frm.dashboard.clear_comment();
                    frm.dashboard.add_comment(styl + elems, "blue", true);

                    if (r.message["Opportunity"].length) {
                        $(".doc-o").on("click", function () {
                            frappe.route_options = { "name": ["in", r.message["Opportunity"]] };
                            frappe.set_route("List", "Opportunity", "List");
                        });
                    }

                    if (r.message["Supplier Quotation"].length) {
                        $(".doc-sq").on("click", function () {
                            frappe.route_options = { "request_for_quotation": ["in", r.message["Request for Quotation"]] };
                            frappe.set_route("List", "Supplier Quotation", "List");
                        });
                    }

                    if (r.message["Request for Quotation"].length) {
                        $(".doc-rfq").on("click", function () {
                            frappe.route_options = { "opportunity": ["in", r.message["Opportunity"]] };
                            frappe.set_route("List", "Request for Quotation", "List");
                        });
                    }

                    if (r.message["Quotation"].length) {
                        $(".doc-q").on("click", function () {
                            frappe.route_options = { "supplier_quotation": ["in", r.message["Supplier Quotation"]] };
                            frappe.set_route("List", "Quotation", "List");
                        });
                    }
                    if (r.message["Sales Order"].length) {
                        $(".doc-so").on("click", function () {
                            frappe.route_options = { "prevdoc_docname": ["in", r.message["Quotation"]] };
                            frappe.set_route("List", "Sales Order", "List");
                        });
                    }
                    if (r.message["Purchase Order"].length) {
                        $(".doc-po").on("click", function () {
                            frappe.route_options = { "name": ["in", r.message["Purchase Order"]] };
                            frappe.set_route("List", "Purchase Order", "List");
                        });
                    }
                    if (r.message["Purchase Invoice"].length) {
                        $(".doc-pi").on("click", function () {
                            frappe.route_options = { "purchase_order": ["in", r.message["Purchase Order"]] };
                            frappe.set_route("List", "Purchase Invoice", "List");
                        });
                    }
                    if (r.message["Sales Invoice"].length) {
                        $(".doc-si").on("click", function () {
                            frappe.route_options = { "custom_purchase_invoice": ["in", r.message["Purchase Invoice"]] };
                            frappe.set_route("List", "Sales Invoice", "List");
                        });
                    }

                    let dic = {
                        "Opportunity": "doc-o",
                        "Request for Quotation": "doc-rfq",
                        "Supplier Quotation": "doc-sq",
                        "Quotation": "doc-q",
                        "Sales Order": "doc-so",
                        "Purchase Order": "doc-po",
                        "Purchase Invoice": "doc-pi",
                        "Sales Invoice": "doc-si"
                    }
                    for (const [key, value] of Object.entries(dic)) {
                        // currrent active doctype
                        if (frm.doc.doctype == key) {
                            $("." + value).addClass("active");
                        }
                        if (![0, "0", null].includes($("." + value).children()[1].innerHTML)) {
                            // right tick mark
                            $("." + value).children()[0].innerHTML = `
                            <div class="step-check">
                
                            <svg version="1.0" width="70.000000pt" height="70.000000pt" viewBox="0 0 1280.000000 1185.000000"
                                preserveAspectRatio="xMidYMid meet">
                                <g transform="translate(0.000000,1185.000000) scale(0.100000,-0.100000)"
                                fill="#8bc34a" stroke="none">
                                <path d="M12525 11747 c-1052 -607 -2241 -1476 -3359 -2456 -901 -790 -1862
                                -1742 -2752 -2726 -614 -680 -1276 -1471 -1874 -2240 -208 -268 -746 -986
                                -915 -1223 -87 -122 -135 -181 -145 -178 -8 2 -769 430 -1690 950 l-1675 947
                                -38 -43 c-20 -24 -42 -50 -47 -59 -9 -16 133 -182 3754 -4381 l291 -338 40 0
                                40 0 227 453 c1121 2231 2222 4068 3471 5792 1377 1899 2936 3648 4690 5259
                                125 115 227 212 227 216 0 5 -69 103 -82 116 -2 1 -75 -39 -163 -89z"/>
                                </g>
                            </svg>
                            
                            
                            </div>
                            `
                        }

                    }
                }

            }
        });
    }
})
