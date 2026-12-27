# Daftar

Daftar is a Django app that tracks spending, debts and savings goals in Omani rial. The name دفتر means a ledger notebook. The app works in English and in right-to-left Arabic.

![The Daftar dashboard](docs/screenshots/dashboard.png)

*The screenshots in this file use made-up sample data.*

## Features

**Spending**
- Log expenses by category, such as food, transport, car repairs and bills, and look back month by month.
- Set a monthly budget for each category and see what is left, or how far over you are.
- Pay an expense from a savings goal. The app records a matching withdrawal on that goal.

**Debts**
- Record money you owe, with an optional due date and note.
- Pay it back in parts and see what is left. Overdue debts are marked in red, and settled debts are listed separately.
- Count a payment as an expense if you want it in your monthly spending.

**Savings**
- Set goals with a target amount and date, and log deposits and withdrawals.
- Each goal has a balance chart and a progress bar with notches at 25, 50 and 75%.
- Mark a goal as completed at any time, even if you paid for it another way. Spending from it no longer lowers its progress, and it moves to the accomplished goals at the bottom of the Goals page.
- Set your payday and a monthly saving target. The dashboard groups savings by salary month and warns you when a month is below target.
- Keep a wishlist, and turn an item into a savings goal with a suggested target date.

**Dashboard, accounts and display**
- The dashboard shows total saved, spending this month against budget, what you owe and the nearest target date.
- Sign up and log in with an email address. Reset a forgotten password by email.
- Switch between English and Arabic on any page. Amounts use Western digits and the rial symbol.
- The layout adapts to phone and desktop screens.

## Screenshots

<table>
  <tr>
    <td width="50%"><img src="docs/screenshots/expenses.png" alt="Expenses, with a budget for each category"><br><sub>Expenses, with a budget for each category</sub></td>
    <td width="50%"><img src="docs/screenshots/debts.png" alt="Debts, with what is left to pay"><br><sub>Debts, with what is left to pay</sub></td>
  </tr>
  <tr>
    <td width="50%"><img src="docs/screenshots/goal.png" alt="A savings goal with its balance chart"><br><sub>A savings goal and its balance chart</sub></td>
    <td width="50%"><img src="docs/screenshots/arabic.png" alt="The dashboard in Arabic, right to left"><br><sub>The dashboard in Arabic, right to left</sub></td>
  </tr>
</table>

On a phone:

<img src="docs/screenshots/phone.png" alt="The dashboard on a phone" width="300">

## Built with

- Python and Django 5.2, with SQLite as the database
- Django HTML templates and one stylesheet, with no JavaScript framework
- IBM Plex Sans, IBM Plex Sans Arabic and IBM Plex Mono, loaded from Google Fonts

## Getting started

You need Python 3.10 or newer and Git. On Ubuntu or Debian, first run `sudo apt install python3-venv`.

1. Clone the repository and open it:
   ```
   git clone https://github.com/Faisal-Abdo/Daftar.git
   cd Daftar
   ```
2. Create and activate a virtual environment:
   ```
   python3 -m venv venv            # on Windows: python -m venv venv
   source venv/bin/activate        # on Windows: .\venv\Scripts\activate
   ```
3. Install the dependencies:
   ```
   pip install -r requirements.txt
   ```
4. Create a `.env` file with your own secret key. Git ignores it, so never commit it:
   ```
   python -c "import secrets; open('.env', 'w').write('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50) + '\n')"
   ```
5. Create your own empty database, a `db.sqlite3` file that Git ignores:
   ```
   python manage.py migrate
   ```
6. Start the server and open http://127.0.0.1:8000:
   ```
   python manage.py runserver
   ```

Choose **Sign up** on the login page to create your account. To use the admin site at `/admin/`, create an administrator with `python manage.py createsuperuser`.

## Notes

- Password reset emails print in the terminal where the server runs. To send real email, set `EMAIL_BACKEND` and the other `EMAIL_*` settings in `savings_app/settings.py`.
- The app is set up for development. Before you put it online, turn off `DEBUG`, set `ALLOWED_HOSTS`, and switch to a production database and web server.
- Amounts are stored with two decimal places, so 0.001 OMR cannot be recorded.

## Tests

```
python manage.py test
```

The tests cover accounts, goals, expenses, debts and the Arabic screens, including a check that no English is left on them.

## Translations

The Arabic text is in `locale/ar/LC_MESSAGES/django.po`. After you add or change messages, run these commands with GNU gettext installed:

```
django-admin makemessages -l ar
django-admin compilemessages
```

## Project layout

| Folder | What is in it |
| --- | --- |
| `registration/` | Accounts, the dashboard, savings goals, transactions, the wishlist, the shared templates and the stylesheet |
| `expenses/` | Expenses and monthly budgets |
| `debts/` | Debts and their payments |
| `locale/` | Arabic translations |
| `savings_app/` | Project settings and URLs |

## License

Daftar is released under the [MIT License](LICENSE).

## Contact

For questions or issues, email faisalalbusaidy2015@gmail.com.
