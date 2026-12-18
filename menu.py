"""menu.py - Classes for the restaurant food menu.

MenuItem : one food item (name, price, category).
Menu     : the collection of items, with add / remove / update and
           CSV saving.
"""

import csv

from utils import ensure_folder_exists, format_money


class MenuItem:
    """Represents a single food item on the menu."""

    def __init__(self, item_id, name, price, category):
        self.item_id = item_id
        self.name = name
        self.price = price
        self.category = category

    def update_name(self, new_name):
        """Change the item name (cannot be empty)."""
        new_name = new_name.strip()
        if new_name == "":
            raise ValueError("Item name cannot be empty.")
        self.name = new_name

    def update_price(self, new_price):
        """Change the item price (must be greater than zero)."""
        if new_price <= 0:
            raise ValueError("Price must be greater than zero.")
        self.price = round(new_price, 2)

    def update_category(self, new_category):
        """Change the item category (cannot be empty)."""
        new_category = new_category.strip().title()
        if new_category == "":
            raise ValueError("Category cannot be empty.")
        self.category = new_category

    def to_row(self):
        """Return the item as a list for writing to a CSV file."""
        return [self.item_id, self.name, f"{self.price:.2f}", self.category]

    @classmethod
    def from_row(cls, row):
        """Create a MenuItem from a CSV row.

        Raises ValueError/IndexError if the row is bad.
        """
        item_id = int(row[0])
        name = row[1].strip()
        price = float(row[2])
        category = row[3].strip()
        if name == "" or category == "" or price <= 0:
            raise ValueError("Invalid menu item data.")
        return cls(item_id, name, price, category)

    def __str__(self):
        return (
            f"{self.item_id:>3}. {self.name:<28}{format_money(self.price):>9}"
        )


class Menu:
    """Stores all menu items and saves them to a CSV file."""

    HEADER = ["item_id", "name", "price", "category"]

    def __init__(self, file_path):
        self.file_path = file_path
        self.items = []

    def load_from_file(self):
        """Read the menu from the CSV file.

        Returns True if the file was read, or False if it is missing.
        """
        self.items = []
        try:
            with open(self.file_path, newline="", encoding="utf-8") as file:
                reader = csv.reader(file)
                next(reader, None)  # skip the header row
                for line_number, row in enumerate(reader, start=2):
                    if not row:
                        continue
                    try:
                        self.items.append(MenuItem.from_row(row))
                    except (ValueError, IndexError):
                        print(
                            f"Warning: skipped invalid row {line_number} "
                            "in the menu file."
                        )
        except FileNotFoundError:
            return False
        except (OSError, csv.Error) as error:
            print(f"Warning: could not read the menu file ({error}).")
            return False
        return True

    def save_to_file(self):
        """Save the menu to the CSV file. Returns True if saved."""
        try:
            ensure_folder_exists(self.file_path)
            with open(
                self.file_path, "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.writer(file)
                writer.writerow(self.HEADER)
                for item in self.items:
                    writer.writerow(item.to_row())
            return True
        except OSError as error:
            print(f"Error: could not save the menu file ({error}).")
            return False

    def load_sample_items(self):
        """Fill the menu with starter items when no menu file exists."""
        sample_items = [
            ("Tomato Soup", 5.50, "Starter"),
            ("Garlic Bread", 4.00, "Starter"),
            ("Grilled Chicken", 14.50, "Main"),
            ("Beef Burger", 12.00, "Main"),
            ("Vegetable Pasta", 11.00, "Main"),
            ("Chocolate Cake", 6.50, "Dessert"),
            ("Ice Cream", 4.50, "Dessert"),
            ("Orange Juice", 3.50, "Drink"),
            ("Coffee", 3.00, "Drink"),
        ]
        self.items = []
        for name, price, category in sample_items:
            self.add_item(name, price, category, save=False)

    def get_next_id(self):
        """Return the next free item ID."""
        highest_id = 0
        for item in self.items:
            if item.item_id > highest_id:
                highest_id = item.item_id
        return highest_id + 1

    def find_item(self, item_id):
        """Return the item with this ID, or None if there is none."""
        for item in self.items:
            if item.item_id == item_id:
                return item
        return None

    def name_exists(self, name, ignore_id=None):
        """Check if another item has this name (ignoring case)."""
        for item in self.items:
            if (
                item.name.lower() == name.strip().lower()
                and item.item_id != ignore_id
            ):
                return True
        return False

    def add_item(self, name, price, category, save=True):
        """Add a new item to the menu and return it."""
        name = name.strip()
        if name == "":
            raise ValueError("Item name cannot be empty.")
        if price <= 0:
            raise ValueError("Price must be greater than zero.")
        if self.name_exists(name):
            raise ValueError(f"An item called '{name}' already exists.")

        new_item = MenuItem(
            self.get_next_id(), name, round(price, 2), category.strip().title()
        )
        self.items.append(new_item)
        if save:
            self.save_to_file()
        return new_item

    def remove_item(self, item_id):
        """Remove an item. Returns True if removed, else False."""
        item = self.find_item(item_id)
        if item is None:
            return False
        self.items.remove(item)
        self.save_to_file()
        return True

    def update_item(self, item_id, name="", price=None, category=""):
        """Update an item. Blank values are left unchanged.

        Returns True if the item was found, False otherwise.
        """
        item = self.find_item(item_id)
        if item is None:
            return False

        if name and self.name_exists(name, ignore_id=item_id):
            raise ValueError(f"Another item is already called '{name}'.")

        if name:
            item.update_name(name)
        if price is not None:
            item.update_price(price)
        if category:
            item.update_category(category)

        self.save_to_file()
        return True

    def display_menu(self):
        """Print the menu grouped by category."""
        if not self.items:
            print("The menu is empty.")
            return

        categories = sorted({item.category for item in self.items})
        for category in categories:
            print(f"\n--- {category} ---")
            for item in self.items:
                if item.category == category:
                    print(item)
