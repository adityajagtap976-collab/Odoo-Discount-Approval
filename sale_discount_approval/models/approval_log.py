from odoo import fields, models


class SaleDiscountApprovalLog(models.Model):
    _name = "sale.discount.approval.log"
    _description = "Discount Approval Log"
    _order = "date desc, id desc"
    _rec_name = "order_id"

    order_id = fields.Many2one(
        "sale.order",
        string="Order",
        required=True,
        readonly=True,
        ondelete="restrict",  # an order with history cannot be deleted
    )
    user_id = fields.Many2one(
        "res.users", string="Decided By", required=True, readonly=True
    )
    decision = fields.Selection(
        [("approved", "Approved"), ("rejected", "Rejected")],
        string="Decision",
        required=True,
        readonly=True,
    )
    discount = fields.Float(string="Highest Discount (%)", readonly=True)
    date = fields.Datetime(
        string="Date", required=True, readonly=True, default=fields.Datetime.now
    )
