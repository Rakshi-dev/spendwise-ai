# 💰 SpendWise AI – Smart Expense Tracker

> AI Powered Daily Expense Tracker – Smart Personal Finance Management System  
> Academic Project | Dept. of MCA | 2025–2026

---

## 📁 Project Folder Structure

```
spendwise_ai/
├── app.py                   ← Main Flask application (all routes)
├── advisor.py               ← AI Financial Advisor engine
├── requirements.txt         ← Python dependencies
├── .env.example             ← Environment variable template
│
├── database/
│   ├── __init__.py
│   └── models.py            ← SQLAlchemy ORM models (User, Expense, Budget, etc.)
│
├── email_utils/
│   ├── __init__.py
│   └── mailer.py            ← Email sending functions
│
├── templates/
│   ├── base.html            ← User-side base layout (sidebar, topbar)
│   ├── admin_base.html      ← Admin-side base layout
│   ├── index.html           ← Landing page
│   ├── register.html        ← User registration
│   ├── login.html           ← User login
│   ├── forgot_password.html ← Forgot password
│   ├── reset_password.html  ← Reset password (token)
│   ├── dashboard.html       ← Main user dashboard
│   ├── expenses.html        ← Expense management (CRUD + filters)
│   ├── analytics.html       ← Analytics with Chart.js
│   ├── advisor.html         ← AI Financial Advisor
│   ├── budget.html          ← Budget management + prediction
│   ├── profile.html         ← User profile + password change
│   ├── admin_login.html     ← Admin login
│   ├── admin_dashboard.html ← Admin overview
│   └── admin_users.html     ← Admin user management
│
└── static/
    ├── css/                 ← (Optional custom stylesheets)
    ├── js/                  ← (Optional custom scripts)
    └── img/                 ← (Optional images/logo)
```

---

## ⚙️ Technology Stack

| Layer        | Technology                         |
|--------------|-------------------------------------|
| Backend      | Python 3.10+ / Flask 3.0           |
| Database     | SQLite (dev) / MySQL (production)  |
| ORM          | SQLAlchemy + Flask-SQLAlchemy      |
| Auth         | Flask-Login + Werkzeug (PBKDF2)    |
| Email        | Flask-Mail (Gmail SMTP)            |
| Frontend     | HTML5, CSS3, JavaScript            |
| Charts       | Chart.js (CDN)                     |
| Icons        | Font Awesome 6 (CDN)               |
| Fonts        | Google Fonts – Syne + DM Sans      |
| Tokens       | itsdangerous (password reset)      |

---

## 🚀 Installation & Setup

### Step 1 – Prerequisites

Make sure you have:
- Python 3.10 or higher installed
- pip (Python package manager)
- Git (optional)

### Step 2 – Clone / Extract the Project

```bash
# If using git
git clone <repo-url>
cd spendwise_ai

# Or extract the ZIP and cd into the folder
cd spendwise_ai
```

### Step 3 – Create Virtual Environment

```bash
# Windows
python -m venv venv
venv\Scripts\activate

# macOS / Linux
python3 -m venv venv
source venv/bin/activate
```

### Step 4 – Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 5 – Configure Environment Variables

```bash
# Copy the example env file
cp .env.example .env

# Edit .env with your values:
# - Set SECRET_KEY to a random string
# - Add your Gmail credentials for email features
```

> **Gmail App Password:** Go to myaccount.google.com → Security → 2-Step Verification → App Passwords. Generate one for "Mail" and paste it as MAIL_PASSWORD.

### Step 6 – Run the Application

```bash
python app.py
```

The server will start at: **http://127.0.0.1:5000**

The database (`spendwise.db`) is created automatically on first run.  
A default admin account is also created automatically:

```
Admin Email:    admin@spendwise.ai
Admin Password: Admin@1234
```

> ⚠️ Change the admin password immediately in production!

---

## 🗺️ Application Routes

### User Routes

| Route                    | Method     | Description                        |
|--------------------------|------------|------------------------------------|
| `/`                      | GET        | Landing page                       |
| `/register`              | GET, POST  | User registration                  |
| `/login`                 | GET, POST  | User login                         |
| `/logout`                | GET        | Logout (clears session)            |
| `/forgot-password`       | GET, POST  | Request password reset email       |
| `/reset-password/<token>`| GET, POST  | Reset password via token           |
| `/dashboard`             | GET        | Main user dashboard                |
| `/expenses`              | GET        | Expense list with filters          |
| `/expenses/add`          | POST       | Add new expense                    |
| `/expenses/<id>/edit`    | POST       | Edit expense                       |
| `/expenses/<id>/delete`  | POST       | Delete expense                     |
| `/analytics`             | GET        | Analytics dashboard                |
| `/advisor`               | GET        | AI Financial Advisor               |
| `/budget`                | GET, POST  | Budget management                  |
| `/profile`               | GET, POST  | User profile & password change     |
| `/export/csv`            | GET        | Export expenses as CSV             |

### Admin Routes

| Route                         | Method    | Description                    |
|-------------------------------|-----------|--------------------------------|
| `/admin/login`                | GET, POST | Admin login                    |
| `/admin/logout`               | GET       | Admin logout                   |
| `/admin/dashboard`            | GET       | Admin overview & statistics    |
| `/admin/users`                | GET       | View all users                 |
| `/admin/users/<id>/toggle`    | POST      | Suspend / Activate user        |
| `/admin/users/<id>/delete`    | POST      | Delete user and all their data |

---

## 🗄️ Database Schema

### users
| Column          | Type         | Notes                          |
|-----------------|--------------|--------------------------------|
| id              | Integer (PK) | Auto-increment                 |
| name            | String(100)  | Full name                      |
| email           | String(150)  | Unique, used for login         |
| password_hash   | String(255)  | Werkzeug PBKDF2-SHA256         |
| is_active       | Boolean      | False = suspended              |
| email_notify    | Boolean      | Opt-in for email alerts        |
| created_at      | DateTime     | Account creation time          |
| last_login      | DateTime     | Last successful login          |

### expenses
| Column        | Type         | Notes                          |
|---------------|--------------|--------------------------------|
| id            | Integer (PK) | Auto-increment                 |
| user_id       | Integer (FK) | References users.id            |
| title         | String(200)  | Expense description            |
| category      | String(50)   | Food/Shopping/Travel etc.      |
| amount        | Float        | Rupee amount                   |
| expense_date  | Date         | Date of expense                |
| notes         | Text         | Optional notes                 |
| created_at    | DateTime     | Record creation time           |

### budgets
| Column        | Type         | Notes                          |
|---------------|--------------|--------------------------------|
| id            | Integer (PK) | Auto-increment                 |
| user_id       | Integer (FK) | References users.id            |
| month_year    | String(10)   | Format: MM-YYYY                |
| budget_amount | Float        | Set monthly budget             |
| alert_sent    | Boolean      | True once 80% alert is sent    |
| created_at    | DateTime     | Record creation time           |

### notifications
| Column     | Type         | Notes                          |
|------------|--------------|--------------------------------|
| id         | Integer (PK) | Auto-increment                 |
| user_id    | Integer (FK) | References users.id            |
| message    | Text         | Notification content           |
| notif_type | String(50)   | budget_alert / monthly_summary |
| is_read    | Boolean      | Read status                    |
| sent_at    | DateTime     | Send timestamp                 |

### admin_logs
| Column         | Type         | Notes                      |
|----------------|--------------|----------------------------|
| id             | Integer (PK) | Auto-increment             |
| admin_id       | Integer (FK) | References admins.id       |
| action         | String(255)  | Description of action      |
| target_user_id | Integer      | Affected user (nullable)   |
| log_time       | DateTime     | Action timestamp           |

---

## 🔐 Default Credentials

### Admin Account
```
URL:      http://127.0.0.1:5000/admin/login
Email:    admin@spendwise.ai
Password: Admin@1234
```

### Test User (create via /register)
```
URL:      http://127.0.0.1:5000/register
```

---

## 📧 Email Setup (Gmail)

1. Enable 2-Step Verification on your Google Account
2. Go to: **myaccount.google.com → Security → App Passwords**
3. Generate a password for "Mail"
4. Set in `.env`:
   ```
   MAIL_USERNAME=youremail@gmail.com
   MAIL_PASSWORD=xxxx xxxx xxxx xxxx
   ```

Email is sent for:
- ✅ Welcome email on registration
- ✅ Budget alert at 80% usage (if user opted in)
- ✅ Password reset link
- ✅ Monthly spending summary

---

## 🌐 Switching to MySQL (Production)

1. Install PyMySQL: `pip install pymysql`
2. Create a database in MySQL:
   ```sql
   CREATE DATABASE spendwise_db CHARACTER SET utf8mb4;
   ```
3. Update `.env`:
   ```
   DATABASE_URL=mysql+pymysql://root:password@localhost/spendwise_db
   ```
4. Restart the app – tables are created automatically.

---

## 🎨 UI Highlights

- **Dark theme** with deep navy + emerald green accent palette
- **Syne** display font (geometric, modern) + **DM Sans** body font
- Sidebar navigation with active state indicators
- Fully **responsive** for mobile and desktop
- **Chart.js** powered analytics: doughnut, bar, and line charts
- Real-time **password strength** meter on registration
- Animated flash messages with auto-dismiss
- Modal dialogs for Add/Edit expense

---

## 📊 AI Advisor Logic

The AI Financial Advisor (`advisor.py`) is a rule-based analytical engine that:

1. Reads last 90 days of expense data
2. Calculates category totals and ranks them
3. Compares this month vs last month totals
4. Evaluates budget usage percentage and daily spend rate
5. Projects end-of-month spending
6. Generates a **Financial Health Score** (0–100)
7. Returns personalised **Insights**, **Warnings**, and **Tips**

No external ML library is required — the advisor runs entirely on Python logic.

---

## 🔒 Security Features

- Passwords hashed with **Werkzeug PBKDF2-SHA256 + salt**
- **HTTPS-only** session cookies flag (set `REMEMBER_COOKIE_SECURE=True` in production)
- **HttpOnly** cookies prevent JavaScript access
- Password reset tokens expire after **30 minutes**
- Admin routes protected by session-based role guard
- Expense ownership verified before edit/delete
- SQL injection protection via SQLAlchemy ORM (parameterised queries)

---

## 🧪 Running Tests

Test cases are documented in the academic project report (Chapter 6).  
For manual testing, use the default admin credentials and create a test user via `/register`.

---

## 📜 License

This project is developed as an academic submission for the Master of Computer Applications (MCA) programme. For educational use only.

---

*SpendWise AI – Smart Expense Tracker | Dept. of MCA | Academic Year 2025–2026*
