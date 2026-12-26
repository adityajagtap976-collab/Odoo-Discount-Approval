from odoo import _, api, fields, models
from odoo.exceptions import UserError

THRESHOLD_PARAM = "sale_discount_approval.threshold"
DEFAULT_THRESHOLD = 15.0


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

    def _get_discount_threshold(self):
        value = self.env["ir.config_parameter"].sudo().get_param(THRESHOLD_PARAM)
        return float(value) if value else DEFAULT_THRESHOLD

    @api.depends("order_line.discount")
    def _compute_needs_approval(self):
        threshold = self._get_discount_threshold()
        for order in self:
            order.needs_approval = any(
                line.discount > threshold for line in order.order_line
            )

    def _check_is_manager(self):
        if not self.env.user.has_group("sales_team.group_sale_manager"):
            raise UserError(_("Only Sales Managers can approve or reject discounts."))

    def action_request_approval(self):
        for order in self:
            if not order.needs_approval:
                raise UserError(_("Order %s does not need approval.", order.name))
            if order.approval_state not in ("not_required", "rejected"):
                raise UserError(
                    _("Order %s already has an approval request.", order.name)
                )
        self.write({"approval_state": "pending"})
        self._post_approval_note("Approval requested")

    def action_approve(self):
        self._check_is_manager()
        for order in self:
            if order.approval_state != "pending":
                raise UserError(_("Order %s is not waiting for approval.", order.name))
        self.write({"approval_state": "approved"})
        self._post_approval_note("Approved")

    def action_reject(self):
        self._check_is_manager()
        for order in self:
            if order.approval_state != "pending":
                raise UserError(_("Order %s is not waiting for approval.", order.name))
        self.write({"approval_state": "rejected"})
        self._post_approval_note("Rejected")

    def action_confirm(self):
        for order in self:
            if order.needs_approval and order.approval_state != "approved":
                raise UserError(
                    _(
                        "Order %s has a line discount above %s%%. "
                        "A manager must approve it before it can be confirmed.",
                        order.name,
                        order._get_discount_threshold(),
                    )
                )
        return super().action_confirm()

    def _post_approval_note(self, text):
        for order in self:
            order.message_post(body=text, subtype_xmlid="mail.mt_note")
