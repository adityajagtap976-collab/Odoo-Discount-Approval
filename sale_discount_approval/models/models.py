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

    def _check_is_manager(self):
        if not self.env.user.has_group("sales_team.group_sale_manager"):
            raise UserError(_("Only Sales Manager can approve or reject discounts."))

    def action_request_approval(self):
        for order in self:
            if not order.needs_approval:
                raise UserError(_("Order %s does not need approval.", order.name))
            if order.approval_state not in ("not_required", "rejected"):
                raise UserError(
                    _("Order %s already has an approval request.", order.name)
                )
            self.write({"approval_state": "pending"})

    def action_approve(self):
        self._check_is_manager()
        for order in self:
            if order.approval_state != "pending":
                raise UserError(_("Order %s is not waiting for approval.", order.name))
            self.write({"approval_state": "approved"})

    def action_reject(self):
        self._check_is_manager()
        for order in self:
            if order.approval_state != "pending":
                raise UserError(_("Order %s is not waiting for approval.", order.name))
            self.write({"approval_state": "rejected"})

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
