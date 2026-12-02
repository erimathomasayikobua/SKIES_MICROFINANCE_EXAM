#ERIMA THOMAS AYIKOBUA M23B13/032 B20870
#NINSIIMA KEVIN S25B13/046 B34759
#OGENRWOTH SEDRIC S25B13/048 B34761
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

def _persist(self):
        self.data["customers"] = [
            {
                "person_id": c.person_id, "name": c.full_name, "phone": c.phone,
                "email": c.email, "national_id": c.national_id, "active": c.active
            } for c in self.customers.values()
        ]
        self.data["employees"] = [
            {
                "person_id": e.person_id, "name": e.full_name, "phone": e.phone,
                "email": e.email, "employee_number": e.employee_number,
                "role": e.get_role().lower().replace(" ", "_")
            } for e in self.employees.values()
        ]
        self.data["users"] = [u.to_dict() for u in self.users.values()]
        self.data["savings_accounts"] = [
            {
                "account_number": a.account_number, "customer_id": a.customer_id,
                "balance": str(a.balance), "active": a.active
            } for a in self.savings.values()
        ]
        self.data["loans"] = [loan.to_dict() for loan in self.loans.values()]
        self.storage.save(self.data)

    @staticmethod
    def _require_role(user, *roles):
        if user is None or not user.active or user.locked or user.role not in roles:
            raise PermissionError("You are not authorized to perform this operation.")

    def register_customer(self, customer_id, name, phone, username, password,
                          email="", national_id=""):
        username = str(username).strip().lower()
        if username in self.users:
            raise ValueError("Username already exists.")
        if customer_id in self.customers:
            raise ValueError("Customer ID already exists.")
        customer = Customer(customer_id, name, phone, email, national_id)
        user = UserAccount(username, password, customer_id, "customer")
        self.customers[customer_id] = customer
        self.users[user.username] = user
        self._persist()
        return customer

    def create_employee_user(self, employee, username, password, creator=None):
        if creator is not None:
            self._require_role(creator, "admin", "administrator")
        username = str(username).strip().lower()
        if username in self.users:
            raise ValueError("Username already exists.")
        if employee.person_id in self.employees:
            raise ValueError("Employee ID already exists.")
        role = employee.get_role().lower().replace(" ", "_")
        user = UserAccount(username, password, employee.person_id, role)
        self.employees[employee.person_id] = employee
        self.users[user.username] = user
        self._persist()
        return user

    def login(self, username, password):
        user = self.users.get(str(username).strip().lower())
        if user is None:
            return None
        return user if user.authenticate(password) else None

    def unlock_user(self, username, admin_user):
        self._require_role(admin_user, "admin", "administrator")
        username = str(username).strip().lower()
        if username not in self.users:
            raise ValueError("User account does not exist.")
        self.users[username].unlock(admin_user.role)
        self._persist()

    def deactivate_user(self, username, admin_user):
        self._require_role(admin_user, "admin", "administrator")
        username = str(username).strip().lower()
        if username not in self.users:
            raise ValueError("User account does not exist.")
        self.users[username].deactivate(admin_user.role)
        self._persist()

    def _active_customer(self, customer_id):
        customer = self.customers.get(customer_id)
        if customer is None:
            raise ValueError("Customer does not exist.")
        if not customer.active:
            raise PermissionError("Customer account is inactive.")
        return customer

    def open_savings_account(self, account_number, customer_id, opening_balance=0, user=None):
        self._active_customer(customer_id)
        if user is not None:
            self._require_role(user, "customer", "admin", "administrator", "cashier")
            if user.role == "customer" and user.owner_id != customer_id:
                raise PermissionError("You can only open an account for yourself.")
        if account_number in self.savings:
            raise ValueError("Account number already exists.")
        account = SavingsAccount(account_number, customer_id, opening_balance)
        self.savings[account.account_number] = account
        self._persist()
        return account

    def transact(self, account_number, transaction_type, amount, user):
        account_number = str(account_number).strip()
        account = self.savings.get(account_number)
        if account is None:
            raise ValueError("Savings account does not exist.")
        self._require_role(user, "customer", "admin", "administrator", "cashier")
        if user.role == "customer" and account.customer_id != user.owner_id:
            raise PermissionError("You cannot transact on another customer's account.")
        customer = self._active_customer(account.customer_id)
        if not customer.active:
            raise PermissionError("Customer is inactive.")

        transaction_type = str(transaction_type).strip().lower()
        if transaction_type == "deposit":
            tx = Deposit(f"TX{len(self.data['transactions']) + 1:05d}", account_number, amount)
        elif transaction_type == "withdrawal":
            tx = Withdrawal(f"TX{len(self.data['transactions']) + 1:05d}", account_number, amount)
        else:
            raise ValueError("Transaction type must be 'deposit' or 'withdrawal'.")

        balance = tx.process(account)
        self.data["transactions"].append({
            "transaction_id": tx.transaction_id,
            "account_number": account_number,
            "customer_id": account.customer_id,
            "type": transaction_type,
            "amount": str(tx.amount),
            "balance_after": str(balance),
            "created_at": tx.created_at,
        })
        self._persist()
        return balance

    def get_customer_accounts(self, customer_id, user):
        self._require_role(user, "customer", "admin", "administrator", "cashier")
        if user.role == "customer" and user.owner_id != customer_id:
            raise PermissionError("You cannot view another customer's accounts.")
        return [a for a in self.savings.values() if a.customer_id == customer_id]

    def apply_for_loan(self, loan_id, customer_id, principal, annual_rate, term_months, user):
        self._require_role(user, "customer", "admin", "administrator", "loan_officer")
        if user.role == "customer" and user.owner_id != customer_id:
            raise PermissionError("You can only apply for a loan for yourself.")
        self._active_customer(customer_id)
        if loan_id in self.loans:
            raise ValueError("Loan ID already exists.")
        loan = Loan(loan_id, customer_id, principal, annual_rate, term_months)
        self.loans[loan_id] = loan
        self._persist()
        return loan

    def review_loan(self, loan_id, decision, user):
        self._require_role(user, "admin", "administrator", "loan_officer")
        loan = self.loans.get(loan_id)
        if loan is None:
            raise ValueError("Loan does not exist.")
        decision = str(decision).strip().lower()
        if decision == "approve":
            loan.approve()
        elif decision == "reject":
            loan.reject()
        else:
            raise ValueError("Decision must be 'approve' or 'reject'.")
        self._persist()
        return loan

    def disburse_loan(self, loan_id, user):
        self._require_role(user, "admin", "administrator")
        loan = self.loans.get(loan_id)
        if loan is None:
            raise ValueError("Loan does not exist.")
        loan.disburse()
        self._persist()
        return loan

    def accrue_loan_interest(self, loan_id, user):
        self._require_role(user, "admin", "administrator", "cashier")
        loan = self.loans.get(loan_id)
        if loan is None:
            raise ValueError("Loan does not exist.")
        interest = loan.accrue_monthly_interest()
        self._persist()
        return interest