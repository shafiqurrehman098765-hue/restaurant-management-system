"""utils.py - Helper functions for reading and validating user input.

These functions keep asking the user until a valid value is entered,
so the rest of the program never has to deal with bad input.
"""

import math
import os

CURRENCY_SYMBOL = "$"


def print_header(title):
    """Print a title between two lines."""
    print()
    print("=" * 50)
    print(title.center(50))
    print("=" * 50)


def format_money(amount):
    """Return a number formatted as money, e.g. $12.50."""
    return f"{CURRENCY_SYMBOL}{amount:.2f}"


def ensure_folder_exists(file_path):
    """Create the folder of a file path if it does not exist yet."""
    folder = os.path.dirname(file_path)
    if folder:
        os.makedirs(folder, exist_ok=True)


def get_non_empty_text(prompt):
    """Ask for text until the user types something."""
    while True:
        text = input(prompt).strip()
        if text:
            return text
        print("Input cannot be empty. Please try again.")


def get_integer(prompt, minimum=None, maximum=None):
    """Ask for a whole number, optionally within a range."""
    while True:
        try:
            value = int(input(prompt).strip())
        except ValueError:
            print("Invalid input. Please enter a whole number.")
            continue

        if minimum is not None and value < minimum:
            print(f"The number must be at least {minimum}.")
        elif maximum is not None and value > maximum:
            print(f"The number must be at most {maximum}.")
        else:
            return value


def get_positive_number(prompt, allow_blank=False):
    """Ask for a number greater than zero (for example a price).

    If allow_blank is True, pressing Enter returns None.
    """
    while True:
        text = input(prompt).strip()
        if text == "" and allow_blank:
            return None

        try:
            number = float(text)
        except ValueError:
            print("Invalid input. Please enter a number such as 12.50.")
            continue

        if not math.isfinite(number) or number <= 0:
            print("The number must be greater than zero.")
        elif number > 10000:
            print("That number is too large. Please enter 10000 or less.")
        else:
            return round(number, 2)


def get_yes_no(prompt):
    """Ask a yes/no question and return True for yes, False for no."""
    while True:
        answer = input(prompt + " (y/n): ").strip().lower()
        if answer in ("y", "yes"):
            return True
        if answer in ("n", "no"):
            return False
        print("Please answer with 'y' or 'n'.")


def is_valid_phone(text):
    """Check for 7-15 digits (spaces, '-' and leading '+' allowed)."""
    cleaned = text.replace(" ", "").replace("-", "").lstrip("+")
    return cleaned.isascii() and cleaned.isdigit() and 7 <= len(cleaned) <= 15


def is_valid_email(text):
    """Simple email check: one '@' with a '.' somewhere after it."""
    if " " in text or text.count("@") != 1:
        return False
    local_part, domain = text.split("@")
    return (
        local_part != ""
        and "." in domain
        and not domain.startswith(".")
        and not domain.endswith(".")
    )


def get_validated_text(prompt, validator, error_message, allow_blank=False):
    """Ask for text and keep asking until validator(text) is True.

    If allow_blank is True, pressing Enter returns an empty string.
    """
    while True:
        text = input(prompt).strip()
        if text == "" and allow_blank:
            return ""
        if text != "" and validator(text):
            return text
        print(error_message)
