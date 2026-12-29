from odoo import _, api, fields, models
from odoo.exceptions import UserError
from odoo.tools import float_compare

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
            ("not_required", "Not Requested"),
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

    @api.depends(
        "order_line.discount", "order_line.price_unit", "order_line.product_uom_qty"
    )
    def _compute_needs_approval(self):
        for order in self:
            order.needs_approval = order._is_above_threshold(
                order._get_highest_discount()
            )

    def _is_above_threshold(self, discount):
        threshold = self._get_discount_threshold()
        return float_compare(discount, threshold, precision_digits=2) > 0

    # ---------- guards: these run on EVERY save, not only on button clicks ----------

    @api.model_create_multi
    def create(self, vals_list):
        orders = super().create(vals_list)
        if not self.env.su:
            for order in orders:
                if order.approval_state != "not_required":
                    raise UserError(
                        _("A new order cannot start with an approval status.")
                    )
        orders.filtered(lambda o: o.state == "sale")._check_approved_for_sale()
        return orders

    def write(self, vals):
        # env.su is True only when our own server code used sudo().
        # A user or an API call cannot switch it on.
        if "approval_state" in vals and not self.env.su:
            raise UserError(
                _("Use the approval buttons to change the approval status.")
            )
        result = super().write(vals)
        if vals.get("state") == "sale":
            # An error here cancels the whole save.
            self._check_approved_for_sale()
        return result

    def _check_approved_for_sale(self):
        for order in self:
            if order.needs_approval and order.approval_state != "approved":
                raise UserError(
                    _(
                        "Order %(name)s has a discount above %(limit)s%%. "
                        "A manager must approve it before it can be confirmed.",
                        name=order.name,
                        limit=order._get_discount_threshold(),
                    )
                )

    def _check_is_manager(self):
        if not self.env.user.has_group("sales_team.group_sale_manager"):
            raise UserError(_("Only Sales Managers can approve or reject discounts."))

    # ---------- buttons ----------

    def action_request_approval(self):
        self.check_access("write")  # sudo() below skips access rules, so check first
        for order in self:
            if order.state not in ("draft", "sent"):
                raise UserError(_("Order %s is not a quotation.", order.name))
            if not order.needs_approval:
                raise UserError(_("Order %s does not need approval.", order.name))
            if order.approval_state not in ("not_required", "rejected"):
                raise UserError(
                    _("Order %s already has an approval request.", order.name)
                )
        self.sudo().write({"approval_state": "pending"})
        self._post_approval_note(_("Approval requested"))

    def action_approve(self):
        self._decide("approved", _("Approved"))

    def action_reject(self):
        self._decide("rejected", _("Rejected"))

    def _decide(self, new_state, label):
        self._check_is_manager()
        self.check_access("write")
        for order in self:
            if order.approval_state != "pending":
                raise UserError(_("Order %s is not waiting for approval.", order.name))
        self.sudo().write({"approval_state": new_state})
        self._post_approval_note(label)
        self._create_approval_log(new_state)

    def action_confirm(self):
        self._check_approved_for_sale()
        return super().action_confirm()

    def _get_highest_discount(self):
        """The bigger of: the highest Disc.% on a line, or the discount on the
        whole order, counting negative lines (Global Discount, Fixed Amount)."""
        self.ensure_one()
        highest_line = max(self.order_line.mapped("discount"), default=0.0)
        full_price = 0.0  # what the customer would pay with no discount at all
        final_price = 0.0  # what the customer really pays (before tax)
        for line in self.order_line:
            amount = line.price_unit * line.product_uom_qty
            if amount > 0:
                full_price += amount
                final_price += amount * (1 - line.discount / 100)
            else:
                final_price += amount
        if full_price > 0:
            overall = (full_price - final_price) / full_price * 100
        else:
            overall = 100.0 if final_price < 0 else 0.0
        return round(max(highest_line, overall), 2)

    def _create_approval_log(self, decision):
        # sudo(): nobody has create rights on the log, only our code writes it.
        log_model = self.env["sale.discount.approval.log"].sudo()
        for order in self:
            log_model.create(
                {
                    "order_id": order.id,
                    "user_id": self.env.uid,
                    "decision": decision,
                    "discount": order._get_highest_discount(),
                }
            )

    def _post_approval_note(self, text):
        for order in self:
            highest = order._get_highest_discount()
            order._message_log(
                body=_(
                    "%(text)s. Highest discount: %(discount)s%%",
                    text=text,
                    discount=highest,
                )
            )
