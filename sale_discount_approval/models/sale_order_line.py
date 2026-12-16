from odoo import api, models


class SaleOrderLine(models.Model):
    _inherit = "sale.order.line"

    def write(self, vals):
        if "discount" not in vals:
            return super().write(vals)

        changed_lines = self.filtered(lambda line: line.discount != vals["discount"])
        result = super().write(vals)
        changed_lines._reset_order_approval()
        return result

    @api.model_create_multi
    def create(self, vals_list):
        lines = super().create(vals_list)
        lines.filtered("discount")._reset_order_approval()
        return lines

    def _reset_order_approval(self):
        orders = self.order_id.filtered(
            lambda order: (
                order.state in ("draft", "sent")
                and order.approval_state in ("pending", "approved")
            )
        )
        orders.write({"approval_state": "not_required"})
