from odoo import api, fields, models

DISCOUNT_TRESHOLD = 15.0


class SaleOrder(models.Model):
    _inherit = "sale.order"

    needs_approval = fields.Boolean(
        string="Needs Approval",
        compute="_compute_needs_approval",
    )
    approval_state = fields.Selection(
        selection=[
            ("not_required", "Not Required"),
            ("pending", "Pending"),
            ("approved", "Approved"),
            ("rejected", "Rejected"),
        ],
        string="Approval Status",
        default="not_required",
        required=True,
        copy=False,
        readonly=True,
    )

    @api.depends("order_line.discount")
    def _compute_needs_approval(self):
        for order in self:
            order.needs_approval = any(
                line.discount > DISCOUNT_TRESHOLD for line in order.order_line
            )
