#ERIMA THOMAS AYIKOBUA M23B13/032 B20870
#NINSIIMA KEVIN S25B13/046 B34759
#
#
#
#

from pathlib import Path
import textwrap, zipfile, json

root = Path("/mnt/data/skies_microfinance_corrected")
files = {
"models/person.py": r'''
from abc import ABC, abstractmethod


class Person(ABC):
    def __init__(self, person_id: str, full_name: str, phone: str, email: str = ""):
        person_id = str(person_id).strip()
        full_name = str(full_name).strip()
        phone = str(phone).strip()
        email = str(email).strip()

        if not person_id:
            raise ValueError("Person ID is required.")
        if not full_name:
            raise ValueError("Full name is required.")
        if not phone:
            raise ValueError("Phone number is required.")

        self._person_id = person_id
        self._full_name = full_name
        self._phone = phone
        self._email = email

    @property
    def person_id(self):
        return self._person_id

    @property
    def full_name(self):
        return self._full_name

    @property
    def phone(self):
        return self._phone

    @property
    def email(self):
        return self._email

    def update_contact(self, phone=None, email=None):
        if phone is not None:
            phone = str(phone).strip()
            if not phone:
                raise ValueError("Phone cannot be empty.")
            self._phone = phone
        if email is not None:
            self._email = str(email).strip()

    @abstractmethod
    def get_role(self):
        raise NotImplementedError

    def __str__(self):
        return f"{self.full_name} ({self.person_id}) - {self.get_role()}"
''',
"models/customer.py": r'''
from models.person import Person


class Customer(Person):
    def __init__(self, person_id, full_name, phone, email="", national_id="", active=True):
        super().__init__(person_id, full_name, phone, email)
        self._national_id = str(national_id).strip()
        self._active = bool(active)

    @property
    def national_id(self):
        return self._national_id

    @property
    def active(self):
        return self._active

    def deactivate(self):
        self._active = False

    def activate(self):
        self._active = True

    def get_role(self):
        return "Customer"
''',
"models/employee.py": r'''
from models.person import Person


class Employee(Person):
    ROLE = "employee"

    def __init__(self, person_id, full_name, phone, email="", employee_number=""):
        super().__init__(person_id, full_name, phone, email)
        employee_number = str(employee_number).strip()
        if not employee_number:
            raise ValueError("Employee number is required.")
        self._employee_number = employee_number

    @property
    def employee_number(self):
        return self._employee_number

    def get_role(self):
        return self.ROLE


class Admin(Employee):
    ROLE = "admin"

    def get_role(self):
        return "Administrator"


class LoanOfficer(Employee):
    ROLE = "loan_officer"

    def get_role(self):
        return "Loan Officer"


class Cashier(Employee):
    ROLE = "cashier"

    def get_role(self):
        return "Cashier"


EMPLOYEE_CLASSES = {
    "admin": Admin,
    "administrator": Admin,
    "loan_officer": LoanOfficer,
    "loan officer": LoanOfficer,
    "cashier": Cashier,
    "employee": Employee,
}
''',
"models/user_account.py": r'''
import hashlib
import hmac
import os


class UserAccount:
    MAX_ATTEMPTS = 3
    PBKDF2_ITERATIONS = 310_000

    def __init__(self, username, password, owner_id, role):
        username = str(username).strip().lower()
        role = str(role).strip().lower()
        if not username:
            raise ValueError("Username is required.")
        if len(str(password)) < 8:
            raise ValueError("Password must be at least 8 characters.")
        if not owner_id:
            raise ValueError("Account owner ID is required.")
        if not role:
            raise ValueError("User role is required.")

        self.username = username
        self.owner_id = str(owner_id)
        self.role = role
        self._salt = os.urandom(16)
        self._password_hash = self._hash(str(password))
        self.failed_attempts = 0
        self.locked = False
        self.active = True

    def _hash(self, password):
        return hashlib.pbkdf2_hmac(
            "sha256", password.encode("utf-8"), self._salt, self.PBKDF2_ITERATIONS
        )

    def authenticate(self, password):
        if not self.active or self.locked:
            return False
        candidate = self._hash(str(password))
        if hmac.compare_digest(self._password_hash, candidate):
            self.failed_attempts = 0
            return True
        self.failed_attempts += 1
        if self.failed_attempts >= self.MAX_ATTEMPTS:
            self.locked = True
        return False
