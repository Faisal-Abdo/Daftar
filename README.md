# Daftar

Daftar (دفتر, a ledger notebook) is a Django app for keeping track of your money in Omani rial: what you spend, what you owe and what you are saving for. It works in English and in Arabic, right to left.

![The Daftar dashboard](docs/screenshots/dashboard.png)

*The screenshots in this file use made-up sample data.*

## Features

**Spending**
- Log expenses by category, such as food, transport, car repairs and bills, and look back month by month.
- Set a monthly budget for each category and see what is left, or how far over you are.
- Pay an expense from a savings goal, and a matching withdrawal is recorded on that goal.

**Debts**
- Record money you owe, with an optional due date and note.
- Pay it back in parts and see what is left. Overdue debts stand out, and settled debts move to their own list.
- Count a payment as an expense if you want it in your monthly spending.

**Savings**
- Set goals with a target amount and date, and log deposits and withdrawals.
- A balance chart for each goal, and progress bars notched at 25, 50 and 75%.
- Mark a goal as completed once it has reached its target, so spending from it no longer lowers its progress.
- Keep a wishlist, and turn an item into a savings goal with a suggested target date.

**Everything else**
- A dashboard with total saved, spending this month against budget, what you owe and the nearest target date.
- Sign up and log in with an email address, with password reset by email.
- English and Arabic, with a switch on every page. Amounts keep Western digits and the rial symbol.
- A layout that works from phones to desktops.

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
- Plain HTML templates and one stylesheet, with no JavaScript framework
- IBM Plex Sans, Sans Arabic and Mono, loaded from Google Fonts

## Getting started

You need Python 3.10 or newer and Git.

1. Clone the repository and open it:
   ```
   git clone https://github.com/Faisal-Abdo/Daftar.git
   cd Daftar
   ```
2. Create and activate a virtual environment:
   ```
   python -m venv venv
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
5. Create the database:
   ```
   python manage.py migrate
   ```
6. Start the server and open http://127.0.0.1:8000:
   ```
   python manage.py runserver
   ```

Choose **Sign up** on the login page to create your account. To use the admin site at `/admin/`, create an administrator with `python manage.py createsuperuser`.

## Good to know

- **Password reset emails** are printed in the terminal where the server runs. To send real email, set up SMTP in `savings_app/settings.py` (`EMAIL_BACKEND` and the `EMAIL_*` settings).
- **This is a development setup.** Before putting it online, turn off `DEBUG`, set `ALLOWED_HOSTS` and move to a production database and web server.
- **Amounts** are stored with two decimals.

## Tests

```
python manage.py test
```

The tests cover accounts, goals, expenses, debts and the Arabic screens, including a check that no English is left on them.

## Translations

The Arabic text lives in `locale/ar/LC_MESSAGES/django.po`. After adding or changing messages, with GNU gettext installed:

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

## Contact

If you have any questions or issues, please feel free to contact me at [faisalalbusaidy2015@gmail.com].
