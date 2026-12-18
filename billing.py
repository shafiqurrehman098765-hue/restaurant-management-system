"""billing.py - Bill calculation and discounts.

BillCalculator works out the subtotal, discount, tax and final total of
an order, and prints a nicely formatted bill.
"""

from utils import format_money


class BillCalculator:
    """Calculates restaurant bills and applies discounts."""

    TAX_RATE = 0.10  # 10% tax on the discounted amount
    LOYALTY_DISCOUNT_PERCENT = 5  # automatic discount for loyal customers
    DISCOUNT_CODES = {
        "WELCOME5": 5,
        "STUDENT10": 10,
        "VIP20": 20,
    }
    BILL_WIDTH = 46

    def is_valid_code(self, code):
        """Check if a discount code exists."""
        return code.strip().upper() in self.DISCOUNT_CODES

    def get_discount_percent(self, code, customer):
        """Return the best discount percent for a code and customer.

        A loyal customer gets an automatic discount, and a valid code
        gives its own discount. The customer receives whichever is
        higher.
        """
        code_percent = self.DISCOUNT_CODES.get(code.strip().upper(), 0)

        if customer is not None and customer.is_loyal_customer():
            loyalty_percent = self.LOYALTY_DISCOUNT_PERCENT
        else:
            loyalty_percent = 0

        return max(code_percent, loyalty_percent)

    def calculate_discount(self, subtotal, discount_percent):
        """Money taken off the subtotal."""
        return round(subtotal * discount_percent / 100, 2)

    def calculate_tax(self, amount_after_discount):
        """Tax on the amount after the discount."""
        return round(amount_after_discount * self.TAX_RATE, 2)

    def calculate_total(self, amount_after_discount, tax_amount):
        """Final amount the customer pays."""
        return round(amount_after_discount + tax_amount, 2)

    def apply_to_order(self, order, discount_percent):
        """Calculate every bill figure and store it in the order."""
        order.subtotal = order.get_subtotal()
        order.discount_percent = discount_percent
        order.discount_amount = self.calculate_discount(
            order.subtotal, discount_percent
        )

        amount_after_discount = order.subtotal - order.discount_amount
        order.tax_amount = self.calculate_tax(amount_after_discount)
        order.total = self.calculate_total(
            amount_after_discount, order.tax_amount
        )

    def generate_bill_text(self, order):
        """Return the full bill as text, ready to print."""
        width = self.BILL_WIDTH
        lines = [
            "=" * width,
            "RESTAURANT BILL".center(width),
            "=" * width,
            f"Order ID : {order.order_id}",
            f"Date     : {order.order_date}",
            f"Customer : {order.customer_name} (ID {order.customer_id})",
            f"Status   : {order.status}",
            "-" * width,
            f"{'Item':<22}{'Qty':>4}{'Price':>9}{'Total':>11}",
            "-" * width,
        ]

        for order_item in order.items:
            lines.append(
                f"{order_item.name[:21]:<22}{order_item.quantity:>4}"
                f"{format_money(order_item.price):>9}"
                f"{format_money(order_item.get_line_total()):>11}"
            )

        lines.append("-" * width)
        lines.append(f"{'Subtotal:':<35}{format_money(order.subtotal):>11}")
        if order.discount_percent > 0:
            label = f"Discount ({order.discount_percent:.0f}%):"
            lines.append(
                f"{label:<35}{'-' + format_money(order.discount_amount):>11}"
            )
        tax_label = f"Tax ({self.TAX_RATE * 100:.0f}%):"
        lines.append(f"{tax_label:<35}{format_money(order.tax_amount):>11}")
        lines.append("=" * width)
        lines.append(f"{'TOTAL TO PAY:':<35}{format_money(order.total):>11}")
        lines.append("=" * width)

        return "\n".join(lines)
