# TrekSphere - Trekking Management Application

TrekSphere is a Flask-based web application designed to coordinate trekking events, bookings, trek staff (guides), and trekker registrations. It features role-based access control, interactive charts, file uploads, booking capacity management, session-based history, and advanced filters.

---

## Key Features

### 👤 Role-Based Portals & Authentication
- **Admin**: Create and edit trek packages, manage hiker accounts, approve or reject pending staff registrations, and review global platform analytics.
- **Trek Staff (Guides)**: View assigned treks, manage slots, view participant check-in lists, and update participant booking statuses.
- **Trekkers (Hikers)**: Browse upcoming treks, filter by region and month, sort by difficulty/duration, book slot requests, view detailed itineraries, and confirm cancellations.

### 📊 Rich Dashboard Analytics (Chart.js)
- **Admin**: Charts showing treks by difficulty, booking status breakdowns, and user role distribution.
- **Staff**: Charts for bookings per trek and overall slot utilization.
- **Trekker**: Personal metrics on booking statuses and difficulty experience levels.

### 🖼️ File Uploads
- Admins can upload high-resolution cover images for treks. Uploads are processed securely, generating unique filenames to prevent overwrite collisions.

### 🕒 Smart Slot & Deadline Logic
- Automatic status transitions: Treks auto-close registrations when capacity reaches 100% and automatically reopen if a trekker cancels.
- Prevents signups if the booking deadline (configured in IST) has expired.

### 🎒 Trekker Workspace Features
- **Recently Viewed Treks**: Track recently browsed treks dynamically via session storage.
- **Upcoming Trek Alert**: A prominent dashboard banner warns hikers if their next trek starts within the next 7 days.
- **Cancel Booking Modal**: A premium Bootstrap modal confirms slot cancellation requests instead of generic browser alerts.

---

## Project Structure

```text
trek-app-mad1/
│
├── run.py                 # Application entry point
├── config.py              # Configuration profiles (Dev vs Prod)
├── requirements.txt       # Dependencies list
├── .env.example           # Reference environment variables
│
└── app/
    ├── __init__.py        # Flask app factory & seeding setup
    │
    ├── models/            # SQLAlchemy Database Models
    │   ├── __init__.py
    │   ├── user.py        # Hiker / Admin fields and password hashing
    │   ├── trek.py        # Trek metadata, dates, and capacities
    │   ├── booking.py     # Unique relation constraints and states
    │   └── staff_profile.py # Guide profiles (experience, bio, certs)
    │
    ├── routes/            # Blueprint Route Handlers
    │   ├── __init__.py
    │   ├── auth.py        # Login, logout, registration and last_login tracker
    │   ├── admin.py       # Admin controls and stats
    │   ├── staff.py       # Staff dashboards and participant lists
    │   ├── user.py        # Trekker search, filters, booking, and session history
    │   └── api.py         # Swagger API documentation routes
    │
    ├── static/            # Static Assets
    │   ├── css/style.css  # Core design styling
    │   ├── uploads/treks/ # Hiker uploaded cover images
    │   └── images/        # Logo and placeholder graphics
    │
    └── templates/         # Jinja2 Layout Templates
        ├── layouts/       # Base HTML grids and navbar offcanvases
        ├── admin/         # Admin forms and records
        ├── staff/         # Staff dashboard and checklists
        └── user/          # Hiker booking, details and profile edit views
```

---

## Database Schema

The SQLite database (`instance/database.db`) uses the following table structures:

### `users` Table
- `id` (Integer, Primary Key)
- `name` (String, 100)
- `email` (String, 120, Unique)
- `password_hash` (String, 255)
- `role` (String, 20) - `admin`, `staff`, or `trekker`
- `is_active` (Boolean, Default True)
- `last_login` (DateTime, Nullable)
- `contact` (String, 20)
- `blood_group` (String, 10)
- `emergency_contact_name` (String, 100)
- `emergency_contact_phone` (String, 20)
- `medical_conditions` (Text)

### `staff_profiles` Table
- `id` (Integer, Primary Key)
- `user_id` (Integer, Foreign Key `users.id`, Unique)
- `contact` (String, 20)
- `status` (String, 20) - `Pending`, `Approved`, `Rejected`
- `experience_years` (Integer)
- `certifications` (Text)
- `bio` (Text)
- `emergency_contact` (String, 100)

### `treks` Table
- `id` (Integer, Primary Key)
- `name` (String, 100)
- `location` (String, 100)
- `difficulty` (String, 20) - `Easy`, `Medium`, `Hard`
- `duration` (Integer) - In days
- `total_slots` (Integer, Default 15)
- `available_slots` (Integer)
- `image_filename` (String, 255) - Reference path in upload folder
- `start_date` (Date)
- `end_date` (Date)
- `status` (String, 20) - `Pending`, `Approved`, `Open`, `Closed`, `Ongoing`, `Completed`
- `assigned_staff_id` (Integer, Foreign Key `users.id`)
- `booking_deadline` (DateTime, Nullable)
- `notes` (Text) - Itinerary details

### `bookings` Table
- `id` (Integer, Primary Key)
- `user_id` (Integer, Foreign Key `users.id`)
- `trek_id` (Integer, Foreign Key `treks.id`)
- `booking_date` (DateTime)
- `status` (String, 20) - `Booked`, `Cancelled`
- `payment_status` (String, 20)
- *Constraint*: Unique combination of `user_id` and `trek_id` prevents duplicate active check-ins.


### ER Diagram
![ER Diagram](app/static/images/ER_Diagram.png) 

---

## Installation & Setup

1. **Clone and Enter Directory**:
   ```bash
   cd trek-app-mad1
   ```

2. **Set Up Python Virtual Environment**:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   ```

3. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

4. **Environment Variables**:
   Create a `.env` file in the root directory (based on `.env.example`):
   ```env
   SECRET_KEY="development-secret-key"
   ADMIN_PASSWORD="admin123"
   FLASK_ENV="development"
   ```

5. **Start Flask Server**:
   ```bash
   python run.py
   ```
   Open `http://127.0.0.1:5000` in your web browser.

---
