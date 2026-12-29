from odoo import Command
from odoo.exceptions import UserError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestApprovalSecurity(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.partner = cls.env["res.partner"].create({"name": "Test Customer"})
        cls.product = cls.env["product.product"].create(
            {"name": "Test Product", "list_price": 100}
        )
        cls.salesperson = new_test_user(
            cls.env,
            login="sec_salesperson",
            groups="base.group_user,sales_team.group_sale_salesman",
        )
        cls.manager = new_test_user(
            cls.env,
            login="sec_manager",
            groups="base.group_user,sales_team.group_sale_manager",
        )

    def _make_order(self, discount, **extra):
        line = {
            "product_id": self.product.id,
            "product_uom_qty": 1,
            "discount": discount,
        }
        vals = {"partner_id": self.partner.id, "order_line": [Command.create(line)]}
        vals.update(extra)
        return self.env["sale.order"].with_user(self.salesperson).create(vals)

    def _approve(self, order):
        order.action_request_approval()
        order.with_user(self.manager).action_approve()

    def _last_note(self, order):
        return str(order.sudo().message_ids.sorted("id")[-1].body)

    def test_every_step_leaves_a_note(self):
        order = self._make_order(40)
        order.action_request_approval()
        self.assertIn("Approval requested", self._last_note(order))
        order.with_user(self.manager).action_reject()
        self.assertIn("Rejected", self._last_note(order))
        self._approve(order)
        self.assertIn("Approved", self._last_note(order))
        self.assertIn("40", self._last_note(order))

    def test_reset_leaves_a_note(self):
        order = self._make_order(40)
        self._approve(order)
        order.order_line.write({"discount": 90})
        self.assertEqual(order.approval_state, "not_required")
        self.assertIn("Approval reset", self._last_note(order))

    def test_price_change_resets_approval(self):
        order = self._make_order(40)
        self._approve(order)
        order.order_line.write({"price_unit": 1})
        self.assertEqual(order.approval_state, "not_required")

    def test_cannot_write_approval_state(self):
        order = self._make_order(40)
        with self.assertRaises(UserError):
            order.write({"approval_state": "approved"})

    def test_cannot_create_approved_through_context(self):
        model = self.env["sale.order"].with_user(self.salesperson)
        with self.assertRaises(UserError):
            model.with_context(default_approval_state="approved").create(
                {"partner_id": self.partner.id}
            )

    def test_cannot_skip_confirm_button(self):
        order = self._make_order(40)
        with self.assertRaises(UserError):
            order.write({"state": "sale"})

    def test_cannot_create_confirmed_order(self):
        with self.assertRaises(UserError):
            self._make_order(40, state="sale")

    def test_cannot_raise_discount_after_confirm(self):
        order = self._make_order(10)
        order.action_confirm()
        with self.assertRaises(UserError):
            order.order_line.write({"discount": 90})

    def test_request_works_without_email(self):
        self.salesperson.partner_id.email = False
        order = self._make_order(40)
        order.action_request_approval()
        self.assertEqual(order.approval_state, "pending")
