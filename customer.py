"""customer.py - Classes for registering and managing customers.

Customer        : one registered customer.
CustomerManager : the list of customers, with CSV saving and loading.
"""

import csv

from utils import ensure_folder_exists


class Customer:
    """Represents a registered customer."""

    LOYALTY_VISITS_REQUIRED = 5  # visits needed to become a loyal customer

    def __init__(self, customer_id, name, phone, email="", visits=0):
        self.customer_id = customer_id
        self.name = name
        self.phone = phone
        self.email = email
        self.visits = visits

    def update_details(self, name="", phone="", email=""):
        """Update details. Blank values are left unchanged."""
        if name:
            self.name = name.strip()
        if phone:
            self.phone = phone.strip()
        if email:
            self.email = email.strip()

    def add_visit(self):
        """Count one more completed visit (paid order)."""
        self.visits += 1

    def is_loyal_customer(self):
        """True if the customer has enough visits for a discount."""
        return self.visits >= self.LOYALTY_VISITS_REQUIRED

    def to_row(self):
        """Return the customer as a list for writing to a CSV file."""
        return [
            self.customer_id,
            self.name,
            self.phone,
            self.email,
            self.visits,
        ]

    @classmethod
    def from_row(cls, row):
        """Create a Customer from a CSV row.

        Raises ValueError/IndexError if the row is bad.
        """
        customer_id = int(row[0])
        name = row[1].strip()
        phone = row[2].strip()
        email = row[3].strip()
        visits = int(row[4])
        if name == "" or visits < 0:
            raise ValueError("Invalid customer data.")
        return cls(customer_id, name, phone, email, visits)

    def __str__(self):
        loyal_mark = " *" if self.is_loyal_customer() else ""
        return (
            f"{self.customer_id:<5}{self.name[:20]:<22}{self.phone:<16}"
            f"{self.email[:24]:<26}{self.visits:>6}{loyal_mark}"
        )


class CustomerManager:
    """Stores all customers and saves them to a CSV file."""

    HEADER = ["customer_id", "name", "phone", "email", "visits"]

    def __init__(self, file_path):
        self.file_path = file_path
        self.customers = []

    def load_from_file(self):
        """Read the customers from the CSV file.

        Returns True if the file was read, or False if it is missing.
        """
        self.customers = []
        try:
            with open(self.file_path, newline="", encoding="utf-8") as file:
                reader = csv.reader(file)
                next(reader, None)  # skip the header row
                for line_number, row in enumerate(reader, start=2):
                    if not row:
                        continue
                    try:
                        self.customers.append(Customer.from_row(row))
                    except (ValueError, IndexError):
                        print(
                            f"Warning: skipped invalid row {line_number} "
                            "in the customer file."
                        )
        except FileNotFoundError:
            return False
        except (OSError, csv.Error) as error:
            print(f"Warning: could not read the customer file ({error}).")
            return False
        return True

    def save_to_file(self):
        """Save the customers to the CSV file. Returns True if saved."""
        try:
            ensure_folder_exists(self.file_path)
            with open(
                self.file_path, "w", newline="", encoding="utf-8"
            ) as file:
                writer = csv.writer(file)
                writer.writerow(self.HEADER)
                for customer in self.customers:
                    writer.writerow(customer.to_row())
            return True
        except OSError as error:
            print(f"Error: could not save the customer file ({error}).")
            return False

    def get_next_id(self):
        """Return the next free customer ID."""
        highest_id = 0
        for customer in self.customers:
            if customer.customer_id > highest_id:
                highest_id = customer.customer_id
        return highest_id + 1

    def find_customer(self, customer_id):
        """Return the customer with this ID, or None if not found."""
        for customer in self.customers:
            if customer.customer_id == customer_id:
                return customer
        return None

    def phone_exists(self, phone, ignore_id=None):
        """Check if another customer already uses this phone number."""
        for customer in self.customers:
            if (
                customer.phone == phone.strip()
                and customer.customer_id != ignore_id
            ):
                return True
        return False

    def register_customer(self, name, phone, email=""):
        """Register a new customer and return it."""
        name = name.strip()
        if name == "":
            raise ValueError("Customer name cannot be empty.")
        if self.phone_exists(phone):
            raise ValueError(
                "A customer with this phone number is already registered."
            )

        new_customer = Customer(
            self.get_next_id(), name, phone.strip(), email.strip()
        )
        self.customers.append(new_customer)
        self.save_to_file()
        return new_customer

    def update_customer(self, customer_id, name="", phone="", email=""):
        """Update a customer's details.

        Returns True if the customer was found, False otherwise.
        """
        customer = self.find_customer(customer_id)
        if customer is None:
            return False

        if phone and self.phone_exists(phone, ignore_id=customer_id):
            raise ValueError(
                "Another customer already uses this phone number."
            )

        customer.update_details(name, phone, email)
        self.save_to_file()
        return True

    def remove_customer(self, customer_id):
        """Remove a customer. Returns True if removed, else False."""
        customer = self.find_customer(customer_id)
        if customer is None:
            return False
        self.customers.remove(customer)
        self.save_to_file()
        return True

    def search_customers(self, search_text):
        """Return customers whose name or phone contains the text."""
        search_text = search_text.strip().lower()
        matches = []
        for customer in self.customers:
            if (
                search_text in customer.name.lower()
                or search_text in customer.phone
            ):
                matches.append(customer)
        return matches

    def display_customers(self, customers=None):
        """Print a table of customers (all of them by default)."""
        if customers is None:
            customers = self.customers

        if not customers:
            print("No customers found.")
            return

        print(f"{'ID':<5}{'Name':<22}{'Phone':<16}{'Email':<26}{'Visits':>6}")
        print("-" * 75)
        for customer in customers:
            print(customer)
        print("(* = loyal customer)")
