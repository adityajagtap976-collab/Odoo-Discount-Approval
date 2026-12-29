from odoo import _, api, models
from odoo.exceptions import UserError


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    @api.model_create_multi
    def create(self, vals_list):
        order_ids = [vals["order_id"] for vals in vals_list if vals.get("order_id")]
        before = self._get_order_discounts(self.env["sale.order"].browse(order_ids))
        lines = super().create(vals_list)
        # "Discounted" means a Disc.% or a negative line.
        discounted = lines.filtered(
            lambda line: line.discount or line.price_unit * line.product_uom_qty < 0
        )
        self._check_after_change(lines.order_id, before, discounted)
        return lines

    def write(self, vals):
        watched = ("discount", "price_unit", "product_id", "product_uom_qty")
        names = [name for name in watched if name in vals]
        if not names:
            return super().write(vals)

        # Remember how things were BEFORE saving.
        orders = self.order_id
        before = self._get_order_discounts(orders)
        changed = self.browse()
        for line in self:
            for name in names:
                if name == "product_uom_qty":
                    continue  # quantity only matters if the order discount goes up
                old = line[name].id if name == "product_id" else line[name]
                if old != vals[name]:
                    changed |= line

        result = super().write(vals)
        self._check_after_change(orders, before, changed)
        return result

    def unlink(self):
        # Deleting a product line can make a negative discount line much bigger.
        orders = self.order_id
        before = self._get_order_discounts(orders)
        result = super().unlink()
        self._check_after_change(orders, before, self.browse())
        return result

    def _get_order_discounts(self, orders):
        return {order.id: order._get_highest_discount() for order in orders}

    def _check_after_change(self, orders, before, changed):
        is_manager = self.env.su or self.env.user.has_group(
            "sales_team.group_sale_manager"
        )
        to_reset = self.env["sale.order"]
        for order in orders:
            lines = changed.filtered(lambda line: line.order_id == order)
            now = order._get_highest_discount()
            went_up = now > before.get(order.id, 0.0)

            if order.state == "sale" and not is_manager:
                too_high_line = any(
                    order._is_above_threshold(line.discount) for line in lines
                )
                if too_high_line or (went_up and order._is_above_threshold(now)):
                    raise UserError(
                        _(
                            "Order %s is confirmed. Only a Sales Manager can give this discount.",
                            order.name,
                        )
                    )

            waiting_or_approved = order.approval_state in ("pending", "approved")
            if order.state in ("draft", "sent") and waiting_or_approved:
                if lines or went_up:
                    to_reset |= order

        if to_reset:
            to_reset.sudo().write({"approval_state": "not_required"})
            to_reset._post_approval_note(
                _("Approval reset because an order line changed")
            )
