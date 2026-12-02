"""Automated tests for the SKIES Microfinance system.

Run with::

    python -m unittest discover -s tests -v
"""

import tempfile
import unittest
from decimal import Decimal

from microfinance import (
    Person,
    Customer,
    Employee,
    Admin,
    SavingsAccount,
    Loan,
    LoanStatus,
    Transaction,
    Deposit,
    Withdrawal,
    JsonStorage,
    SkiesMicrofinance,
)


class PersonTests(unittest.TestCase):
    def test_customer_inherits_from_person(self):
        customer = Customer("C2", "Test Customer", "0700000000")
        self.assertIsInstance(customer, Person)
        self.assertEqual(customer.get_role(), "Customer")

    def test_abstract_classes_cannot_be_instantiated(self):
        with self.assertRaises(TypeError):
            Person("P1", "Nobody", "0700000000")
        with self.assertRaises(TypeError):
            Transaction("T1", "S001", 10)

    def test_polymorphic_roles(self):
        roles = {
            Admin("E1", "Admin", "0700", "", "A1"): "Administrator",
            Employee("E2", "Staff", "0700", "", "E2"): "Employee",
            Customer("C1", "Client", "0700"): "Customer",
        }
        for person, expected in roles.items():
            self.assertEqual(person.get_role(), expected)


class TransactionTests(unittest.TestCase):
    def test_deposit_and_withdrawal_apply_to_account(self):
        account = SavingsAccount("S001", "C001", 100)
        self.assertEqual(Deposit("T1", "S001", 25).process(account), Decimal("125"))
        self.assertEqual(Withdrawal("T2", "S001", 25).process(account), Decimal("100"))

    def test_invalid_opening_balance(self):
        with self.assertRaises(ValueError):
            SavingsAccount("S", "C", -1)


class LoanTests(unittest.TestCase):
    def test_loan_lifecycle(self):
        loan = Loan("L1", "C001", 100000, 12, 12)
        loan.approve()
        loan.disburse()
        self.assertEqual(loan.status, LoanStatus.ACTIVE)
        with self.assertRaises(ValueError):
            loan.repay(100001)
        loan.repay(100000)
        self.assertEqual(loan.status, LoanStatus.CLEARED)


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.path = f"{self._tmp.name}/data.json"
        self.app = SkiesMicrofinance(JsonStorage(self.path))
        self.app.register_customer(
            "C001", "Test Customer", "0700000000", "tester", "secret123"
        )

    def tearDown(self):
        self._tmp.cleanup()

    def test_login_lockout_and_admin_unlock(self):
        for _ in range(3):
            self.assertIsNone(self.app.login("tester", "wrongpass"))
        self.assertTrue(self.app.users["tester"].locked)

        admin = Admin("E1", "Admin", "0701", "a@b.com", "A1")
        user = self.app.create_employee_user(admin, "rootadmin", "secret123")
        self.assertIsNotNone(self.app.login("rootadmin", "secret123"))

        self.app.unlock_user("tester", user)
        self.assertFalse(self.app.users["tester"].locked)

    def test_savings_integrity(self):
        self.app.open_savings_account("S001", "C001", 100)
        self.assertEqual(self.app.transact("S001", "deposit", 50), Decimal("150"))
        with self.assertRaises(ValueError):
            self.app.transact("S001", "withdraw", 200)
        with self.assertRaises(ValueError):
            self.app.transact("S001", "transfer", 10)

    def test_loan_requires_customer(self):
        with self.assertRaises(ValueError):
            self.app.apply_for_loan("L9", "UNKNOWN", 1000, 12, 6)

    def test_state_is_restored_from_disk(self):
        self.app.open_savings_account("S001", "C001", 100)
        reopened = SkiesMicrofinance(JsonStorage(self.path))
        self.assertIn("C001", reopened.customers)
        self.assertEqual(reopened.savings["S001"].balance, Decimal("100"))
        self.assertIsNotNone(reopened.login("tester", "secret123"))


if __name__ == "__main__":
    unittest.main()
