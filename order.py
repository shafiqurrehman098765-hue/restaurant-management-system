"""order.py - Classes for creating, storing and managing orders.

OrderItem    : one line of an order (food item + quantity).
Order        : one customer order with its items and bill totals.
OrderManager : the list of all orders, with CSV saving and loading.

Orders are saved in two CSV files:
    orders.csv       - one row per order (customer, date, status,
                       totals)
    order_items.csv  - one row per food item in an order
"""

import csv
from datetime import datetime

from utils import ensure_folder_exists, format_money


class OrderItem:
    """One food item (with quantity) inside an order.

    The name and price are copied from the menu, so old orders stay
    correct even if the menu changes later.
    """

    def __init__(self, item_id, name, price, quantity):
        self.item_id = item_id
        self.name = name
        self.price = price
        self.quantity = quantity

    def get_line_total(self):
        """Price multiplied by quantity."""
        return round(self.price * self.quantity, 2)

    def increase_quantity(self, amount):
        """Add more of the same item."""
        if amount <= 0:
            raise ValueError("Quantity must be greater than zero.")
        self.quantity += amount

    def to_row(self):
        """Return the item as a list for writing to a CSV file."""
        return [self.item_id, self.name, f"{self.price:.2f}", self.quantity]

    @classmethod
    def from_row(cls, row):
        """Create an OrderItem from [item_id, name, price, quantity]."""
        item_id = int(row[0])
        name = row[1]
        price = float(row[2])
        quantity = int(row[3])
        if quantity <= 0 or price < 0:
            raise ValueError("Invalid order item data.")
        return cls(item_id, name, price, quantity)

    def __str__(self):
        return (
            f"{self.item_id:>3}. {self.name[:24]:<24} x{self.quantity:<3}"
            f"{format_money(self.get_line_total()):>9}"
        )


class Order:
    """A customer order."""

    VALID_STATUSES = ["Pending", "Completed", "Cancelled"]

    def __init__(
        self,
        order_id,
        customer_id,
        customer_name,
        order_date=None,
        status="Pending",
    ):
        self.order_id = order_id
        self.customer_id = customer_id
        self.customer_name = customer_name
        self.order_date = order_date or datetime.now().strftime(
            "%Y-%m-%d %H:%M"
        )
        self.status = status
        self.items = []
        # Bill totals (filled in by BillCalculator)
        self.subtotal = 0.0
        self.discount_percent = 0.0
        self.discount_amount = 0.0
        self.tax_amount = 0.0
        self.total = 0.0

    def add_item(self, menu_item, quantity):
        """Add a menu item (or add to its quantity if present)."""
        if quantity <= 0:
            raise ValueError("Quantity must be greater than zero.")

        for order_item in self.items:
            if order_item.item_id == menu_item.item_id:
                order_item.increase_quantity(quantity)
                return
        self.items.append(
            OrderItem(
                menu_item.item_id, menu_item.name, menu_item.price, quantity
            )
        )

    def remove_item(self, item_id):
        """Remove an item from the order. Returns True if removed."""
        for order_item in self.items:
            if order_item.item_id == item_id:
                self.items.remove(order_item)
                return True
        return False

    def get_subtotal(self):
        """Total price of all items before discount and tax."""
        subtotal = 0.0
        for order_item in self.items:
            subtotal += order_item.get_line_total()
        return round(subtotal, 2)

    def is_empty(self):
        """True if no items have been added yet."""
        return len(self.items) == 0

    def update_status(self, new_status):
        """Change the status. Only Pending orders can be changed."""
        if new_status not in self.VALID_STATUSES:
            raise ValueError(
                f"Status must be one of: {', '.join(self.VALID_STATUSES)}."
            )
        if self.status != "Pending":
            raise ValueError(
                f"This order is already {self.status} and cannot be changed."
            )
        self.status = new_status

    def to_row(self):
        """Return the order (without items) as a CSV row."""
        return [
            self.order_id,
            self.customer_id,
            self.customer_name,
            self.order_date,
            self.status,
            f"{self.subtotal:.2f}",
            f"{self.discount_percent:.0f}",
            f"{self.discount_amount:.2f}",
            f"{self.tax_amount:.2f}",
            f"{self.total:.2f}",
        ]

    @classmethod
    def from_row(cls, row):
        """Create an Order from a CSV row.

        Raises ValueError/IndexError if the row is bad.
        """
        if row[4] not in cls.VALID_STATUSES:
            raise ValueError("Invalid order status.")
        order = cls(int(row[0]), int(row[1]), row[2], row[3], row[4])
        order.subtotal = float(row[5])
        order.discount_percent = float(row[6])
        order.discount_amount = float(row[7])
        order.tax_amount = float(row[8])
        order.total = float(row[9])
        return order

    def get_summary_line(self):
        """One line describing the order, used in order lists."""
        return (
            f"{self.order_id:<6}{self.order_date:<18}"
            f"{self.customer_name[:18]:<20}"
            f"{format_money(self.total):>10}  {self.status}"
        )


class OrderManager:
    """Stores all orders and saves them to CSV files."""

    ORDER_HEADER = [
        "order_id",
        "customer_id",
        "customer_name",
        "order_date",
        "status",
        "subtotal",
        "discount_percent",
        "discount_amount",
        "tax_amount",
        "total",
    ]
    ITEM_HEADER = ["order_id", "item_id", "item_name", "price", "quantity"]

    def __init__(self, orders_file, items_file):
        self.orders_file = orders_file
        self.items_file = items_file
        self.orders = []

    def load_from_file(self):
        """Read all orders and their items from the CSV files.

        Returns True if the orders file was read, or False if missing.
        """
        self.orders = []
        orders_by_id = {}

        # Step 1: read the orders
        try:
            with open(self.orders_file, newline="", encoding="utf-8") as file:
                reader = csv.reader(file)
                next(reader, None)  # skip the header row
                for line_number, row in enumerate(reader, start=2):
                    if not row:
                        continue
                    try:
                        order = Order.from_row(row)
                        self.orders.append(order)
                        orders_by_id[order.order_id] = order
                    except (ValueError, IndexError):
                        print(
                            f"Warning: skipped invalid row {line_number} "
                            "in the orders file."
                        )
        except FileNotFoundError:
            return False
        except (OSError, csv.Error) as error:
            print(f"Warning: could not read the orders file ({error}).")
            return False

        # Step 2: read the items and attach them to their orders
        try:
            with open(self.items_file, newline="", encoding="utf-8") as file:
                reader = csv.reader(file)
                next(reader, None)
                for line_number, row in enumerate(reader, start=2):
                    if not row:
                        continue
                    try:
                        order_id = int(row[0])
                        order_item = OrderItem.from_row(row[1:])
                    except (ValueError, IndexError):
                        print(
                            f"Warning: skipped invalid row {line_number} "
                            "in the order items file."
                        )
                        continue
                    if order_id in orders_by_id:
                        orders_by_id[order_id].items.append(order_item)
        except FileNotFoundError:
            print(
                "Warning: the order items file was not found. "
                "Orders will show no items."
            )
        except (OSError, csv.Error) as error:
            print(f"Warning: could not read the order items file ({error}).")

        return True

    def save_to_file(self):
        """Save orders and items to CSV. Returns True if saved."""
        try:
            ensure_folder_exists(self.orders_file)
            ensure_folder_exists(self.items_file)

            with open(
                self.orders_file, "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.writer(file)
                writer.writerow(self.ORDER_HEADER)
                for order in self.orders:
                    writer.writerow(order.to_row())

            with open(
                self.items_file, "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.writer(file)
                writer.writerow(self.ITEM_HEADER)
                for order in self.orders:
                    for order_item in order.items:
                        writer.writerow([order.order_id] + order_item.to_row())
            return True
        except OSError as error:
            print(f"Error: could not save the order files ({error}).")
            return False

    def get_next_id(self):
        """Return the next free order ID."""
        highest_id = 0
        for order in self.orders:
            if order.order_id > highest_id:
                highest_id = order.order_id
        return highest_id + 1

    def create_order(self, customer):
        """Start a new, empty order for a customer (not saved yet)."""
        return Order(self.get_next_id(), customer.customer_id, customer.name)

    def add_order(self, order):
        """Store a finished order and save it to the CSV files."""
        self.orders.append(order)
        self.save_to_file()

    def find_order(self, order_id):
        """Return the order with this ID, or None if not found."""
        for order in self.orders:
            if order.order_id == order_id:
                return order
        return None

    def get_orders_for_customer(self, customer_id):
        """Return all orders made by one customer."""
        matching_orders = []
        for order in self.orders:
            if order.customer_id == customer_id:
                matching_orders.append(order)
        return matching_orders

    def change_order_status(self, order_id, new_status):
        """Change an order's status and save.

        Returns the order, or None if it is not found.

        Raises ValueError if the order cannot be changed.
        """
        order = self.find_order(order_id)
        if order is None:
            return None
        order.update_status(new_status)
        self.save_to_file()
        return order

    def display_orders(self, orders=None):
        """Print a table of orders (all orders if no list is given)."""
        if orders is None:
            orders = self.orders

        if not orders:
            print("No orders found.")
            return

        print(f"{'ID':<6}{'Date':<18}{'Customer':<20}{'Total':>10}  Status")
        print("-" * 64)
        for order in orders:
            print(order.get_summary_line())
