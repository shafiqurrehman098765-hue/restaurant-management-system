"""test_restaurant.py - Automated tests for the restaurant system.

Run from the project folder with:

    python -m unittest -v

Every test uses a temporary folder, so the real data folder is never
touched.
"""

import contextlib
import csv
import io
import os
import tempfile
import unittest
from unittest import mock

import utils
from billing import BillCalculator
from customer import Customer, CustomerManager
from main import RestaurantApp
from menu import Menu, MenuItem
from order import Order, OrderManager


def run_quietly(function, *args, **kwargs):
    """Call a function, hide its printing, return (result, output)."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        result = function(*args, **kwargs)
    return result, buffer.getvalue()


class TempFolderTestCase(unittest.TestCase):
    """Base class giving every test its own empty temporary folder."""

    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp_dir.cleanup)
        self.folder = self.temp_dir.name

    def path(self, name):
        return os.path.join(self.folder, name)


class TestInputHelpers(unittest.TestCase):
    def test_get_integer_repeats_until_a_valid_number(self):
        answers = ["abc", "0", "99", "5"]
        with mock.patch("builtins.input", side_effect=answers):
            value, _ = run_quietly(utils.get_integer, "n: ", 1, 50)
        self.assertEqual(value, 5)

    def test_get_positive_number_rejects_bad_values(self):
        answers = ["", "abc", "-1", "0", "nan", "inf", "1e9", "12.5"]
        with mock.patch("builtins.input", side_effect=answers):
            value, _ = run_quietly(utils.get_positive_number, "price: ")
        self.assertEqual(value, 12.5)

    def test_get_positive_number_allows_blank_when_requested(self):
        with mock.patch("builtins.input", side_effect=[""]):
            value, _ = run_quietly(
                utils.get_positive_number, "price: ", allow_blank=True
            )
        self.assertIsNone(value)

    def test_get_yes_no_repeats_until_y_or_n(self):
        with mock.patch("builtins.input", side_effect=["maybe", "Y"]):
            answer, _ = run_quietly(utils.get_yes_no, "ok?")
        self.assertTrue(answer)

    def test_phone_validation(self):
        for good in ["0123456789", "+49 170-1234567", "555 123 4567"]:
            with self.subTest(phone=good):
                self.assertTrue(utils.is_valid_phone(good))
        for bad in ["abc", "12ab567", "123", "1" * 16]:
            with self.subTest(phone=bad):
                self.assertFalse(utils.is_valid_phone(bad))

    def test_email_validation(self):
        for good in ["a@b.co", "alice@example.com"]:
            with self.subTest(email=good):
                self.assertTrue(utils.is_valid_email(good))
        for bad in ["a@b", "@b.com", "a b@c.com", "a@@b.com", "a@.com"]:
            with self.subTest(email=bad):
                self.assertFalse(utils.is_valid_email(bad))


class TestMenu(TempFolderTestCase):
    def setUp(self):
        super().setUp()
        self.menu = Menu(self.path("menu.csv"))

    def test_add_item_gets_next_id_and_title_case_category(self):
        item = self.menu.add_item("Pizza", 9.99, "main")
        self.assertEqual((item.item_id, item.category), (1, "Main"))
        self.assertEqual(self.menu.add_item("Salad", 6, "Starter").item_id, 2)

    def test_add_item_rejects_invalid_data(self):
        self.menu.add_item("Pizza", 9.99, "Main")
        invalid = [("", 5, "Main"), ("pizza", 5, "Main"), ("Free", 0, "Main")]
        for name, price, category in invalid:
            with self.subTest(name=name, price=price):
                with self.assertRaises(ValueError):
                    self.menu.add_item(name, price, category)

    def test_update_item_changes_only_the_given_fields(self):
        self.menu.add_item("Pizza", 9.99, "Main")
        self.assertTrue(self.menu.update_item(1, price=11.5))
        item = self.menu.find_item(1)
        self.assertEqual((item.name, item.price), ("Pizza", 11.5))

    def test_update_item_rejects_duplicate_name(self):
        self.menu.add_item("Pizza", 9.99, "Main")
        self.menu.add_item("Salad", 6, "Starter")
        with self.assertRaises(ValueError):
            self.menu.update_item(1, name="salad")

    def test_update_and_remove_unknown_item_return_false(self):
        self.assertFalse(self.menu.update_item(99, name="x"))
        self.assertFalse(self.menu.remove_item(99))

    def test_remove_item(self):
        self.menu.add_item("Pizza", 9.99, "Main")
        self.assertTrue(self.menu.remove_item(1))
        self.assertIsNone(self.menu.find_item(1))

    def test_changes_are_saved_and_reloaded(self):
        self.menu.add_item("Pizza", 9.99, "Main")
        self.menu.add_item("Salad", 6, "Starter")
        self.menu.remove_item(1)
        reloaded = Menu(self.path("menu.csv"))
        self.assertTrue(reloaded.load_from_file())
        self.assertEqual([item.name for item in reloaded.items], ["Salad"])

    def test_missing_file_returns_false(self):
        self.assertFalse(self.menu.load_from_file())

    def test_empty_file_does_not_crash(self):
        open(self.path("menu.csv"), "w").close()
        self.assertTrue(self.menu.load_from_file())
        self.assertEqual(self.menu.items, [])

    def test_invalid_rows_are_skipped_with_a_warning(self):
        with open(self.path("menu.csv"), "w", newline="") as file:
            writer = csv.writer(file)
            writer.writerow(Menu.HEADER)
            writer.writerow([1, "Soup", "5.50", "Starter"])
            writer.writerow(["abc", "Broken", "xx", "Main"])
            writer.writerow([2, "Free", "-3", "Main"])
            writer.writerow([3, "Tea", "2.00"])
            writer.writerow([4, "Cake", "6.00", "Dessert"])
        loaded, output = run_quietly(self.menu.load_from_file)
        self.assertTrue(loaded)
        self.assertEqual(
            [item.name for item in self.menu.items], ["Soup", "Cake"]
        )
        self.assertEqual(output.count("Warning"), 3)


class TestCustomers(TempFolderTestCase):
    def setUp(self):
        super().setUp()
        self.customers = CustomerManager(self.path("customers.csv"))

    def test_register_customer(self):
        customer = self.customers.register_customer("Ann", "1234567", "a@b.c")
        self.assertEqual(customer.customer_id, 1)
        self.assertEqual(customer.visits, 0)

    def test_duplicate_phone_number_is_rejected(self):
        self.customers.register_customer("Ann", "1234567")
        with self.assertRaises(ValueError):
            self.customers.register_customer("Bob", "1234567")

    def test_empty_name_is_rejected(self):
        with self.assertRaises(ValueError):
            self.customers.register_customer("  ", "1234567")

    def test_search_by_name_and_by_phone(self):
        self.customers.register_customer("Ann", "1234567")
        self.assertEqual(len(self.customers.search_customers("AN")), 1)
        self.assertEqual(len(self.customers.search_customers("2345")), 1)
        self.assertEqual(self.customers.search_customers("zzz"), [])

    def test_update_keeps_values_left_blank(self):
        self.customers.register_customer("Ann", "1234567", "a@b.c")
        self.assertTrue(self.customers.update_customer(1, name="Anna"))
        customer = self.customers.find_customer(1)
        self.assertEqual(
            (customer.name, customer.phone, customer.email),
            ("Anna", "1234567", "a@b.c"),
        )

    def test_remove_customer(self):
        self.customers.register_customer("Ann", "1234567")
        self.assertTrue(self.customers.remove_customer(1))
        self.assertFalse(self.customers.remove_customer(1))

    def test_loyalty_starts_at_five_visits(self):
        customer = Customer(1, "Ann", "1234567")
        for _ in range(4):
            customer.add_visit()
        self.assertFalse(customer.is_loyal_customer())
        customer.add_visit()
        self.assertTrue(customer.is_loyal_customer())

    def test_customers_survive_a_save_and_reload(self):
        self.customers.register_customer("Ann", "1234567", "a@b.c")
        reloaded = CustomerManager(self.path("customers.csv"))
        self.assertTrue(reloaded.load_from_file())
        self.assertEqual(reloaded.find_customer(1).email, "a@b.c")

    def test_missing_file_returns_false(self):
        self.assertFalse(self.customers.load_from_file())


class TestBilling(unittest.TestCase):
    def setUp(self):
        self.billing = BillCalculator()
        self.customer = Customer(1, "Zed", "5551234")
        self.order = Order(1, 1, "Zed")
        self.order.add_item(MenuItem(3, "Grilled Chicken", 14.50, "Main"), 2)
        self.order.add_item(MenuItem(9, "Coffee", 3.00, "Drink"), 2)

    def test_same_item_added_twice_merges_quantity(self):
        self.order.add_item(MenuItem(3, "Grilled Chicken", 14.50, "Main"), 1)
        self.assertEqual(len(self.order.items), 2)
        self.assertEqual(self.order.items[0].quantity, 3)

    def test_zero_quantity_is_rejected(self):
        with self.assertRaises(ValueError):
            self.order.add_item(MenuItem(1, "Soup", 5.5, "Starter"), 0)

    def test_subtotal(self):
        self.assertEqual(self.order.get_subtotal(), 35.0)

    def test_remove_item_from_order(self):
        self.assertTrue(self.order.remove_item(9))
        self.assertFalse(self.order.remove_item(9))
        self.assertEqual(self.order.get_subtotal(), 29.0)

    def test_new_customer_without_code_gets_no_discount(self):
        self.assertEqual(
            self.billing.get_discount_percent("", self.customer), 0
        )

    def test_discount_codes_ignore_case_and_spaces(self):
        self.assertEqual(
            self.billing.get_discount_percent(" student10 ", self.customer),
            10,
        )
        self.assertTrue(self.billing.is_valid_code("vip20"))

    def test_unknown_code_gives_no_discount(self):
        self.assertFalse(self.billing.is_valid_code("FAKE"))
        self.assertEqual(
            self.billing.get_discount_percent("FAKE", self.customer), 0
        )

    def test_loyal_customer_gets_automatic_discount(self):
        self.customer.visits = 5
        self.assertEqual(
            self.billing.get_discount_percent("", self.customer), 5
        )

    def test_the_higher_of_code_and_loyalty_discount_applies(self):
        self.customer.visits = 5
        self.assertEqual(
            self.billing.get_discount_percent("VIP20", self.customer), 20
        )
        self.assertEqual(
            self.billing.get_discount_percent("WELCOME5", self.customer), 5
        )

    def test_bill_figures_with_a_discount(self):
        # 35.00 - 20% (7.00) = 28.00; tax 2.80; total 30.80
        self.billing.apply_to_order(self.order, 20)
        self.assertEqual(
            (
                self.order.subtotal,
                self.order.discount_amount,
                self.order.tax_amount,
                self.order.total,
            ),
            (35.0, 7.0, 2.8, 30.8),
        )

    def test_bill_text_shows_the_totals(self):
        self.billing.apply_to_order(self.order, 20)
        text = self.billing.generate_bill_text(self.order)
        for expected in ["TOTAL TO PAY", "$30.80", "Discount (20%)"]:
            self.assertIn(expected, text)


class TestOrders(TempFolderTestCase):
    def setUp(self):
        super().setUp()
        self.orders = OrderManager(
            self.path("orders.csv"), self.path("order_items.csv")
        )
        self.billing = BillCalculator()

    def make_order(self, customer):
        order = self.orders.create_order(customer)
        order.add_item(MenuItem(1, 'Soup, "hot"', 5.5, "Starter"), 2)
        self.billing.apply_to_order(order, 0)
        self.orders.add_order(order)
        return order

    def test_order_survives_save_and_reload_with_awkward_text(self):
        customer = Customer(7, 'Zoe "Z", O\'Neil', "5551234")
        original = self.make_order(customer)
        reloaded = OrderManager(
            self.path("orders.csv"), self.path("order_items.csv")
        )
        self.assertTrue(reloaded.load_from_file())
        order = reloaded.find_order(1)
        self.assertEqual(order.customer_name, customer.name)
        self.assertEqual(order.items[0].name, 'Soup, "hot"')
        self.assertEqual(order.total, original.total)

    def test_pending_order_can_be_completed(self):
        self.make_order(Customer(1, "Ann", "1234567"))
        order = self.orders.change_order_status(1, "Completed")
        self.assertEqual(order.status, "Completed")

    def test_finished_order_cannot_be_changed_again(self):
        self.make_order(Customer(1, "Ann", "1234567"))
        self.orders.change_order_status(1, "Completed")
        with self.assertRaises(ValueError):
            self.orders.change_order_status(1, "Cancelled")

    def test_invalid_status_is_rejected(self):
        with self.assertRaises(ValueError):
            Order(1, 1, "Ann").update_status("Bogus")

    def test_unknown_order_id_returns_none(self):
        self.assertIsNone(self.orders.change_order_status(99, "Completed"))

    def test_orders_for_one_customer(self):
        self.make_order(Customer(1, "Ann", "1234567"))
        self.assertEqual(len(self.orders.get_orders_for_customer(1)), 1)
        self.assertEqual(self.orders.get_orders_for_customer(2), [])

    def test_missing_order_files_return_false(self):
        self.assertFalse(self.orders.load_from_file())


class TestApplication(TempFolderTestCase):
    """Runs the real menus with scripted keyboard input."""

    def run_session(self, answers):
        app = RestaurantApp(data_folder=self.folder)
        with mock.patch("builtins.input", side_effect=answers):
            _, output = run_quietly(app.run)
        return app, output

    def test_full_session_and_restart(self):
        answers = [
            "2",
            "1",
            "Alice Smith",
            "abc",
            "0123456789",
            "bad",
            "alice@example.com",
            "7",  # register (with bad input)
            "3",
            "1",
            "1",
            "1",
            "1",
            "2",
            "4",  # new order: 2 x item 1
            "STUDENT10",  # discount code
            "4",
            "1",  # mark order 1 as paid
            "6",
            "4",  # back, exit
        ]
        app, output = self.run_session(answers)
        self.assertIn("Invalid phone number", output)
        self.assertIn("Invalid email address", output)
        self.assertIn("Order 1 is now Completed", output)

        order = app.orders.find_order(1)
        # 2 x Tomato Soup 5.50 = 11.00; 10% off = 9.90;
        # tax 0.99; total 10.89
        self.assertEqual(order.total, 10.89)
        self.assertEqual(app.customers.find_customer(1).visits, 1)

        restarted = RestaurantApp(data_folder=self.folder)
        run_quietly(restarted.load_all_data)
        self.assertEqual(restarted.orders.find_order(1).status, "Completed")
        self.assertEqual(restarted.customers.find_customer(1).visits, 1)
        self.assertEqual(len(restarted.menu.items), 9)

    def test_missing_data_files_start_a_sample_menu(self):
        app, output = self.run_session(["4"])
        self.assertIn("Menu file not found", output)
        self.assertEqual(len(app.menu.items), 9)
        self.assertTrue(os.path.exists(self.path("menu.csv")))


if __name__ == "__main__":
    unittest.main()
