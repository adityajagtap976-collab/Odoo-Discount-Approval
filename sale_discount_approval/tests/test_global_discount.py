from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestGlobalDiscount(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Test Product", "list_price": 100}
        )
        cls.env.company.sale_discount_product_id = cls.env["product.product"].create(
            {"name": "Discount", "type": "service"}
        )
        cls.salesperson = new_test_user(
            cls.env,
            login="glob_salesperson",
            groups="base.group_user,sales_team.group_sale_salesman",
        )
        cls.manager = new_test_user(
            cls.env,
            login="glob_manager",
            groups="base.group_user,sales_team.group_sale_manager",
        )

    def _make_order(self):
        line = {"product_id": self.product.id, "product_uom_qty": 1}
        return (
            self.env["sale.order"]
            .with_user(self.salesperson)
            .create(
                {"partner_id": self.partner.id, "order_line": [Command.create(line)]}
            )
        )

    def _wizard(self, order, **vals):
        vals["sale_order_id"] = order.id
        wizard = self.env["sale.order.discount"].with_user(order.env.user)
        wizard.create(vals).action_apply_discount()

    def _global(self, order, fraction):
        self._wizard(order, discount_type="so_discount", discount_percentage=fraction)

    def _approve(self, order):
        order.action_request_approval()
        order.with_user(self.manager).action_approve()

    def test_global_discount_is_blocked(self):
        order = self._make_order()
        self._global(order, 0.9)
        self.assertTrue(order.needs_approval)
        with self.assertRaises(UserError):
            order.action_confirm()

    def test_fixed_amount_is_blocked(self):
        order = self._make_order()
        self._wizard(order, discount_type="amount", discount_amount=90)
        self.assertTrue(order.needs_approval)

    def test_small_global_discount_is_allowed(self):
        order = self._make_order()
        self._global(order, 0.15)
        self.assertFalse(order.needs_approval)

    def test_line_and_global_discounts_add_up(self):
        order = self._make_order()
        order.order_line.write({"discount": 10})
        self._global(order, 0.10)  # 10% and then 10% more = 19%
        self.assertTrue(order.needs_approval)

    def test_global_discount_resets_approval(self):
        order = self._make_order()
        order.order_line.write({"discount": 20})
        self._approve(order)
        self._global(order, 0.5)
        self.assertEqual(order.approval_state, "not_required")

    def test_deleting_a_line_resets_approval(self):
        order = self._make_order()
        order.write(
            {
                "order_line": [
                    Command.create(
                        {"product_id": self.product.id, "product_uom_qty": 9}
                    )
                ]
            }
        )
        big_line = order.order_line[-1]
        self._global(order, 0.2)
        self._approve(order)
        big_line.unlink()
        self.assertEqual(order.approval_state, "not_required")

    def test_no_global_discount_after_confirm(self):
        order = self._make_order()
        order.action_confirm()
        with self.assertRaises(UserError):
            self._global(order, 0.9)
