# QueueFlow – Smart Queue and Token Management System
> **B.Tech First-Year Computer Science & Engineering Innovation Lab Project**  
> *A full-stack, automated digital token system replacing physical queues with real-time tracking, kiosk display, and administrative controls.*

---

## 1. Project Introduction

Physical queues in crowded campus environments—such as **college canteens, fee payment counters, document verification desks, examination cells, student support offices, and campus health clinics**—cause severe congestion, time wastage, stress, and lack of transparency.

**QueueFlow** is an end-to-end full-stack web application designed to eliminate physical waiting lines. Customers generate digital tokens from their mobile phones or self-service kiosks, track their real-time position in line along with dynamic estimated wait times, and get notified when their turn arrives. Administrators manage queues from a unified dashboard, while overhead television monitors display serving numbers with synthesized audio chimes and voice announcements.

---

## 2. Problem Statement

Traditional physical queue systems suffer from critical bottlenecks:
1. **Unproductive Waiting Time**: Students and visitors spend hours standing in lines without knowing when they will be served.
2. **Crowding & Chaos**: Overcrowded service counters obstruct corridors and increase health/safety risks.
3. **Queue Jumping & Disputes**: Lack of systematic token allocation often leads to arguments over priority.
4. **No Administrative Insights**: Service staff and college management have zero visibility into daily footfall, counter efficiency, peak hours, or average service times.

---

## 3. Project Objectives

- **Digitize Queue Inflow**: Issue unique, sequential, non-reusable tokens (e.g., `Q001`, `Q002`, `Q003`).
- **Provide Real-Time Visibility**: Allow customers to track their queue position and estimated wait time live.
- **Provide Public Audio-Visual Guidance**: High-contrast lobby TV display with automated counter chimes and speech synthesis.
- **Empower Staff with Operational Controls**: Enable counter staff to Call Next, Recall, Skip, Complete, or Cancel tokens.
- **Deliver Institutional Analytics**: Provide real-time charts (hourly traffic, status breakdown, average wait/service durations).

---

## 4. Key Features & Architecture

### A. Customer Interface (`/customer`)
- **Self-Service Token Request**: Enter name, select service department (General Enquiry, Fee Payment, Document Verification, Student Support, Canteen Express), and optional phone number.
- **Sequential Digital Token Card**:
  - Displays large token number, department, issued timestamp, and assigned counter.
  - **Live Queue Position Tracker**: Displays exact position (e.g., `Position #2 • 1 person ahead`).
  - **Dynamic Estimated Waiting Time**: Calculated as `Ahead Count × Department Average Service Duration`.
  - **Real-Time Status Transitions**: Automatically updates between `Waiting`, `Now Serving!`, `Completed`, `Skipped`, and `Cancelled` without reloading.
- **Browser Print / PDF Slip**: Pre-formatted thermal-slip layout with simulated barcode for physical printing or saving as PDF.
- **Token Lookup**: Check any active token status simply by entering the token number.

### B. Public Token Display Screen (`/display`)
- **Designed for Waiting Hall TVs & Kiosks**: High-contrast dark theme legible from 20+ feet away.
- **Hero "Now Serving" Card**: Large spotlight highlighting the active token number, department, and counter station.
- **Multi-Tone Audio Chime**: Web Audio API oscillator chime (no external MP3 dependencies).
- **Automated Voice Announcement**: Web Speech API announces: *"Token Q 0 0 1, please proceed to Counter 1"*.
- **Next Up & Queue Summary**: Displays next token in line, total people waiting, and estimated wait.
- **Counter Status Board**: Displays live state across all physical counter desks.
- **Fullscreen Kiosk Mode**: One-click fullscreen toggle (`F11` / Fullscreen button).

### C. Administrator Dashboard (`/admin`)
- **Secure Authentication**: Password-protected login with session management and `scrypt` password hashing.
- **Real-Time Stat Cards**:
  1. Total Tokens Generated Today
  2. Currently Waiting
  3. Now Serving
  4. Successfully Completed
  5. Skipped / Cancelled
- **Working Queue Controls**:
  - **Call Next Token**: Automatically advances the oldest waiting customer to serving status and updates the public display.
  - **Complete Current**: Marks the active token as successfully serviced.
  - **Recall Token**: Re-triggers public display flash, chime, and voice announcement without duplicate record creation.
  - **Skip Token**: Defers customers who are temporarily absent.
  - **Cancel Token**: Safely cancels a token with reason logging.
  - **Issue Walk-In Token**: Direct token generation from the admin desk.
  - **Reset Queue**: One-click queue reset with confirmation modal.
- **Customer Management Table**:
  - Search by token number or customer name.
  - Filter by status tabs (`All`, `Waiting`, `Serving`, `Completed`, `Skipped`, `Cancelled`).
  - Filter by department/category.
  - View individual chronological audit history trails.
- **Visual Analytics with Chart.js**:
  - **Hourly Token Volume**: Bar chart illustrating arrival patterns between 8:00 AM and 6:00 PM.
  - **Status Distribution**: Doughnut chart illustrating service completion ratios.
  - **Operational KPIs**: Average Wait Time and Average Service Duration in minutes.

### D. Service Category & Counter Management (`/admin/categories`)
- Add new service departments (Code, Name, Description, Average Service Duration).
- Edit department settings and toggle active status.
- Add and configure physical service counters (e.g., Counter 1, Counter 2).

---

## 5. Technology Stack

| Layer | Technologies Used |
|---|---|
| **Frontend** | HTML5, CSS3, JavaScript (ES6+), Bootstrap 5.3, Bootstrap Icons |
| **Data Visualization** | Chart.js 4.4 |
| **Audio & Speech** | Web Audio API (Synthesized Chime), Web Speech API (Voice Synthesis) |
| **Backend Framework** | Python 3.12, Flask 3.1 |
| **Authentication & Security** | Flask-Login 0.6, Werkzeug Password Hashing (`scrypt`) |
| **ORM & Database** | Flask-SQLAlchemy 3.1, SQLAlchemy 2.0 |
| **Database Engines** | **MySQL** (Production/Lab) via `PyMySQL` driver, with auto-fallback to SQLite for zero-setup local demo |
| **Real-time Sync** | Flask-SocketIO 5.7, WebSockets + Adaptive REST Polling Fallback |
| **Configuration** | `python-dotenv` (`.env`) |

---

## 6. Project Directory Structure

```text
queueflow/
│
├── app.py                      # Flask Application entry point, SocketIO setup, error handlers
├── config.py                   # Centralized configuration (MySQL connection, SQLite fallback)
├── models.py                   # SQLAlchemy models (Admin, Customer, ServiceCategory, ServiceCounter, Token, QueueHistory)
├── seed.py                     # Database initialization and demo scenario seeder
├── verify_live.py              # Automated live end-to-end integration test runner
├── requirements.txt            # Python package dependencies
├── .env.example                # Example environment variables
├── .env                        # Local environment configuration
├── README.md                   # Project documentation & presentation guide
│
├── database/
│   └── schema.sql              # MySQL DDL script (tables, constraints, indexes, sample data)
│
├── services/
│   ├── __init__.py
│   └── queue_service.py        # Core queue business logic, atomic transactions, wait calculations
│
├── routes/
│   ├── __init__.py
│   ├── auth.py                 # Admin login, session management, logout
│   ├── customer.py             # Customer token generation, status lookup, printable slip
│   ├── admin.py                # Admin dashboard, category management, analytics APIs
│   └── queue.py                # Live queue action APIs (Call Next, Complete, Skip, Recall, Reset)
│
├── static/
│   ├── css/
│   │   └── style.css           # Custom SaaS stylesheet, print styles (@media print), animations
│   └── js/
│       ├── main.js             # Shared helpers, toast alerts, Web Audio chime synthesis
│       ├── customer.js         # Customer token card reactive updates & polling
│       ├── display.js          # Public TV screen controller, fullscreen, live clock
│       └── admin.js            # Admin dashboard actions, table filtering, Chart.js graphs
│
├── templates/
│   ├── base.html               # Master layout with navbar, alerts, footer, and CDN bundles
│   ├── index.html              # Landing page explaining QueueFlow and 4-step workflow
│   ├── customer.html           # Customer Portal: Request token form + live digital card
│   ├── token.html              # Dedicated printable token slip view
│   ├── display.html            # Public Hall TV / Kiosk display screen
│   ├── login.html              # Administrator sign-in portal
│   ├── admin_dashboard.html    # Full administrative control center
│   └── admin_categories.html   # Department & Counter configuration portal
│
└── tests/
    ├── __init__.py
    └── test_queueflow.py       # Comprehensive unit & integration test suite (6 test cases)
```

---

## 7. Database Design & Relational Schema

The relational schema strictly enforces referential integrity, foreign key constraints, and audit logging:

```
+--------------------+        +---------------------+
|     CUSTOMERS      |        | SERVICE_CATEGORIES  |
+--------------------+        +---------------------+
| id (PK)            |        | id (PK)             |
| name               |        | category_code (UQ)  |
| phone              |        | category_name       |
| created_at         |        | description         |
+---------+----------+        | avg_service_time    |
          |                   | is_active           |
          | 1                 | created_at          |
          |                   +----------+----------+
          |                              | 1
          |                              |
          |       +------------------+   |
          |       | SERVICE_COUNTERS |   |
          |       +------------------+   |
          |       | id (PK)          |   |
          |       | counter_name     |   |
          |       | category_id (FK) <---+
          |       | is_active        |   |
          |       +--------+---------+   |
          |                | 1           |
          |                |             |
          | N              | N           | N
+---------v----------------v-------------v----------+
|                      TOKENS                       |
+---------------------------------------------------+
| id (PK)                                           |
| token_number (e.g. 'Q001', 'Q002')                |
| customer_id (FK -> customers.id)                  |
| service_category_id (FK -> service_categories.id) |
| counter_id (FK -> service_counters.id, nullable)  |
| status ('waiting','serving','completed',etc.)     |
| created_at, called_at, completed_at               |
+-------------------------+-------------------------+
                          | 1
                          |
                          | N
+-------------------------v-------------------------+
|                  QUEUE_HISTORY                    |
+---------------------------------------------------+
| id (PK)                                           |
| token_id (FK -> tokens.id)                        |
| action ('GENERATED','CALLED','RECALLED',etc.)     |
| action_time                                       |
| performed_by ('Customer', 'Admin admin')          |
| description                                       |
+---------------------------------------------------+

+---------------------------------------------------+
|                      ADMINS                       |
+---------------------------------------------------+
| id (PK), username (UQ), password_hash, full_name  |
+---------------------------------------------------+
```

---

## 8. Installation & Setup Instructions

### Prerequisites
- Python 3.10, 3.11, or 3.12 installed.
- (Optional) MySQL Server 8.0+ or XAMPP / MariaDB.

### Step 1: Clone or Navigate to Project Directory
```powershell
cd c:\Users\amans\Documents\Project
```

### Step 2: Install Required Dependencies
```powershell
pip install -r requirements.txt
```

### Step 3: Configure Database

#### Option A: Zero-Setup Instant Mode (SQLite) - Default
QueueFlow runs out of the box with zero external database configuration. The `.env` file is pre-configured with:
```ini
USE_SQLITE=true
```

#### Option B: MySQL Database (Recommended for College Lab Submission)
1. Start your local MySQL server (or start MySQL in XAMPP Control Panel).
2. Create the database:
   ```sql
   CREATE DATABASE queueflow_db CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   ```
   *(Or import `database/schema.sql` via MySQL Workbench / phpMyAdmin).*
3. Update `.env` to connect to MySQL:
   ```ini
   USE_SQLITE=false
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=root
   MYSQL_PASSWORD=your_mysql_password
   MYSQL_DB=queueflow_db
   ```

### Step 4: Seed Database with Initial Data
Initialize tables, default administrator, default categories, counters, and presentation demo tokens:
```powershell
python seed.py
```
*Output:*
```text
🌱 Initializing QueueFlow database tables...
  ✅ Created default admin account: 'admin' / 'admin123'
  ✅ Created Category: General Enquiry [GEN]
  ✅ Created Category: Fee Payment & Accounts [FEE]
  ✅ Created Category: Document Verification [DOC]
  ✅ Created Category: Student Support [SUP]
  ✅ Created Category: Canteen Express [CAN]
  ✅ Created Service Counter: Counter 1 - General Help
  🎯 Seeding realistic demonstration tokens for presentation scenario...
  ✅ Seeded demonstration tokens (2 Completed, 1 Serving, 3 Waiting).
✨ Database seeding completed successfully!
```

### Step 5: Start the QueueFlow Server
```powershell
python app.py
```
*Console output:*
```text
==================================================
🚀 QueueFlow – Smart Queue & Token Management
   Listening on: http://127.0.0.1:5000
   Customer Portal: http://127.0.0.1:5000/customer
   Public Display:  http://127.0.0.1:5000/display
   Admin Dashboard: http://127.0.0.1:5000/admin/login
==================================================
```

---

## 9. Default Administrator Credentials

| Parameter | Value |
|---|---|
| **Login URL** | `http://127.0.0.1:5000/admin/login` |
| **Username** | `admin` |
| **Password** | `admin123` |
| **Security** | Hashed via Werkzeug `scrypt` algorithm |

---

## 10. College Project Demonstration Script (Step-by-Step)

To deliver a flawless live presentation in front of professors or external examiners, follow this 3-minute sequence:

### Step 1: Open Three Browser Windows Side-by-Side
1. **Window 1 (Customer Portal)**: `http://127.0.0.1:5000/customer`
2. **Window 2 (Public TV Display)**: `http://127.0.0.1:5000/display`
3. **Window 3 (Admin Control Desk)**: `http://127.0.0.1:5000/admin` *(Log in with `admin` / `admin123`)*

### Step 2: Customer Generates a Token
1. In **Window 1**, enter customer name: `"Rohan Sharma"`.
2. Select department: `"Fee Payment & Accounts"`.
3. Click **"Generate Token Slip"**.
4. **Demonstrate**: 
   - Token card appears immediately with token number (e.g., `Q007`).
   - Position in queue and estimated wait time are calculated dynamically.
   - Click **"Print / Save PDF Slip"** to demonstrate the barcode slip view.

### Step 3: Admin Calls the Token
1. In **Window 3 (Admin)**, see the new token appear in the Waiting list.
2. Click **"Call Next Token"**.
3. **Watch the Magic**:
   - In **Window 2 (Public Display)**, the hero card instantly flashes, the Web Audio chime rings, and the speech synthesizer announces: *"Token Q 0 0 7, please proceed to Counter 1 - General Help"*.
   - In **Window 1 (Customer Portal)**, the customer's card badge updates live from `Waiting` to `Now Serving!`.

### Step 4: Admin Completes Service
1. In **Window 3 (Admin)**, click **"Complete Current"**.
2. **Demonstrate**:
   - The token status transitions to `Completed`.
   - The public screen adds `Q007` to the **Recently Served** list.
   - The customer's card shows *"Service Completed – Thank you!"*.
   - The admin Chart.js graphs update with the completed service duration.

### Step 5: Demonstrate Audit History
1. In the admin table, click the clock icon (<i class="bi bi-clock-history"></i>) on any row.
2. Show the examiners the **Chronological Audit Trail**:  
   `GENERATED` &rarr; `CALLED` &rarr; `RECALLED` &rarr; `COMPLETED`.

---

## 11. Testing & Verification

QueueFlow includes both unit tests and live integration verification.

### Run Unit Tests:
```powershell
python -m unittest tests/test_queueflow.py
```
*Verifies customer token generation, sequential ID ordering, status tracking, admin authentication, queue transitions, skip/cancel, and session reset.*

### Run Live End-to-End Verification:
While `python app.py` is running, execute in another terminal:
```powershell
python verify_live.py
```
*Verifies all 15 HTTP and REST endpoints with real requests.*

---

## 12. Security & Data Integrity Highlights

- **SQL Injection Prevention**: 100% of queries use SQLAlchemy parameterized queries and ORM abstractions.
- **Password Security**: Passwords are never stored in plaintext; salted and hashed via `werkzeug.security.generate_password_hash`.
- **Session Protection**: Flask-Login protects all admin routes with `@login_required`; unauthorized access triggers immediate redirect.
- **Atomic Transactions**: Database operations (`create_token`, `call_next_token`) use explicit transaction commit and rollback handlers to prevent race conditions or duplicate tokens.
- **Privacy Compliance**: The public display screen never shows customer phone numbers, passwords, or personal identity details.

---

## 13. Future Scope

1. **SMS & WhatsApp Alerts**: Integration with Twilio or WhatsApp Business API to send notifications when 2 customers remain ahead.
2. **QR Code Physical Kiosk Scanner**: Scan a printed token QR code at the counter to verify customer presence.
3. **Multi-Language Voice Announcements**: Support for regional languages (Hindi, Tamil, Telugu, Marathi, etc.) in text-to-speech.
4. **Machine Learning Wait Time Prediction**: Use historical service times by time-of-day and staff member for higher accuracy predictions.

---

## 14. Project Credits

**QueueFlow Team – First-Year B.Tech Computer Science and Engineering**  
*Innovation Lab Project – Department of Computer Science & Engineering*  
Technologies: Python, Flask, MySQL, Socket.IO, Bootstrap 5, Chart.js

