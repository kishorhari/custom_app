Custom ERPNext App – Customer & Supplier Portal Enhancements
📌 Overview

This repository contains ERPNext customizations and API development done for extending ERPNext functionality to Customer Portal and Supplier Portal.

The custom app integrates seamlessly with ERPNext v15, providing extended features for user-specific portals, API endpoints for third-party integration, and enhanced role-based access.

🚀 Features
🔹 Customer Portal

Self-service portal for customers with direct access to:

Sales Orders, Quotations, and Invoices

Payment status & history

Delivery notes and shipment tracking

Document download (PDF invoices, statements)

Secure login with ERPNext user permissions

REST APIs for:

Fetching order status

Fetching invoice/payment details

Creating support tickets

🔹 Supplier Portal

Dedicated interface for suppliers to:

View Purchase Orders assigned

Update delivery status

Upload supporting documents (Invoices, GRNs)

Submit quotations

REST APIs for:

Purchase Order integration

GRN/ASN updates

Quotation submission

🔧 Technical Details

Framework: ERPNext v15 + Frappe Framework v15

Custom App: custom_app (this repo)

APIs: Exposed via Frappe REST API with JWT authentication

Key Doctypes Customized:

Sales Order

Purchase Order

Supplier Quotation

Sales Invoice

Deployment:

Multi-branch setup: hari_dev, staging, production

GitHub Actions for automated deployment

🔑 API Endpoints (Sample)
Customer APIs
