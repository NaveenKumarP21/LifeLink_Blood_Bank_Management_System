# LifeLink – Blood Bank Management System

**Donate Blood. Save Lives.**

## Live Application

**Website:** [LifeLink – Live Demo](https://lifelink-blood-bank-management-system-nemd.onrender.com)

LifeLink is a web-based Blood Bank Management System developed using Python Flask. It connects voluntary blood donors with patients and hospitals through an admin-verified, consent-first workflow.

The application provides donor registration, blood requests, donor matching, administrative management, notifications and blood inventory tracking.

## Key Features

### User Features

- User registration and secure login.
- Register as a voluntary blood donor.
- Submit blood requests.
- View request and donation history.
- Track request status.
- Receive notifications.
- Donor contact privacy protection.

### Admin Features

- Separate administrator login.
- Admin dashboard.
- Manage registered users and donors.
- Verify or reject donor registrations.
- Review and manage blood requests.
- Match donors with blood requests.
- Obtain donor consent before sharing contact information.
- Manage blood inventory.
- Maintain donation and inventory history.

### Blood Inventory

Supports all eight standard blood groups:

- A+
- A-
- B+
- B-
- AB+
- AB-
- O+
- O-

Inventory is updated only after verified donations or confirmed fulfilment.

## Technologies Used

| Category | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, Flask |
| Database | MariaDB / MySQL, PostgreSQL |
| ORM | Flask-SQLAlchemy |
| Local Database | XAMPP |
| Version Control | Git |
| Repository | GitHub |
| CI/CD | GitHub Actions |
| Containerization | Docker |
| Container Management | Docker Compose |
| Production Server | Gunicorn |
| Cloud Deployment | Render |
| Testing | Pytest |

## Project Architecture

The application follows a containerized web application architecture.

1. Users access the application through a web browser.
2. Flask handles application routes and business logic.
3. SQLAlchemy manages database operations.
4. PostgreSQL stores production application data.
5. Docker packages the application and its dependencies.
6. GitHub Actions runs automated tests.
7. Render builds and hosts the Dockerized application.

## Project Structure

```text
LifeLink_Blood_Bank_Management_System/
│
├── app.py
├── config.py
├── security.py
├── requirements.txt
├── README.md
├── Dockerfile
├── docker-compose.yml
├── render.yaml
│
├── database/
│   ├── __init__.py
│   ├── init_db.py
│   ├── models.py
│   └── schema.sql
│
├── routes/
│   ├── admin.py
│   ├── auth.py
│   ├── helpers.py
│   ├── main.py
│   └── user.py
│
├── templates/
│
├── static/
│   ├── css/
│   └── js/
│
├── tests/
│   └── test_lifelink.py
│
└── .github/
    └── workflows/
        └── ci.yml
```

## Local Installation and Setup

### Prerequisites

- Python 3.12 or later.
- Git.
- XAMPP.
- Visual Studio Code.

### Step 1: Clone the Repository

```bash
git clone https://github.com/NaveenKumarP21/LifeLink_Blood_Bank_Management_System.git

cd LifeLink_Blood_Bank_Management_System
```

### Step 2: Create a Virtual Environment

```bash
python -m venv venv
```

Activate it on Windows:

```powershell
venv\Scripts\activate
```

### Step 3: Install Dependencies

```bash
pip install -r requirements.txt
```

### Step 4: Configure XAMPP Database

1. Open XAMPP Control Panel.
2. Start MySQL (MariaDB).
3. Open phpMyAdmin.
4. Create a database named `lifelink_db`.

### Step 5: Configure Environment Variables

Create a `.env` file in the project root using `.env.example` as a reference.

Configure the local database connection and secure application credentials.

Do not upload `.env` or private credentials to GitHub.

### Step 6: Initialize the Database

```bash
python database/init_db.py
```

### Step 7: Run the Application

```bash
python app.py
```

Open the application:

http://127.0.0.1:5000

## Docker Setup

LifeLink supports containerized execution using Docker and Docker Compose.

### Build and Start Containers

```bash
docker compose up --build -d
```

### Check Running Containers

```bash
docker compose ps
```

### View Application Logs

```bash
docker compose logs -f web
```

### Stop Containers

```bash
docker compose down
```

The local Docker application is available at:

http://localhost:5001

## CI/CD Using GitHub Actions

GitHub Actions is configured to automate application testing whenever code is pushed to the main branch or a pull request is created.

The CI workflow performs the following tasks:

1. Checks out the repository.
2. Sets up Python.
3. Installs project dependencies.
4. Executes automated tests using Pytest.
5. Reports the test results.

Workflow location:

`.github/workflows/ci.yml`

## Automated Testing

The project includes automated tests covering:

- Homepage and health endpoint.
- User registration and login.
- Admin login and restricted admin signup.
- Unauthorized access protection and CSRF.
- Donor matching, consent and inventory workflow.
- Blood request approval and rejection.

Run tests using:

```bash
pytest -v
```

**Latest test result:** 6 tests passed.

## Cloud Deployment Using Render

LifeLink is successfully deployed on Render using Docker and PostgreSQL.

**Live Application URL:**

[https://lifelink-blood-bank-management-system-nemd.onrender.com](https://lifelink-blood-bank-management-system-nemd.onrender.com)

### Deployment Configuration

- Hosting Platform: Render.
- Runtime: Docker.
- Application Server: Gunicorn.
- Production Database: PostgreSQL.
- Source Code: GitHub.
- Deployment Branch: main.
- Compute Plan: Free.

### Deployment Process

1. Push project changes to GitHub.
2. Connect the GitHub repository to Render.
3. Configure the Docker runtime.
4. Create a PostgreSQL database.
5. Configure environment variables.
6. Build the Docker image.
7. Initialize the production database.
8. Start the Flask application using Gunicorn.

Render automatically deploys new changes when automatic deployment is enabled.

## Security Features

- Password hashing.
- Secure session handling.
- Environment-based secret configuration.
- Protected administrator access.
- Donor consent before contact sharing.
- Admin verification of donor registrations and requests.
- Sensitive environment files excluded from Git.

## Important Medical Disclaimer

LifeLink provides preliminary donor matching and blood inventory management. Final blood group compatibility, cross-matching and donor eligibility must always be confirmed by qualified medical professionals and authorized blood banks.

## Future Enhancements

- Email and SMS notifications.
- Location-based donor discovery.
- Advanced blood availability analytics.
- Hospital and blood bank integration.
- Improved reporting and dashboard analytics.

## Author

**Naveen Kumar P**

GitHub: [https://github.com/NaveenKumarP21](https://github.com/NaveenKumarP21)

Project: LifeLink – Blood Bank Management System

**Donate Blood. Save Lives.**