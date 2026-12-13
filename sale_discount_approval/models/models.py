from odoo import _, api, fields, models
from odoo.exceptions import UserError

DISCOUNT_THRESHOLD = 15.00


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
                line.discount > DISCOUNT_THRESHOLD for line in order.order_line
            )

    def action_confirm(self):
        for order in self:
            if order.needs_approval and order.approval_state != "approved":
                raise UserError(
                    _(
                        "Order %s has a line discount above %s%%. "
                        "A manager must approve it before it can be confirmed."
                    )
                    % (order.name, f"{DISCOUNT_THRESHOLD:.2f}")
                )
        return super().action_confirm()
