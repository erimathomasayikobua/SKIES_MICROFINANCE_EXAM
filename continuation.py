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