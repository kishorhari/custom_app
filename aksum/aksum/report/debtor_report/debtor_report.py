import frappe
from frappe.utils import flt, getdate, today, date_diff

def execute(filters=None):
    columns, data = [], []

    # Define the columns in the report
    columns = get_columns()

    # Fetch and process the data
    data = get_data(filters)

    return columns, data

def get_columns():
    return [
        {"label": "Particulars", "fieldname": "customer_name", "fieldtype": "Data", "width": 300},
        {"label": "Credit Days", "fieldname": "credit_days", "fieldtype": "Int", "width": 100},
        {"label": "Outstanding", "fieldname": "outstanding", "fieldtype": "Currency", "width": 150},
        {"label": "Not Due", "fieldname": "not_due", "fieldtype": "Currency", "width": 150},
        {"label": "0-10 Days", "fieldname": "bucket_0_10", "fieldtype": "Currency", "width": 150},
        {"label": "11-20 Days", "fieldname": "bucket_11_20", "fieldtype": "Currency", "width": 150},
        {"label": "21-30 Days", "fieldname": "bucket_21_30", "fieldtype": "Currency", "width": 150},
        {"label": "31-60 Days", "fieldname": "bucket_31_60", "fieldtype": "Currency", "width": 150},
        {"label": "61-90 Days", "fieldname": "bucket_61_90", "fieldtype": "Currency", "width": 150},
        {"label": "91-120 Days", "fieldname": "bucket_91_120", "fieldtype": "Currency", "width": 150},
        {"label": "121-180 Days", "fieldname": "bucket_121_180", "fieldtype": "Currency", "width": 150},
        {"label": "More than 180 Days", "fieldname": "bucket_180_plus", "fieldtype": "Currency", "width": 150},
    ]

def get_data(filters):
    data = []
    
    # Example logic to fetch the data (you can replace it with your logic)
    debtors = frappe.get_all(
        'Sales Invoice', 
        filters={'docstatus': 1, 'outstanding_amount': ['>', 0]},
        fields=['customer', 'due_date', 'posting_date', 'outstanding_amount']
    )

    for debtor in debtors:
        customer_name = debtor['customer']
        credit_days = date_diff(debtor['due_date'], debtor['posting_date'])
        outstanding = debtor['outstanding_amount']
        
        # Calculate the age of the debt
        age = date_diff(today(), debtor['posting_date'])

        # Categorize outstanding amounts into aging buckets
        aging_buckets = categorize_outstanding_by_age(age, outstanding)
        
        # Prepare the row
        row = {
            "customer_name": customer_name,
            "credit_days": credit_days,
            "outstanding": outstanding,
            "not_due": aging_buckets['not_due'],
            "bucket_0_10": aging_buckets['0-10'],
            "bucket_11_20": aging_buckets['11-20'],
            "bucket_21_30": aging_buckets['21-30'],
            "bucket_31_60": aging_buckets['31-60'],
            "bucket_61_90": aging_buckets['61-90'],
            "bucket_91_120": aging_buckets['91-120'],
            "bucket_121_180": aging_buckets['121-180'],
            "bucket_180_plus": aging_buckets['more_than_180']
        }

        data.append(row)

    return data

def categorize_outstanding_by_age(age, outstanding):
    buckets = {
        "not_due": 0,
        "0-10": 0,
        "11-20": 0,
        "21-30": 0,
        "31-60": 0,
        "61-90": 0,
        "91-120": 0,
        "121-180": 0,
        "more_than_180": 0
    }

    if age <= 0:
        buckets["not_due"] = outstanding
    elif age <= 10:
        buckets["0-10"] = outstanding
    elif age <= 20:
        buckets["11-20"] = outstanding
    elif age <= 30:
        buckets["21-30"] = outstanding
    elif age <= 60:
        buckets["31-60"] = outstanding
    elif age <= 90:
        buckets["61-90"] = outstanding
    elif age <= 120:
        buckets["91-120"] = outstanding
    elif age <= 180:
        buckets["121-180"] = outstanding
    else:
        buckets["more_than_180"] = outstanding
    
    return buckets
