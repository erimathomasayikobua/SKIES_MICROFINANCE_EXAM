# Skies Microfinance Management System

A Python OOP demonstration project using JSON file persistence.

## Requirements

- Python 3.10 or later
- No third-party packages are required.

## Run the application

Open a terminal in this project folder:

```bash
python microfinance.py
```

On the first run, the program asks you to create the first administrator account.
There is no hardcoded default administrator password.

## Run the tests

```bash
python -m unittest discover -s tests -v
```

## Main OOP concepts demonstrated

- **Encapsulation:** private attributes and properties in model classes.
- **Inheritance:** `Customer` and `Employee` inherit from the abstract `Person` class.
- **Polymorphism:** employee subclasses implement role-specific `get_role()` methods;
  `Deposit` and `Withdrawal` implement the abstract `Transaction.process()` method.
- **Abstraction:** `Person` and `Transaction` are abstract base classes.

## Main features

- Customer registration and login.
- Employee accounts for administrators, loan officers and cashiers.
- Three failed login attempts lock an account; an administrator can unlock it.
- Savings account opening, deposits and withdrawals.
- Customer ownership checks for savings accounts and loans.
- Loan application, review, disbursement, monthly interest accrual and repayment.
- JSON persistence for customers, employees, users, savings accounts, loans and transactions.

## Loan calculation note

The system uses reducing-balance interest. The estimated monthly instalment is calculated
using the standard amortization formula. For the demonstration, an authorized cashier or
administrator explicitly records one month's interest accrual using the current principal
outstanding. Repayments are allocated to accrued interest first and principal second.
The operator must accrue interest once for each monthly repayment period, not once per
partial payment.

## Important limitations

This is an educational console application, not production-ready financial software.
A real microfinance deployment needs a database with transactions, audit logs, backups,
stronger authorization controls, secure deployment, password reset/change workflows,
and independently verified financial rules.
