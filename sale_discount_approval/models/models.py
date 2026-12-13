from odoo import api, fields, models

DISCOUNT_TRESHOLD = 15.0


class SaleOrder(models.Model):
    _inherit = "sale.order"

    needs_approval = fields.Boolean(
        string="Needs Approval",
        compute="_compute_needs_approval",
    )

    @api.depends("order_line.discount")
    def _compute_needs_approval(self):
        for order in self:
            order.needs_approval = any(
                line.discount > DISCOUNT_TRESHOLD for line in order.order_line
            )
