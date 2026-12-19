<div align="center">
<img src="frontend/public/branding/logo.svg" width="100" alt="Jadwal logo">

# Jadwal

**Optimizing Order**

### Constraint-Driven Academic Timetable Optimization System

An intelligent academic scheduling platform powered by Simulated Annealing.

![Python](https://img.shields.io/badge/Python-3776AB?logo=python&logoColor=white)
![Django](https://img.shields.io/badge/Django-092E20?logo=django)
![React](https://img.shields.io/badge/React-20232A?logo=react)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-4169E1?logo=postgresql&logoColor=white)
![Vite](https://img.shields.io/badge/Vite-646CFF?logo=vite&logoColor=white)
</div>

## Overview

Jadwal is a constraint-driven academic timetable optimization platform developed to address the complexity of university lecture scheduling. Originally developed as a final-year Computer Science project at Gombe State University, it combines academic resource management, role-based access control and mathematical optimization while retaining institutional oversight and approval.

## Core Features

- Automated timetable generation using Simulated Annealing.
- Incremental energy evaluation and live generation progress through API polling.
- Hard and soft scheduling constraint evaluation.
- Faculty, department, academic cohort and student group management.
- General, course-specific and practical student groups.
- Course and venue submission and approval workflows.
- Academic session and semester-aware scheduling.
- Draft generation and controlled timetable publication.
- Department and level-specific timetable views.
- Student access to published timetables.
- Branded PDF exports with dynamic academic metadata and descriptive filenames.
- CSV-based academic resource imports.
- JWT authentication with refresh token rotation.
- Responsive institutional user interface.

## User Roles

| Role | Responsibilities |
| --- | --- |
| Super Administrator | User management and system administration |
| Timetable Officer | Resource approval, optimization and publication |
| Department | Course and venue submissions, departmental timetables |
| Student | Published timetable access and PDF downloads |

## Optimization Engine

Jadwal uses Simulated Annealing, a probabilistic optimization algorithm that explores complex solution spaces. The engine generates an initial timetable and iteratively modifies lecture assignments to minimize constraint violations. Incremental energy evaluation updates affected constraint contributions instead of recalculating the entire timetable for every candidate modification.

### Hard Constraints

- Venue occupancy conflicts.
- Student cohort or group scheduling conflicts.
- Venue eligibility.
- Faculty break periods.
- Permitted lecture hours.

### Soft Constraints

- Venue capacity.
- Same-day split lectures.
- Saturday lectures.

The engine prioritizes solutions with fewer hard constraint violations and lower overall energy.

### Generation Progress

The generation interface reports actual iteration count, optimization progress, temperature, best energy score, hard and soft constraint violations, elapsed time and generated session count.

## Local Performance

| Metric | Observed result |
| --- | ---: |
| Approved courses scheduled | 172 |
| Generated timetable records | 378 |
| Optimization iterations | 61,259 |
| Reported hard conflicts | 0 |
| Reported soft conflicts | 0 |
| Final energy | 0 |
| Optimization time | 7.03 seconds |

These results represent one observed local development run, not a guaranteed benchmark. Execution time and solution quality depend on dataset size, constraint configuration, hardware and randomized optimization decisions.

## Architecture

```mermaid
flowchart TD
    U[System Users] --> F[React Frontend]
    F -->|REST API / JWT| B[Django Backend]
    B --> A[Authentication and Authorization]
    B --> M[Academic Resource Management]
    B --> G[Generation Job Management]
    G --> E[Simulated Annealing Engine]
    E --> C[Incremental Constraint Evaluation]
    B --> D[(Database)]
    G --> D
    F -->|Progress Polling| G
    F --> P[PDF Export]
```

## Technology Stack

| Layer | Technology |
| --- | --- |
| Frontend | React, Vite, Tailwind CSS |
| Backend | Python, Django |
| API | Django REST Framework |
| Authentication | Simple JWT |
| Local Database | SQLite |
| Production Database | PostgreSQL |
| Optimization | Simulated Annealing |
| HTTP Client | Axios |
| PDF Generation | jsPDF, jsPDF-AutoTable |
| Application Server | Gunicorn |
| Static Files | WhiteNoise |

## Timetable Lifecycle

```mermaid
flowchart LR
    A[Resource Submission] --> B[Officer Review]
    B --> C[Approved Resources]
    C --> D[Optimization]
    D --> E[Draft Timetable]
    E --> F[Officer Review]
    F --> G[Publication]
    G --> H[Department and Student Access]
```

Existing published timetables remain available while new drafts are generated.

## PDF Export

Landscape academic timetable documents include institutional headers, academic session and semester information, department and level information, Jadwal branding, draft identification and page numbering.

Example filenames:

```text
Jadwal-COS-400L-2026-2027-S1.pdf
Jadwal-COS-AllLevels-2026-2027-S1.pdf
Jadwal-Master-AllLevels-2026-2027-S1.pdf
Jadwal-Master-AllLevels-2026-2027-S1-Draft.pdf
```

## Project Structure

```text
TimeTable/
├── backend/
│   ├── core/
│   ├── scheduler/
│   ├── manage.py
│   └── requirements.txt
├── frontend/
│   ├── public/branding/
│   ├── src/
│   │   ├── api/
│   │   ├── components/
│   │   ├── context/
│   │   ├── pages/
│   │   └── utils/
│   └── package.json
└── README.md
```

## Local Development

Install Git, Python and Node.js versions compatible with the project dependencies, and npm.

```bash
git clone -b refactor/jadwal-v2 https://github.com/majibrin/TimeTable.git
cd TimeTable/backend
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Configure `backend/.env`:

```env
DEBUG=True
SECRET_KEY=replace-with-a-secure-generated-key
ALLOWED_HOSTS=localhost,127.0.0.1
DATABASE_URL=
CORS_ALLOWED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
CSRF_TRUSTED_ORIGINS=http://localhost:5173,http://127.0.0.1:5173
```

An empty database URL uses SQLite in local development mode. On Termux, if the PostgreSQL binary driver cannot be installed, install the remaining requirements for SQLite-only development using `grep -v '^psycopg' requirements.txt | python -m pip install -r /dev/stdin` instead.

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Configure academic sessions, an active semester and academic resources before generating a timetable.

In another terminal, from the repository root:

```bash
cd frontend
npm install
cp .env.example .env
```

Configure `frontend/.env`:

```env
VITE_API_URL=http://127.0.0.1:8000
```

```bash
npm run dev
```

### Testing

From the backend directory:

```bash
python manage.py test scheduler
```

From the frontend directory:

```bash
npm run build
```

## Deployment Architecture

| Service | Responsibility |
| --- | --- |
| Vercel | React frontend hosting |
| Render | Django backend hosting |
| Neon | Managed PostgreSQL database |

```mermaid
flowchart LR
    U[Browser] --> V[Vercel - React]
    V -->|HTTPS REST API| R[Render - Django]
    R -->|PostgreSQL over TLS| N[(Neon Database)]
```

Production deployment and verification are pending.

## Current Limitations

- Generation currently uses an in-process background thread. Durable production job execution and interrupted-job recovery require further work.
- Student group conflict detection depends on the available group membership representation.
- Lecturer assignment and availability management are outside the project scope.
- Venue capacity is currently treated as a soft optimization constraint.
- Dense master PDF timetables need improved pagination and repeated day labels.
- Full regression testing of the latest optimization and publication changes remains pending.

## Roadmap

- [x] Academic resource management
- [x] Role-based authentication
- [x] Simulated Annealing optimization
- [x] Incremental energy evaluation
- [x] Live generation progress
- [x] Draft and publication workflow
- [x] Jadwal visual identity
- [x] Dynamic academic PDF export
- [ ] Production-safe background generation
- [ ] Render, Neon and Vercel deployment
- [ ] Production integration testing
- [ ] Progressive Web App support
- [ ] Portfolio screenshots and demonstration

## Security

Environment variables and credentials must not be committed. Production installations should use HTTPS, restricted CORS origins, secure secret keys, strong administrator passwords and PostgreSQL. Public demonstrations should use synthetic academic data and must not expose privileged credentials.

## Author

**M. A. Jibrin** — Computer Science Graduate | Software Developer

GitHub: [@majibrin](https://github.com/majibrin)

---

<div align="center">

**Jadwal — Optimizing Order**

Constraint-driven scheduling. Intelligent optimization.

</div>
