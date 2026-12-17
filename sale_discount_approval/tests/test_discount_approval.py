from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestDiscountApproval(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.product = cls.env["product.product"].create(
            {
                "name": "Test Product",
                "list_price": 100,
            }
        )
        cls.salesperson = new_test_user(
            cls.env,
            login="test_salesperson",
            groups="base.group_user,sales_team.group_sale_salesman_all_leads",
        )
        cls.manager = new_test_user(
            cls.env,
            login="test_manager",
            groups="base.group_user,sales_team.group_sale_manager",
        )

    # ---------- helpers (not tests: the names do not start with test_) ----------

    def _make_order(self, discount):
        return self.env["sale.order"].create(
            {
                "partner_id": self.partner.id,
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1,
                            "discount": discount,
                        }
                    )
                ],
            }
        )

    def _approve(self, order):
        order.with_user(self.salesperson).action_request_approval()
        order.with_user(self.manager).action_approve()

    # ---------- Task 1: detection ----------

    def test_low_discount_does_not_need_approval(self):
        order = self._make_order(10)
        self.assertFalse(order.needs_approval)

    def test_high_discount_needs_approval(self):
        order = self._make_order(20)
        self.assertTrue(order.needs_approval)

    def test_exactly_15_does_not_need_approval(self):
        # The boundary: "above 15" means 15 itself is allowed.
        order = self._make_order(15)
        self.assertFalse(order.needs_approval)

    # ---------- Task 2: the status field ----------

    def test_duplicate_does_not_copy_approval_state(self):
        order = self._make_order(20)
        self._approve(order)
        self.assertEqual(order.approval_state, "approved")
        self.assertEqual(order.copy().approval_state, "not_required")

    # ---------- Task 3: the confirmation guard ----------

    def test_confirm_blocked_without_approval(self):
        order = self._make_order(20)
        with self.assertRaises(UserError):
            order.action_confirm()
        self.assertEqual(order.state, "draft")

    def test_confirm_works_for_low_discount(self):
        order = self._make_order(10)
        order.action_confirm()
        self.assertEqual(order.state, "sale")

    # ---------- Task 4: the buttons ----------

    def test_full_approval_flow(self):
        order = self._make_order(20)
        order.with_user(self.salesperson).action_request_approval()
        self.assertEqual(order.approval_state, "pending")
        order.with_user(self.manager).action_approve()
        self.assertEqual(order.approval_state, "approved")
        order.with_user(self.salesperson).action_confirm()
        self.assertEqual(order.state, "sale")

    def test_salesperson_cannot_approve(self):
        order = self._make_order(20)
        order.with_user(self.salesperson).action_request_approval()
        with self.assertRaises(UserError):
            order.with_user(self.salesperson).action_approve()
        self.assertEqual(order.approval_state, "pending")

    def test_salesperson_cannot_reject(self):
        order = self._make_order(20)
        order.with_user(self.salesperson).action_request_approval()
        with self.assertRaises(UserError):
            order.with_user(self.salesperson).action_reject()
        self.assertEqual(order.approval_state, "pending")

    # ---------- Task 3b: reset when the discount changes ----------

    def test_discount_change_resets_approval(self):
        order = self._make_order(20)
        self._approve(order)
        order.order_line.write({"discount": 40})
        self.assertEqual(order.approval_state, "not_required")

    def test_quantity_change_keeps_approval(self):
        order = self._make_order(20)
        self._approve(order)
        order.order_line.write({"product_uom_qty": 5})
        self.assertEqual(order.approval_state, "approved")

    def test_new_zero_discount_line_keeps_approval(self):
        order = self._make_order(20)
        self._approve(order)
        order.write(
            {
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1,
                            "discount": 0,
                        }
                    )
                ]
            }
        )
        self.assertEqual(order.approval_state, "approved")

    def test_new_discounted_line_resets_approval(self):
        order = self._make_order(20)
        self._approve(order)
        order.write(
            {
                "order_line": [
                    Command.create(
                        {
                            "product_id": self.product.id,
                            "product_uom_qty": 1,
                            "discount": 30,
                        }
                    )
                ]
            }
        )
        self.assertEqual(order.approval_state, "not_required")
