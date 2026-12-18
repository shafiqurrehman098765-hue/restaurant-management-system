"""main.py - Run this file to start the Restaurant Management System.

    python main.py

RestaurantApp connects all the other modules (menu, customer, order,
billing) and provides the interactive terminal menus.
"""

import os

import utils
from billing import BillCalculator
from customer import CustomerManager
from menu import Menu
from order import OrderManager


class RestaurantApp:
    """The terminal application."""

    def __init__(self, data_folder=None):
        if data_folder is None:
            data_folder = os.path.join(
                os.path.dirname(os.path.abspath(__file__)), "data"
            )

        self.menu = Menu(os.path.join(data_folder, "menu.csv"))
        self.customers = CustomerManager(
            os.path.join(data_folder, "customers.csv")
        )
        self.orders = OrderManager(
            os.path.join(data_folder, "orders.csv"),
            os.path.join(data_folder, "order_items.csv"),
        )
        self.billing = BillCalculator()

    # ------------------------------------------------------------------
    # Start-up and main menu
    # ------------------------------------------------------------------
    def load_all_data(self):
        """Load the CSV files, with a message for missing ones."""
        if not self.menu.load_from_file():
            print(
                "Menu file not found. Loading a sample menu "
                "(it will be saved as a new file)."
            )
            self.menu.load_sample_items()
            self.menu.save_to_file()

        if not self.customers.load_from_file():
            print("Customer file not found. Starting with no customers.")

        if not self.orders.load_from_file():
            print("Orders file not found. Starting with no orders.")

    def show_main_menu(self):
        """Print the main menu."""
        utils.print_header("RESTAURANT MANAGEMENT SYSTEM")
        print("1. Food menu management")
        print("2. Customer management")
        print("3. Order management")
        print("4. Exit")

    def run(self):
        """Main program loop."""
        self.load_all_data()

        running = True
        while running:
            self.show_main_menu()
            choice = utils.get_integer("Enter your choice (1-4): ", 1, 4)

            if choice == 1:
                self.menu_management()
            elif choice == 2:
                self.customer_management()
            elif choice == 3:
                self.order_management()
            else:
                print("\nAll data has been saved. Goodbye!")
                running = False

    # ------------------------------------------------------------------
    # Food menu management
    # ------------------------------------------------------------------
    def menu_management(self):
        """Sub-menu for the food menu."""
        back = False
        while not back:
            utils.print_header("FOOD MENU MANAGEMENT")
            print("1. View menu")
            print("2. Add food item")
            print("3. Update food item")
            print("4. Remove food item")
            print("5. Back to main menu")
            choice = utils.get_integer("Enter your choice (1-5): ", 1, 5)

            if choice == 1:
                self.menu.display_menu()
            elif choice == 2:
                self.add_menu_item()
            elif choice == 3:
                self.update_menu_item()
            elif choice == 4:
                self.remove_menu_item()
            else:
                back = True

    def add_menu_item(self):
        """Ask for the details of a new food item and add it."""
        name = utils.get_non_empty_text("Item name: ")
        price = utils.get_positive_number("Price: ")
        category = utils.get_non_empty_text(
            "Category (e.g. Starter, Main, Dessert, Drink): "
        )

        try:
            new_item = self.menu.add_item(name, price, category)
            print(f"Added: {new_item}")
        except ValueError as error:
            print(f"Could not add item: {error}")

    def update_menu_item(self):
        """Change the name, price or category of an existing item."""
        self.menu.display_menu()
        item_id = utils.get_integer("\nEnter the ID of the item to update: ")
        item = self.menu.find_item(item_id)
        if item is None:
            print("No item with that ID.")
            return

        print(f"Updating: {item}")
        print("Press Enter to keep the current value.")
        new_name = input(f"New name [{item.name}]: ").strip()
        new_price = utils.get_positive_number(
            f"New price [{item.price:.2f}]: ", allow_blank=True
        )
        new_category = input(f"New category [{item.category}]: ").strip()

        try:
            self.menu.update_item(item_id, new_name, new_price, new_category)
            print("Item updated.")
        except ValueError as error:
            print(f"Could not update item: {error}")

    def remove_menu_item(self):
        """Remove a menu item after asking for confirmation."""
        self.menu.display_menu()
        item_id = utils.get_integer("\nEnter the ID of the item to remove: ")
        item = self.menu.find_item(item_id)
        if item is None:
            print("No item with that ID.")
            return

        if utils.get_yes_no(f"Really remove '{item.name}'?"):
            self.menu.remove_item(item_id)
            print("Item removed.")
        else:
            print("Nothing was removed.")

    # ------------------------------------------------------------------
    # Customer management
    # ------------------------------------------------------------------
    def customer_management(self):
        """Sub-menu for customers."""
        back = False
        while not back:
            utils.print_header("CUSTOMER MANAGEMENT")
            print("1. Register new customer")
            print("2. View all customers")
            print("3. Search customers")
            print("4. Update customer")
            print("5. Remove customer")
            print("6. View a customer's previous orders")
            print("7. Back to main menu")
            choice = utils.get_integer("Enter your choice (1-7): ", 1, 7)

            if choice == 1:
                self.register_customer()
            elif choice == 2:
                self.customers.display_customers()
            elif choice == 3:
                self.search_customers()
            elif choice == 4:
                self.update_customer()
            elif choice == 5:
                self.remove_customer()
            elif choice == 6:
                self.show_customer_orders()
            else:
                back = True

    def register_customer(self):
        """Register a customer. Returns the Customer or None."""
        name = utils.get_non_empty_text("Customer name: ")
        phone = utils.get_validated_text(
            "Phone number: ",
            utils.is_valid_phone,
            "Invalid phone number. Use 7-15 digits (spaces, '-' and "
            "a leading '+' are allowed).",
        )
        email = utils.get_validated_text(
            "Email (optional, press Enter to skip): ",
            utils.is_valid_email,
            "Invalid email address. Example: name@example.com",
            allow_blank=True,
        )

        try:
            customer = self.customers.register_customer(name, phone, email)
            print(f"Customer registered with ID {customer.customer_id}.")
            return customer
        except ValueError as error:
            print(f"Could not register customer: {error}")
            return None

    def search_customers(self):
        """Search customers by name or phone number."""
        search_text = utils.get_non_empty_text(
            "Enter part of a name or phone number: "
        )
        matches = self.customers.search_customers(search_text)
        self.customers.display_customers(matches)

    def update_customer(self):
        """Change a customer's name, phone or email."""
        self.customers.display_customers()
        if not self.customers.customers:
            return

        customer_id = utils.get_integer(
            "\nEnter the ID of the customer to update: "
        )
        customer = self.customers.find_customer(customer_id)
        if customer is None:
            print("No customer with that ID.")
            return

        print("Press Enter to keep the current value.")
        new_name = input(f"New name [{customer.name}]: ").strip()
        new_phone = utils.get_validated_text(
            f"New phone [{customer.phone}]: ",
            utils.is_valid_phone,
            "Invalid phone number. Use 7-15 digits.",
            allow_blank=True,
        )
        new_email = utils.get_validated_text(
            f"New email [{customer.email or 'none'}]: ",
            utils.is_valid_email,
            "Invalid email address. Example: name@example.com",
            allow_blank=True,
        )

        try:
            self.customers.update_customer(
                customer_id, new_name, new_phone, new_email
            )
            print("Customer updated.")
        except ValueError as error:
            print(f"Could not update customer: {error}")

    def remove_customer(self):
        """Remove a customer after asking for confirmation."""
        self.customers.display_customers()
        if not self.customers.customers:
            return

        customer_id = utils.get_integer(
            "\nEnter the ID of the customer to remove: "
        )
        customer = self.customers.find_customer(customer_id)
        if customer is None:
            print("No customer with that ID.")
            return

        if utils.get_yes_no(
            f"Really remove '{customer.name}'? (their old orders are kept)"
        ):
            self.customers.remove_customer(customer_id)
            print("Customer removed.")
        else:
            print("Nothing was removed.")

    def show_customer_orders(self):
        """Show all previous orders of one customer."""
        customer_id = utils.get_integer("Enter the customer ID: ")
        customer = self.customers.find_customer(customer_id)
        if customer is None:
            print("No customer with that ID.")
            return

        print(f"\nOrders for {customer.name}:")
        self.orders.display_orders(
            self.orders.get_orders_for_customer(customer_id)
        )

    # ------------------------------------------------------------------
    # Order management
    # ------------------------------------------------------------------
    def order_management(self):
        """Sub-menu for orders."""
        back = False
        while not back:
            utils.print_header("ORDER MANAGEMENT")
            print("1. Create new order")
            print("2. View all previous orders")
            print("3. View order details / bill")
            print("4. Mark order as paid (completed)")
            print("5. Cancel order")
            print("6. Back to main menu")
            choice = utils.get_integer("Enter your choice (1-6): ", 1, 6)

            if choice == 1:
                self.create_new_order()
            elif choice == 2:
                self.orders.display_orders()
            elif choice == 3:
                self.show_order_details()
            elif choice == 4:
                self.complete_order()
            elif choice == 5:
                self.cancel_order()
            else:
                back = True

    def select_customer(self):
        """Let the user pick a customer. Returns None if cancelled."""
        if not self.customers.customers:
            print("No customers are registered yet.")
            if utils.get_yes_no("Register a customer now?"):
                return self.register_customer()
            return None

        self.customers.display_customers()
        while True:
            customer_id = utils.get_integer(
                "\nEnter customer ID (0 to cancel): ", 0
            )
            if customer_id == 0:
                return None
            customer = self.customers.find_customer(customer_id)
            if customer is not None:
                return customer
            print("No customer with that ID. Try again.")

    def create_new_order(self):
        """Create an order: customer, items, discount, then the bill."""
        utils.print_header("CREATE NEW ORDER")

        if not self.menu.items:
            print("The menu is empty. Add food items first.")
            return

        customer = self.select_customer()
        if customer is None:
            print("Order cancelled.")
            return

        order = self.orders.create_order(customer)
        if not self.build_order(order):
            print("Order cancelled.")
            return

        code = input("Discount code (press Enter to skip): ").strip()
        if code and not self.billing.is_valid_code(code):
            print("That discount code is not valid. No code discount applied.")
            code = ""
        if customer.is_loyal_customer():
            print("Loyal customer: an automatic discount is available.")

        discount_percent = self.billing.get_discount_percent(code, customer)
        self.billing.apply_to_order(order, discount_percent)
        self.orders.add_order(order)

        print("\nOrder saved with status 'Pending'.\n")
        print(self.billing.generate_bill_text(order))

    def build_order(self, order):
        """Add and remove items.

        Returns True if the order is finished, False if cancelled.
        """
        while True:
            print(f"\nCurrent order for {order.customer_name}:")
            if order.is_empty():
                print("  (no items yet)")
            for order_item in order.items:
                print("  " + str(order_item))
            print(f"  Subtotal: {utils.format_money(order.get_subtotal())}")

            print(
                "\n1. Add item   2. Remove item   3. View menu   "
                "4. Finish order   5. Cancel order"
            )
            choice = utils.get_integer("Enter your choice (1-5): ", 1, 5)

            if choice == 1:
                self.add_item_to_order(order)
            elif choice == 2:
                self.remove_item_from_order(order)
            elif choice == 3:
                self.menu.display_menu()
            elif choice == 4:
                if order.is_empty():
                    print("Please add at least one item first.")
                else:
                    return True
            else:
                return False

    def add_item_to_order(self, order):
        """Ask for an item ID and quantity, then add it to the order."""
        self.menu.display_menu()
        item_id = utils.get_integer("\nEnter the item ID: ")
        menu_item = self.menu.find_item(item_id)
        if menu_item is None:
            print("No menu item with that ID.")
            return

        quantity = utils.get_integer("Quantity (1-50): ", 1, 50)
        order.add_item(menu_item, quantity)
        print(f"Added {quantity} x {menu_item.name}.")

    def remove_item_from_order(self, order):
        """Remove an item from the order being built."""
        if order.is_empty():
            print("There are no items to remove.")
            return

        item_id = utils.get_integer("Enter the item ID to remove: ")
        if order.remove_item(item_id):
            print("Item removed from the order.")
        else:
            print("That item is not in the order.")

    def show_order_details(self):
        """Show the full bill of one order."""
        if not self.orders.orders:
            print("There are no orders yet.")
            return

        self.orders.display_orders()
        order_id = utils.get_integer("\nEnter the order ID: ")
        order = self.orders.find_order(order_id)
        if order is None:
            print("No order with that ID.")
        else:
            print()
            print(self.billing.generate_bill_text(order))

    def complete_order(self):
        """Mark an order as paid and add a visit for the customer."""
        pending_orders = [
            order for order in self.orders.orders if order.status == "Pending"
        ]
        if not pending_orders:
            print("There are no pending orders.")
            return

        self.orders.display_orders(pending_orders)
        order_id = utils.get_integer(
            "\nEnter the ID of the order to mark as paid: "
        )

        try:
            order = self.orders.change_order_status(order_id, "Completed")
        except ValueError as error:
            print(f"Could not update order: {error}")
            return

        if order is None:
            print("No order with that ID.")
            return

        customer = self.customers.find_customer(order.customer_id)
        if customer is not None:
            customer.add_visit()
            self.customers.save_to_file()
        print(
            f"Order {order.order_id} is now Completed. "
            f"Total paid: {utils.format_money(order.total)}"
        )

    def cancel_order(self):
        """Cancel a pending order."""
        pending_orders = [
            order for order in self.orders.orders if order.status == "Pending"
        ]
        if not pending_orders:
            print("There are no pending orders.")
            return

        self.orders.display_orders(pending_orders)
        order_id = utils.get_integer("\nEnter the ID of the order to cancel: ")
        if not utils.get_yes_no("Really cancel this order?"):
            print("The order was not cancelled.")
            return

        try:
            order = self.orders.change_order_status(order_id, "Cancelled")
        except ValueError as error:
            print(f"Could not cancel order: {error}")
            return

        if order is None:
            print("No order with that ID.")
        else:
            print(f"Order {order.order_id} has been cancelled.")


def main():
    """Run the app, exiting cleanly on Ctrl+C or end of input."""
    app = RestaurantApp()
    try:
        app.run()
    except (KeyboardInterrupt, EOFError):
        print("\n\nProgram closed. Goodbye!")


if __name__ == "__main__":
    main()
