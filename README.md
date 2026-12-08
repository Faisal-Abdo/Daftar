# Daftar

## Project Description

Daftar (دفتر, a ledger notebook) is a Django app for tracking spending and savings in Omani rial. Users log expenses against monthly budgets, set savings goals, make contributions to them and track their progress.

## Features

- User authentication (login, logout, register)
- Create, update, and delete savings goals
- Make contributions to savings goals
- Track progress of savings goals
- Log expenses by category and set monthly budgets
- Pay an expense from a savings goal
- Track what you owe, with part payments and due dates
- English and Arabic (right to left), with a switch on every page

## Prerequisites

Before you begin, ensure you have met the following requirements:

- You have installed Python 3.8 or higher
- You have installed Git
- You have installed virtualenv

## Getting Started

### 1. Clone the Repository

First, clone the repository to your local machine:


git clone https://github.com/Faisal-Abdo/Daftar.git <br>
cd Daftar

### 2. Create a Virtual Environment
Create a virtual environment to manage project dependencies: <br>
python -m venv venv 

### 3. Activate the Virtual Environment
Activate the virtual environment:

On Windows: <br>
.\venv\Scripts\activate

On macOS and Linux: <br>
source venv/bin/activate

### 4. Install Dependencies
Install the project dependencies from requirements.txt: <br>
pip install -r requirements.txt

### 5. Create a Secret Key
Create a `.env` file with your own key. Git ignores it, so never commit it:<br>
python -c "import secrets; print('DJANGO_SECRET_KEY=' + secrets.token_urlsafe(50))" > .env

### 6. Set Up the Database
Run the following commands to set up the database:<br>
python manage.py makemigrations <br>
python manage.py migrate

### Translations
Arabic text lives in `locale/ar/LC_MESSAGES/django.po`. After adding or changing messages, with GNU gettext installed:<br>
django-admin makemessages -l ar <br>
django-admin compilemessages

### 7. Run the Development Server
Start the Django development server: <br>
python manage.py runserver

Open your web browser and go to http://127.0.0.1:8000 to see the application running.

Contact
If you have any questions or issues, please feel free to contact me at [faisalalbusaidy2015@gmail.com].
