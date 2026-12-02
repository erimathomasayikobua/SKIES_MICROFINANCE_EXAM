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

    def change_password(self, current_password, new_password):
        if not self.authenticate(current_password):
            raise PermissionError("Current password is incorrect or account is locked.")
        if len(str(new_password)) < 8:
            raise ValueError("New password must be at least 8 characters.")
        self._salt = os.urandom(16)
        self._password_hash = self._hash(str(new_password))

    def unlock(self, administrator_role):
        if str(administrator_role).lower() not in ("admin", "administrator"):
            raise PermissionError("Only an administrator can unlock accounts.")
        self.locked = False
        self.failed_attempts = 0

    def deactivate(self, administrator_role):
        if str(administrator_role).lower() not in ("admin", "administrator"):
            raise PermissionError("Only an administrator can deactivate accounts.")
        self.active = False

    def to_dict(self):
        return {
            "username": self.username,
            "owner_id": self.owner_id,
            "role": self.role,
            "salt": self._salt.hex(),
            "password_hash": self._password_hash.hex(),
            "failed_attempts": self.failed_attempts,
            "locked": self.locked,
            "active": self.active,
        }

    @classmethod
    def from_dict(cls, data):
        obj = cls.__new__(cls)
        obj.username = data["username"]
        obj.owner_id = data["owner_id"]
        obj.role = data["role"]
        obj._salt = bytes.fromhex(data["salt"])
        obj._password_hash = bytes.fromhex(data["password_hash"])
        obj.failed_attempts = int(data.get("failed_attempts", 0))
        obj.locked = bool(data.get("locked", False))
        obj.active = bool(data.get("active", True))
        return obj
''',
"models/savings_account.py": r'''
from decimal import Decimal


class SavingsAccount:
    def __init__(self, account_number, customer_id, opening_balance=0, active=True):
        self.account_number = str(account_number).strip()
        self.customer_id = str(customer_id).strip()
        if not self.account_number:
            raise ValueError("Account number is required.")
        if not self.customer_id:
            raise ValueError("Customer ID is required.")
        self._balance = Decimal(str(opening_balance)).quantize(Decimal("0.01"))
        if self._balance < 0:
            raise ValueError("Opening balance cannot be negative.")
        self.active = bool(active)

    @property
    def balance(self):
        return self._balance

    def deposit(self, amount):
        amount = Decimal(str(amount)).quantize(Decimal("0.01"))
        if not self.active:
            raise ValueError("Account is inactive.")
        if amount <= 0:
            raise ValueError("Deposit must be greater than zero.")
        self._balance += amount
        return self._balance

    def withdraw(self, amount):
        amount = Decimal(str(amount)).quantize(Decimal("0.01"))
        if not self.active:
            raise ValueError("Account is inactive.")
        if amount <= 0:
            raise ValueError("Withdrawal must be greater than zero.")
        if amount > self._balance:
            raise ValueError("Insufficient funds.")
        self._balance -= amount
        return self._balance

    def close(self):
        if self._balance != Decimal("0.00"):
            raise ValueError("Account must have zero balance before closure.")
        self.active = False
''',
"models/loan.py": r'''
from datetime import datetime
from decimal import Decimal, ROUND_HALF_UP
from enum import Enum


CENT = Decimal("0.01")


class LoanStatus(str, Enum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    ACTIVE = "ACTIVE"
    CLEARED = "CLEARED"


class Loan:
    """
    Reducing-balance loan.

    Interest is accrued explicitly once per repayment period using
    principal_outstanding * annual_rate / 1200. A repayment is then allocated
    to accrued interest first and principal second. This keeps the calculation
    transparent and avoids silently treating every partial payment as a new month.
    """

    def __init__(
        self, loan_id, customer_id, principal, annual_rate, term_months,
        status=LoanStatus.PENDING, principal_outstanding=None,
        accrued_interest=0, repayments=None
    ):
        self.loan_id = str(loan_id).strip()
        self.customer_id = str(customer_id).strip()
        self.principal = Decimal(str(principal)).quantize(CENT)
        self.annual_rate = Decimal(str(annual_rate))
        self.term_months = int(term_months)

        if not self.loan_id or not self.customer_id:
            raise ValueError("Loan ID and customer ID are required.")
        if self.principal <= 0:
            raise ValueError("Loan principal must be positive.")
        if self.annual_rate < 0:
            raise ValueError("Interest rate cannot be negative.")
        if self.term_months <= 0:
            raise ValueError("Term must be at least one month.")

        self.status = LoanStatus(status)
        self.principal_outstanding = Decimal(
            str(self.principal if principal_outstanding is None and self.status == LoanStatus.ACTIVE
                else (principal_outstanding if principal_outstanding is not None else "0"))
        ).quantize(CENT)
        self.accrued_interest = Decimal(str(accrued_interest)).quantize(CENT)
        self.repayments = list(repayments or [])

    @property
    def outstanding(self):
        return (self.principal_outstanding + self.accrued_interest).quantize(CENT)

    def approve(self):
        if self.status != LoanStatus.PENDING:
            raise ValueError("Only pending loans can be approved.")
        self.status = LoanStatus.APPROVED

    def reject(self):
        if self.status != LoanStatus.PENDING:
            raise ValueError("Only pending loans can be rejected.")
        self.status = LoanStatus.REJECTED

    def disburse(self):
        if self.status != LoanStatus.APPROVED:
            raise ValueError("Loan must be approved before disbursement.")
        self.principal_outstanding = self.principal
        self.accrued_interest = Decimal("0.00")
        self.status = LoanStatus.ACTIVE

    def monthly_installment(self):
        monthly_rate = self.annual_rate / Decimal("1200")
        n = self.term_months
        if monthly_rate == 0:
            payment = self.principal / n
        else:
            factor = (Decimal("1") + monthly_rate) ** n
            payment = self.principal * monthly_rate * factor / (factor - Decimal("1"))
        return payment.quantize(CENT, rounding=ROUND_HALF_UP)

    def accrue_monthly_interest(self):
        if self.status != LoanStatus.ACTIVE:
            raise ValueError("Interest can only accrue on an active loan.")
        interest = (self.principal_outstanding * self.annual_rate / Decimal("1200"))
        interest = interest.quantize(CENT, rounding=ROUND_HALF_UP)
        self.accrued_interest += interest
        return interest

    def repay(self, amount):
        amount = Decimal(str(amount)).quantize(CENT)
        if self.status != LoanStatus.ACTIVE:
            raise ValueError("Only active loans accept repayments.")
        if amount <= 0:
            raise ValueError("Repayment must be positive.")
        if amount > self.outstanding:
            raise ValueError("Repayment exceeds total outstanding balance.")

        interest_paid = min(amount, self.accrued_interest)
        self.accrued_interest -= interest_paid
        principal_paid = amount - interest_paid
        self.principal_outstanding -= principal_paid

        self.repayments.append({
            "amount": str(amount),
            "interest_paid": str(interest_paid),
            "principal_paid": str(principal_paid),
            "date": datetime.now().isoformat(timespec="seconds"),
        })

        if self.outstanding == Decimal("0.00"):
            self.status = LoanStatus.CLEARED

        return self.outstanding

    def to_dict(self):
        return {
            "loan_id": self.loan_id,
            "customer_id": self.customer_id,
            "principal": str(self.principal),
            "annual_rate": str(self.annual_rate),
            "term_months": self.term_months,
            "status": self.status.value,
            "principal_outstanding": str(self.principal_outstanding),
            "accrued_interest": str(self.accrued_interest),
            "repayments": self.repayments,
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            data["loan_id"], data["customer_id"], data["principal"],
            data["annual_rate"], data["term_months"], data.get("status", "PENDING"),
            data.get("principal_outstanding"), data.get("accrued_interest", "0"),
            data.get("repayments", [])
        )
''',
"models/transaction.py": r'''
from abc import ABC, abstractmethod
from datetime import datetime
from decimal import Decimal


class Transaction(ABC):
    def __init__(self, transaction_id, account_number, amount):
        self.transaction_id = str(transaction_id)
        self.account_number = str(account_number)
        self.amount = Decimal(str(amount)).quantize(Decimal("0.01"))
        if self.amount <= 0:
            raise ValueError("Transaction amount must be positive.")
        self.created_at = datetime.now().isoformat(timespec="seconds")

    @abstractmethod
    def process(self, account):
        raise NotImplementedError


class Deposit(Transaction):
    def process(self, account):
        return account.deposit(self.amount)


class Withdrawal(Transaction):
    def process(self, account):
        return account.withdraw(self.amount)
''',
"services/storage.py": r'''
import json
import os
from pathlib import Path


EMPTY_DATA = {
    "customers": [],
    "employees": [],
    "users": [],
    "savings_accounts": [],
    "loans": [],
    "transactions": [],
}


class JsonStorage:
    def __init__(self, path="data/skies_data.json"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def load(self):
        if not self.path.exists():
            return {key: [] for key in EMPTY_DATA}
        with self.path.open("r", encoding="utf-8") as file:
            data = json.load(file)
        for key in EMPTY_DATA:
            data.setdefault(key, [])
        return data

    def save(self, data):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        temporary_path = self.path.with_suffix(self.path.suffix + ".tmp")
        with temporary_path.open("w", encoding="utf-8") as file:
            json.dump(data, file, indent=2)
            file.flush()
            os.fsync(file.fileno())
        temporary_path.replace(self.path)
''',
"services/microfinance_service.py": r'''
from decimal import Decimal

from models.customer import Customer
from models.employee import Admin, Cashier, Employee, LoanOfficer
from models.loan import Loan
from models.savings_account import SavingsAccount
from models.transaction import Deposit, Withdrawal
from models.user_account import UserAccount


EMPLOYEE_TYPES = {
    "admin": Admin,
    "loan_officer": LoanOfficer,
    "cashier": Cashier,
    "employee": Employee,
}


class SkiesMicrofinance:
    def __init__(self, storage):
        self.storage = storage
        self.data = storage.load()
        self.customers = {}
        self.employees = {}
        self.users = {}
        self.savings = {}
        self.loans = {}
        self._restore()

    def _restore(self):
        for row in self.data.get("customers", []):
            customer = Customer(
                row["person_id"], row["name"], row["phone"],
                row.get("email", ""), row.get("national_id", ""),
                row.get("active", True)
            )
            self.customers[customer.person_id] = customer

        for row in self.data.get("employees", []):
            role = row.get("role", "employee").lower()
            employee_class = EMPLOYEE_TYPES.get(role, Employee)
            employee = employee_class(
                row["person_id"], row["name"], row["phone"],
                row.get("email", ""), row["employee_number"]
            )
            self.employees[employee.person_id] = employee

        for row in self.data.get("users", []):
            user = UserAccount.from_dict(row)
            self.users[user.username] = user

        for row in self.data.get("savings_accounts", []):
            account = SavingsAccount(
                row["account_number"], row["customer_id"],
                row.get("balance", "0"), row.get("active", True)
            )
            self.savings[account.account_number] = account

        for row in self.data.get("loans", []):
            loan = Loan.from_dict(row)
            self.loans[loan.loan_id] = loan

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

    def repay_loan(self, loan_id, amount, user):
        self._require_role(user, "customer", "admin", "administrator", "cashier")
        loan = self.loans.get(loan_id)
        if loan is None:
            raise ValueError("Loan does not exist.")
        if user.role == "customer" and loan.customer_id != user.owner_id:
            raise PermissionError("You cannot repay another customer's loan.")
        balance = loan.repay(amount)
        self._persist()
        return balance

    def get_customer_loans(self, customer_id, user):
        self._require_role(user, "customer", "admin", "administrator", "loan_officer", "cashier")
        if user.role == "customer" and user.owner_id != customer_id:
            raise PermissionError("You cannot view another customer's loans.")
        return [loan for loan in self.loans.values() if loan.customer_id == customer_id]

    def deactivate_customer(self, customer_id, admin_user):
        self._require_role(admin_user, "admin", "administrator")
        customer = self.customers.get(customer_id)
        if customer is None:
            raise ValueError("Customer does not exist.")
        customer.deactivate()
        self._persist()
''',
"main.py": r'''
from getpass import getpass
from decimal import Decimal

from models.employee import Admin, Cashier, LoanOfficer
from services.storage import JsonStorage
from services.microfinance_service import SkiesMicrofinance


def money(value):
    return f"UGX {Decimal(str(value)):,.2f}"


def setup_first_admin(app):
    if any(u.role in ("admin", "administrator") for u in app.users.values()):
        return

    print("\nNo administrator account exists. Create the first administrator.")
    employee_id = input("Administrator employee ID: ").strip()
    name = input("Full name: ").strip()
    phone = input("Phone: ").strip()
    email = input("Email: ").strip()
    employee_number = input("Employee number: ").strip()
    username = input("Admin username: ").strip()
    password = getpass("Admin password (at least 8 characters): ")
    confirm = getpass("Confirm password: ")
    if password != confirm:
        print("Passwords do not match. Run the program again to retry setup.")
        raise SystemExit(1)
    admin = Admin(employee_id, name, phone, email, employee_number)
    app.create_employee_user(admin, username, password)
    print("Administrator account created successfully.")


def customer_menu(app, user):
    while True:
        print("\nCUSTOMER MENU")
        print("1 Open savings account")
        print("2 Deposit")
        print("3 Withdraw")
        print("4 Apply for loan")
        print("5 View savings accounts")
        print("6 View loans")
        print("7 Repay loan")
        print("0 Logout")
        choice = input("Select: ").strip()
        try:
            if choice == "0":
                return
            if choice == "1":
                account_no = input("New account number: ").strip()
                opening = input("Opening balance (UGX): ").strip() or "0"
                account = app.open_savings_account(account_no, user.owner_id, opening, user)
                print("Account opened. Balance:", money(account.balance))
            elif choice in ("2", "3"):
                account_no = input("Your account number: ").strip()
                amount = input("Amount (UGX): ").strip()
                kind = "deposit" if choice == "2" else "withdrawal"
                balance = app.transact(account_no, kind, amount, user)
                print("Transaction successful. New balance:", money(balance))
            elif choice == "4":
                loan_id = input("Loan ID: ").strip()
                principal = input("Principal (UGX): ").strip()
                rate = input("Annual interest rate (%): ").strip()
                months = input("Term in months: ").strip()
                loan = app.apply_for_loan(loan_id, user.owner_id, principal, rate, months, user)
                print("Application submitted. Estimated monthly instalment:",
                      money(loan.monthly_installment()))
            elif choice == "5":
                accounts = app.get_customer_accounts(user.owner_id, user)
                for account in accounts:
                    print(account.account_number, money(account.balance),
                          "ACTIVE" if account.active else "CLOSED")
                if not accounts:
                    print("No savings accounts found.")
            elif choice == "6":
                loans = app.get_customer_loans(user.owner_id, user)
                for loan in loans:
                    print(loan.loan_id, loan.status.value, money(loan.outstanding))
                if not loans:
                    print("No loans found.")
            elif choice == "7":
                loan_id = input("Loan ID: ").strip()
                amount = input("Repayment amount (UGX): ").strip()
                balance = app.repay_loan(loan_id, amount, user)
                print("Repayment recorded. Outstanding:", money(balance))
            else:
                print("Invalid option.")
        except (ValueError, PermissionError, KeyError) as error:
            print("Error:", error)


def staff_menu(app, user):
    while True:
        print("\nSTAFF MENU")
        print("1 Review loan application (loan officer)")
        print("2 Accrue monthly loan interest (cashier/admin)")
        print("3 Record loan repayment (cashier)")
        print("0 Logout")
        choice = input("Select: ").strip()
        try:
            if choice == "0":
                return
            if choice == "1":
                loan_id = input("Loan ID: ").strip()
                decision = input("approve/reject: ").strip().lower()
                loan = app.review_loan(loan_id, decision, user)
                print("Loan status:", loan.status.value)
            elif choice == "2":
                loan_id = input("Loan ID: ").strip()
                interest = app.accrue_loan_interest(loan_id, user)
                print("Interest accrued:", money(interest))
            elif choice == "3":
                loan_id = input("Loan ID: ").strip()
                amount = input("Repayment amount (UGX): ").strip()
                balance = app.repay_loan(loan_id, amount, user)
                print("Outstanding:", money(balance))
            else:
                print("Invalid option.")
        except (ValueError, PermissionError, KeyError) as error:
            print("Error:", error)


def admin_menu(app, user):
    while True:
        print("\nADMIN MENU")
        print("1 Review loan")
        print("2 Disburse loan")
        print("3 Accrue monthly interest")
        print("4 Record loan repayment")
        print("5 Unlock user")
        print("6 Create employee account")
        print("7 Deactivate customer")
        print("0 Logout")
        choice = input("Select: ").strip()
        try:
            if choice == "0":
                return
            if choice == "1":
                loan = app.review_loan(
                    input("Loan ID: ").strip(),
                    input("approve/reject: ").strip().lower(), user
                )
                print("Loan status:", loan.status.value)
            elif choice == "2":
                loan = app.disburse_loan(input("Loan ID: ").strip(), user)
                print("Loan disbursed. Principal outstanding:", money(loan.outstanding))
            elif choice == "3":
                interest = app.accrue_loan_interest(input("Loan ID: ").strip(), user)
                print("Interest accrued:", money(interest))
            elif choice == "4":
                loan_id = input("Loan ID: ").strip()
                amount = input("Repayment amount (UGX): ").strip()
                print("Outstanding:", money(app.repay_loan(loan_id, amount, user)))
            elif choice == "5":
                app.unlock_user(input("Username to unlock: ").strip(), user)
                print("User unlocked.")
            elif choice == "6":
                print("Roles: admin, loan_officer, cashier")
                role = input("Role: ").strip().lower()
                employee_id = input("Employee ID: ").strip()
                name = input("Full name: ").strip()
                phone = input("Phone: ").strip()
                email = input("Email: ").strip()
                employee_no = input("Employee number: ").strip()
                username = input("Username: ").strip()
                password = getpass("Temporary password (at least 8 characters): ")
                classes = {"admin": Admin, "loan_officer": LoanOfficer, "cashier": Cashier}
                if role not in classes:
                    raise ValueError("Invalid employee role.")
                employee = classes[role](employee_id, name, phone, email, employee_no)
                app.create_employee_user(employee, username, password, creator=user)
                print("Employee account created.")
            elif choice == "7":
                app.deactivate_customer(input("Customer ID: ").strip(), user)
                print("Customer deactivated.")
            else:
                print("Invalid option.")
        except (ValueError, PermissionError, KeyError) as error:
            print("Error:", error)


def main():
    app = SkiesMicrofinance(JsonStorage())
    setup_first_admin(app)

    while True:
        print("\n=== SKIES MICROFINANCE MANAGEMENT SYSTEM ===")
        print("1 Login")
        print("2 Register customer")
        print("0 Exit")
        choice = input("Select: ").strip()

        if choice == "0":
            print("Thank you for using Skies Microfinance.")
            break
        if choice == "2":
            try:
                customer_id = input("Customer ID: ").strip()
                name = input("Full name: ").strip()
                phone = input("Phone: ").strip()
                email = input("Email (optional): ").strip()
                national_id = input("National ID (optional): ").strip()
                username = input("Username: ").strip()
                password = getpass("Password (at least 8 characters): ")
                app.register_customer(
                    customer_id, name, phone, username, password, email, national_id
                )
                print("Customer registered successfully.")
            except (ValueError, KeyError) as error:
                print("Error:", error)
            continue
        if choice == "1":
            username = input("Username: ").strip()
            password = getpass("Password: ")
            user = app.login(username, password)
            if user is None:
                print("Login failed. Check credentials or account lock status.")
                continue
            print(f"Welcome, {user.username} [{user.role}]")
            if user.role in ("admin", "administrator"):
                admin_menu(app, user)
            elif user.role == "customer":
                customer_menu(app, user)
            else:
                staff_menu(app, user)


if __name__ == "__main__":
    main()
''',
"tests/test_microfinance.py": r'''
import tempfile
import unittest
from decimal import Decimal

from models.customer import Customer
from models.employee import Admin
from models.loan import Loan, LoanStatus
from models.savings_account import SavingsAccount
from services.microfinance_service import SkiesMicrofinance
from services.storage import JsonStorage


class SkiesTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.path = self.temp.name + "/data.json"
        self.app = SkiesMicrofinance(JsonStorage(self.path))
        self.app.register_customer(
            "C001", "Test Customer", "0700000000", "tester", "secret123"
        )
        self.customer_user = self.app.users["tester"]
        self.admin = Admin("E001", "Administrator", "0701000000", "admin@example.com", "A001")
        self.admin_user = self.app.create_employee_user(
            self.admin, "rootadmin", "AdminPass123"
        )

    def tearDown(self):
        self.temp.cleanup()

    def test_customer_inheritance(self):
        customer = Customer("C2", "Name", "0700")
        self.assertEqual(customer.get_role(), "Customer")

    def test_three_attempt_lockout_and_admin_unlock(self):
        for _ in range(3):
            self.assertIsNone(self.app.login("tester", "wrong-password"))
        self.assertTrue(self.app.users["tester"].locked)
        self.app.unlock_user("tester", self.admin_user)
        self.assertFalse(self.app.users["tester"].locked)
        self.assertIsNotNone(self.app.login("tester", "secret123"))

    def test_customer_can_only_access_own_account(self):
        self.app.open_savings_account("S001", "C001", 100, self.customer_user)
        self.app.register_customer("C002", "Other Customer", "0702000000",
                                   "other", "otherpass123")
        self.app.open_savings_account("S002", "C002", 100, self.app.users["other"])
        with self.assertRaises(PermissionError):
            self.app.transact("S002", "withdrawal", 10, self.customer_user)

    def test_savings_and_persistence(self):
        self.app.open_savings_account("S001", "C001", 100, self.customer_user)
        self.assertEqual(
            self.app.transact("S001", "deposit", 50, self.customer_user),
            Decimal("150.00")
        )
        restored = SkiesMicrofinance(JsonStorage(self.path))
        self.assertEqual(restored.savings["S001"].balance, Decimal("150.00"))
        self.assertIn("C001", restored.customers)
        self.assertIn("tester", restored.users)

    def test_invalid_transaction_type(self):
        self.app.open_savings_account("S001", "C001", 100, self.customer_user)
        with self.assertRaises(ValueError):
            self.app.transact("S001", "transfer", 10, self.customer_user)

    def test_loan_reducing_balance_interest(self):
        loan = Loan("L001", "C001", 100000, 12, 12)
        loan.approve()
        loan.disburse()
        interest = loan.accrue_monthly_interest()
        self.assertEqual(interest, Decimal("1000.00"))
        loan.repay(loan.monthly_installment())
        self.assertLess(loan.principal_outstanding, Decimal("100000.00"))
        self.assertEqual(loan.status, LoanStatus.ACTIVE)

    def test_loan_lifecycle(self):
        loan = Loan("L002", "C001", 1000, 0, 1)
        loan.approve()
        loan.disburse()
        loan.repay(1000)
        self.assertEqual(loan.status, LoanStatus.CLEARED)

    def test_invalid_opening_balance(self):
        with self.assertRaises(ValueError):
            SavingsAccount("S", "C", -1)


if __name__ == "__main__":
    unittest.main()
''',
}

for rel, content in files.items():
    path = root / rel
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(textwrap.dedent(content).lstrip(), encoding="utf-8")

for folder in ["models", "services", "tests"]:
    (root / folder / "__init__.py").write_text("", encoding="utf-8")

# Execute tests from project root
import subprocess, sys
proc = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests", "-v"],
    cwd=root, capture_output=True, text=True
)
(root / "TEST_RESULTS.txt").write_text(proc.stdout + proc.stderr, encoding="utf-8")

zip_path = Path("/mnt/data/Skies_Microfinance_Corrected.zip")
with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as archive:
    for path in root.rglob("*"):
        if path.is_file():
            archive.write(path, path.relative_to(root.parent))

print("Project folder:", root)
print("ZIP:", zip_path)
print("Test exit code:", proc.returncode)
print(proc.stdout)
print(proc.stderr)
