# Sale Discount Approval

**An Odoo 18 add-on that stops quotations with high line discounts from being confirmed until a Sales Manager approves them.**

![Odoo 18.0](https://img.shields.io/badge/Odoo-18.0%20Community-714B67)
![License: LGPL-3](https://img.shields.io/badge/license-LGPL--3-blue)
![Python 3.12](https://img.shields.io/badge/python-3.12-3776AB)

---

## The problem

Salespeople can give discounts that eat into the margin, and managers often find out after the order is confirmed. There is no single record of who allowed what.

## The solution

`sale_discount_approval` adds an approval step to sales orders:

| Capability | What it does |
|---|---|
| **Automatic detection** | An order is marked **Needs Approval** when a line discount, or the discount on the whole order, is above the threshold (15% by default). Global and fixed-amount discounts count. |
| **Confirmation block** | Such an order cannot be confirmed until it is approved. |
| **Approval buttons** | **Request Approval** for the sales team, **Approve** and **Reject** for Sales Managers. |
| **Configurable threshold** | Set the limit in the Sales settings. |
| **Chatter trail** | Requests, approvals, rejections and resets are noted on the order with the highest discount. |
| **Approval log** | One read-only list of every approval and rejection across orders. |

## How it behaves

- **Above means above.** With a threshold of 15%, a 15% discount needs no approval and 16% does.
- **Approval does not survive changes.** On a quotation, changing a line's discount, unit price or product, adding a discounted line, or anything else that raises the order's discount, resets a pending or approved request.
- **Checked on the server.** The approval status can only be changed through the buttons, and confirmation is checked even when the order state is written directly.
- **After confirmation.** Only a Sales Manager can push a discount above the threshold.

## Permissions

| User | Request approval | Approve or reject | View the approval log |
|---|---|---|---|
| Sales: User (own or all documents) | Yes | No | No |
| Sales: Administrator (`sales_team.group_sale_manager`) | Yes | Yes | Yes (read only) |

## Requirements

| Requirement | Version |
|---|---|
| Odoo | 18.0 (Community) |
| Python | 3.12 |
| PostgreSQL | 16 or newer |
| Odoo modules | `sale` (install `sale_management` to get the Sales menu) |

> Tested on Odoo 18.0 Community. Other versions and the Enterprise edition have not been tested.

## Installation

1. Clone the repository somewhere your Odoo server can read it:

   ```bash
   git clone https://github.com/adityajagtap976-collab/Odoo-Discount-Approval.git
   ```

2. Add the cloned folder to `addons_path` in your Odoo configuration file:

   ```ini
   addons_path = /path/to/odoo/addons,/path/to/Odoo-Discount-Approval
   ```

3. Restart the Odoo server.
4. Activate **Developer Mode**, open **Apps**, and click **Update Apps List**.
5. Search for **Sale Discount Approval** and click **Install**.

To install from the command line instead:

```bash
./odoo-bin -c odoo.conf -d your_database -i sale_management,sale_discount_approval
```

## Configuration

Go to **Sales → Configuration → Settings → Pricing**:

1. Enable **Discounts** so that the discount column appears on order lines.
2. Set **Discount Approval Threshold** to a value from 0 to 100.

## Usage

1. A salesperson creates a quotation with a discount above the threshold.
2. They click **Request Approval**.
3. A Sales Manager opens the order and clicks **Approve** or **Reject**.
4. Once approved, the order can be confirmed. After a rejection, approval can be requested again.
5. Managers review all decisions under **Sales → Discount Approval Log**.

## Screenshots

| Confirmation blocked | Manager decision |
|---|---|
| ![Error shown when confirming an unapproved order](docs/screenshots/01-blocked-confirm.png) | ![Pending order with Approve and Reject buttons](docs/screenshots/02-manager-approval.png) |

| Approved order | Rejected order |
|---|---|
| ![Chatter trail of an approved order](docs/screenshots/03-approved-trail.png) | ![Chatter trail of a rejected order](docs/screenshots/04-rejected-trail.png) |

| Threshold setting | Approval log |
|---|---|
| ![Discount approval threshold in Sales settings](docs/screenshots/05-threshold-setting.png) | ![List of approval and rejection decisions](docs/screenshots/06-approval-log.png) |

## Module structure

```
sale_discount_approval/
├── __manifest__.py
├── __init__.py
├── models/
│   ├── models.py                  Approval status, buttons, confirmation guard
│   ├── sale_order_line.py         Reset and after-confirmation checks
│   ├── approval_log.py            Approval log model
│   └── res_config_settings.py     Threshold setting
├── security/
│   └── ir.model.access.csv        Log access rights
├── views/
│   ├── sale_order_views.xml       Form fields and buttons
│   ├── res_config_settings_views.xml
│   └── approval_log_views.xml     List, form, action and menu
└── tests/                         Automated tests
```

## Running the tests

Use a development database with the threshold left at 15%:

```bash
./odoo-bin -c odoo.conf -d your_database -u sale_discount_approval --test-enable --test-tags /sale_discount_approval --stop-after-init
```

## Known limitations

- Any negative line, such as a coupon or a return, counts as a discount.
- Lowering the unit price instead of using the discount field needs no approval.
- Changing the quantity keeps an existing approval.
- A manager's discount change on a confirmed order is not logged.
- Managers are not notified when approval is requested.
- There is one threshold for all users and products.
- The approval log is not separated by company.
- Translations are not included.

## Roadmap

- Notify managers with an activity when approval is requested.
- Restrict the approval log by company.

## License

Released under the [GNU LGPL v3](https://www.gnu.org/licenses/lgpl-3.0.html), the same license as Odoo Community.

## Author

Built by [Aditya Jagtap](https://github.com/adityajagtap976-collab). Questions and suggestions are welcome through GitHub issues.
