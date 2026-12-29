from odoo import _, api, models
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def write(self, vals):
        watched = [
            name for name in ("discount", "price_unit", "product_id") if name in vals
        ]
        if not watched:
            return super().write(vals)

        # Remember which lines really change, BEFORE saving.
        changed = self.browse()
        for line in self:
            for name in watched:
                old = line[name].id if name == "product_id" else line[name]
                if old != vals[name]:
                    changed |= line

        result = super().write(vals)
        changed._check_discount_after_confirm()
        changed._reset_order_approval()
        return result

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        discounted = lines.filtered("discount")
        discounted._check_discount_after_confirm()
        discounted._reset_order_approval()
        return lines

    def _check_discount_after_confirm(self):
        if self.env.su or self.env.user.has_group("sales_team.group_sale_manager"):
            return
        for line in self:
            order = line.order_id
            if (
                order.state == "sale"
                and line.discount > order._get_discount_threshold()
            ):
                raise UserError(
                    _(
                        "Order %s is confirmed. Only a Sales Manager can give this discount.",
                        order.name,
                    )
                )

    def _reset_order_approval(self):
        orders = self.order_id.filtered(
            lambda order: (
                order.state in ("draft", "sent")
                and order.approval_state in ("pending", "approved")
            )
        )
        if not orders:
            return
        orders.sudo().write({"approval_state": "not_required"})
        orders._post_approval_note(_("Approval reset because an order line changed"))
