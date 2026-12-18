from odoo import _, api, fields, models
from odoo.exceptions import ValidationError


class ResConfigSettings(models.TransientModel):
    _inherit = "res.config.settings"

    discount_approval_threshold = fields.Float(
        string="Discount Approval Threshold (%)",
        config_parameter="sale_discount_approval.threshold",
        default="15.0",
    )

    @api.constrains("discount_approval_threshold")
    def _check_discount_approval_threshold(self):
        for settings in self:
            if not 0 <= settings.discount_approval_threshold <= 100:
                raise ValidationError(_("The threshold must be between 0 and 100."))
