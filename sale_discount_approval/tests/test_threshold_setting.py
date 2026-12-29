from odoo.fields import Command
from odoo.tests.common import TransactionCase, tagged

# Must match the key used in models.py and res_config_settings.py.
KEY = "sale_discount_approval.threshold"


@tagged("post_install", "-at_install")
class TestThresholdSetting(TransactionCase):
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

    def _set_threshold(self, value):
        self.env["ir.config_parameter"].sudo().set_param(KEY, str(value))

    def test_falls_back_to_15_when_never_set(self):
        self.env["ir.config_parameter"].sudo().search([("key", "=", KEY)]).unlink()
        self.assertFalse(self._make_order(15).needs_approval)
        self.assertTrue(self._make_order(16).needs_approval)

    def test_lowered_threshold_flags_smaller_discounts(self):
        self._set_threshold(10)
        self.assertTrue(self._make_order(12).needs_approval)

    def test_discount_equal_to_threshold_is_allowed(self):
        self._set_threshold(10)
        self.assertFalse(self._make_order(10).needs_approval)

    def test_raised_threshold_allows_bigger_discounts(self):
        self._set_threshold(30)
        self.assertFalse(self._make_order(20).needs_approval)
