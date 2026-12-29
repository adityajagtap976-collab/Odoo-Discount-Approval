from odoo import Command
from odoo.exceptions import AccessError, UserError
from odoo.tests import TransactionCase, tagged
from odoo.tests.common import new_test_user


@tagged("post_install", "-at_install")
class TestApprovalLog(TransactionCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        partner = cls.env["res.partner"].create({"name": "Test Customer"})
        product = cls.env["product.product"].create(
            {"name": "Test Product", "list_price": 100}
        )
        cls.salesperson = new_test_user(
            cls.env,
            login="log_salesperson",
            groups="base.group_user,sales_team.group_sale_salesman",
        )
        cls.manager = new_test_user(
            cls.env,
            login="log_manager",
            groups="base.group_user,sales_team.group_sale_manager",
        )
        line = {"product_id": product.id, "product_uom_qty": 1, "discount": 40}
        cls.order = (
            cls.env["sale.order"]
            .with_user(cls.salesperson)
            .create({"partner_id": partner.id, "order_line": [Command.create(line)]})
        )

    def _logs(self):
        return (
            self.env["sale.discount.approval.log"]
            .with_user(self.manager)
            .search([("order_id", "=", self.order.id)], order="id")
        )

    def test_each_decision_creates_one_log(self):
        self.order.action_request_approval()
        self.assertFalse(self._logs())  # a request is not a decision
        self.order.with_user(self.manager).action_reject()
        self.order.action_request_approval()
        self.order.with_user(self.manager).action_approve()
        logs = self._logs()
        self.assertEqual(logs.mapped("decision"), ["rejected", "approved"])
        self.assertEqual(logs.user_id, self.manager)
        self.assertEqual(logs.mapped("discount"), [40, 40])

    def test_failed_approval_creates_no_log(self):
        self.order.action_request_approval()
        with self.assertRaises(UserError):
            self.order.action_approve()
        self.assertFalse(self._logs())

    def test_manager_cannot_create_change_or_delete(self):
        self.order.action_request_approval()
        self.order.with_user(self.manager).action_approve()
        log = self._logs()
        with self.assertRaises(AccessError):
            log.write({"decision": "rejected"})
        with self.assertRaises(AccessError):
            log.unlink()
        with self.assertRaises(AccessError):
            log.create(
                {
                    "order_id": self.order.id,
                    "user_id": self.manager.id,
                    "decision": "approved",
                }
            )

    def test_salesperson_cannot_read(self):
        with self.assertRaises(AccessError):
            self.env["sale.discount.approval.log"].with_user(self.salesperson).search(
                []
            )
