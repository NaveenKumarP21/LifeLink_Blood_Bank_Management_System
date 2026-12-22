# LifeLink – Blood Bank Management System

**Donate Blood. Save Lives.**

LifeLink is a web-based Blood Bank Management System designed to connect blood donors with people who need blood. It provides a simple platform where users can register as donors, request blood, and track their activities, while administrators manage donor verification, blood requests, matching, and blood inventory.

The project is developed using Python Flask, MariaDB, HTML, CSS, and JavaScript, with DevOps tools such as Git, GitHub Actions, and Docker.

## Project Overview

LifeLink aims to make blood donation and blood requests easier, faster, and more organized through a centralized web application.

The system provides separate portals for users and administrators. Users can register, log in, donate blood, request blood, and view their request status. Administrators can manage users, verify donors, process blood requests, approve donor matches, and maintain blood inventory.

## Key Features

### User Features
- User registration and secure login.
- Register as a blood donor.
- Submit blood requests.
- View donation and blood request history.
- Track request and donation status.
- View approved donor matches.
- Receive notifications about request and donation updates.

### Admin Features
- Separate administrator login.
- Admin dashboard with activity statistics.
- Manage registered users.
- View and verify donor registrations.
- Manage incoming blood requests.
- Search and match donors with blood requests.
- Approve or reject donor matches.
- Maintain blood inventory.
- View donation and request history.
- Provide reasons when rejecting applications or requests.

### Donor Matching Workflow

1. A user submits a blood request.
2. A potential donor registers their willingness to donate.
3. The administrator verifies the donor information.
4. The administrator identifies potential matching donors.
5. The donor provides consent to the proposed match.
6. The administrator approves the match.
7. The requester can view the approved donor's contact information.

Donor contact details are shared only after donor consent and administrator approval.

### Blood Inventory Management

LifeLink supports all eight standard blood groups:

- A+
- A-
- B+
- B-
- AB+
- AB-
- O+
- O-

Inventory is updated based on verified donation completion and confirmed blood fulfilment.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web application framework |
| HTML5 | Web page structure |
| CSS3 | Styling and responsive design |
| JavaScript | Frontend interactions |
| MariaDB / MySQL | Database management |
| SQLAlchemy | Database ORM |
| PyMySQL | Database connectivity |
| XAMPP | Local database environment |
| Git | Version control |
| GitHub | Source code management |
| GitHub Actions | Continuous Integration |
| Docker | Application containerization |
| Docker Compose | Multi-container management |
| Render | Deployment configuration |

## Project Structure

```text
LifeLink-Blood-Bank-Management-System/
│
├── app.py
├── config.py
├── security.py
├── requirements.txt
├── README.md
├── .env.example
├── .gitignore
├── .dockerignore
│
├── Dockerfile
├── docker-compose.yml
├── render.yaml
│
├── .github/
│   └── workflows/
│       └── ci.yml
│
├── database/
│   ├── __init__.py
│   ├── init_db.py
│   ├── models.py
│   └── schema.sql
│
├── routes/
│   ├── __init__.py
│   ├── admin.py
│   ├── auth.py
│   ├── helpers.py
│   ├── main.py
│   └── user.py
│
├── templates/
│   ├── base.html
│   ├── index.html
│   ├── error.html
│   ├── auth/
│   ├── user/
│   └── admin/
│
├── static/
│   ├── css/
│   │   └── style.css
│   └── js/
│       └── main.js
│
└── tests/
    └── test_lifelink.py
```

## Installation and Local Setup

### Prerequisites

Install the following software:

- Python 3.12 or later
- Visual Studio Code
- XAMPP
- Git

### Step 1: Clone the Repository

```bash
git clone https://github.com/NaveenKumarP21/LifeLink_Blood_Bank_Management_System.git
```

Open the downloaded project folder in Visual Studio Code.

### Step 2: Start XAMPP

1. Open XAMPP Control Panel.
2. Start Apache (for phpMyAdmin).
3. Start MySQL (MariaDB).
4. Open `http://localhost/phpmyadmin`.

### Step 3: Create Environment File

In the VS Code terminal, execute:

```powershell
copy .env.example .env
```

Configure the `.env` file with your local database and application settings.

Example:

```env
FLASK_ENV=development
SECRET_KEY=your-own-secret-key
WTF_CSRF_ENABLED=true

DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=
DB_NAME=lifelink_db

ADMIN_NAME=LifeLink Administrator
ADMIN_EMAIL=admin@lifelink.local
ADMIN_PASSWORD=your-own-strong-password
```

Replace the example secret key and administrator password with your own values. Configure the database password according to your XAMPP installation.

**Important:** Never upload the actual `.env` file to GitHub.

### Step 4: Create Python Virtual Environment

```powershell
python -m venv venv
```

Activate the environment:

```powershell
.\venv\Scripts\Activate.ps1
```

### Step 5: Install Dependencies

```powershell
pip install -r requirements.txt
```

### Step 6: Initialize Database

```powershell
python database/init_db.py
```

This command creates the database, initializes the required tables, seeds the blood groups, and creates the initial administrator account using the environment settings.

### Step 7: Run the Application

```powershell
python app.py
```

Open the application in your browser:

**http://127.0.0.1:5000**

### Application Login Pages

- Homepage: `http://127.0.0.1:5000/`
- User Login: `http://127.0.0.1:5000/login`
- User Registration: `http://127.0.0.1:5000/register`
- Admin Login: `http://127.0.0.1:5000/admin/login`

## Testing

LifeLink includes automated tests for important application features.

Execute the following command:

```bash
pytest -v
```

The tests use an isolated testing database to verify application functionality.

## DevOps Implementation

### Git and GitHub

Git is used for version control and tracking project changes. GitHub is used to host the source code and maintain the project repository.

### Continuous Integration – GitHub Actions

GitHub Actions is configured to automatically install project dependencies and execute automated tests whenever code is pushed to the main or master branch, or when a pull request is created.

Workflow location:

```text
.github/workflows/ci.yml
```

### Containerization – Docker

Docker is used to package the LifeLink application and its dependencies into a container.

The project includes:

- Dockerfile for building the Flask application image.
- Docker Compose for managing the Flask application and MariaDB database containers.

Run the application using Docker Compose:

```bash
docker compose up --build
```

Open:

`http://localhost:5000`

Docker uses its own MariaDB container and does not require the XAMPP database service. Configure strong environment secrets before using Docker.

### Deployment – Render

The project includes a `render.yaml` configuration file to define the web service, installation command, startup command, environment variables, and health-check endpoint.

Deployment requires a compatible external database and the required environment variables.

## Security Features

- Password hashing using Werkzeug.
- Separate user and administrator authentication.
- Role-based access control.
- CSRF protection for forms.
- Secure session cookie settings.
- Protected user-specific records.
- Donor consent before sharing contact details.
- Environment-based configuration for sensitive credentials.

## Future Enhancements

- Email and SMS notifications.
- Location-based donor discovery.
- Integration with hospital and blood bank services.
- Advanced donor availability management.
- Enhanced reporting and analytics.
- Improved mobile application support.

## Project Disclaimer

LifeLink is an academic project developed to demonstrate web application development, database management, and DevOps practices. Donor matching in this application is preliminary. Actual blood group compatibility, eligibility, testing, and transfusion decisions must always be verified by qualified healthcare professionals and authorized blood banks.

## Author

**Naveen Kumar P**

**Project:** LifeLink – Blood Bank Management System

**Department:** Computer Science and Engineering

**Project Type:** DevOps Mini Project – 5th Semester

---

**LifeLink – Donate Blood. Save Lives.**