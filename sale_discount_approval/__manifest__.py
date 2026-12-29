{
    "name": "Sale Discount Approval",
    "version": "18.0.1.0.0",
    "summary": "Require manager approval for high line discounts",
    "author": "Aditya Jagtap",
    "license": "LGPL-3",
    "depends": ["sale"],
    "data": [
        "security/ir.model.access.csv",
        "views/sale_order_views.xml",
        "views/res_config_settings_views.xml",
        "views/approval_log_views.xml",
    ],
    "application": False,
}
