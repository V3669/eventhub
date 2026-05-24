# EventHub — Backend API

A Django REST Framework backend for a simplified event-ticketing platform.

---

## How to Run

### 1. Create and activate a virtual environment

```bash
python -m venv venv
# Windows
venv\Scripts\activate
# macOS / Linux
source venv/bin/activate
```

### 2. Install dependencies

```bash
pip install -r requirements.txt
```

### 3. Run migrations

```bash
python manage.py migrate
```

### 4. Create a superuser (to obtain a JWT token)

```bash
python manage.py createsuperuser
```

### 5. Start the development server

```bash
python manage.py runserver
```

The API is available at `http://127.0.0.1:8000/api/`.

---

## Authentication

All write operations on events, and all reservation operations, require a JWT Bearer token.

### Obtain a token

```
POST /api/token/
{
  "username": "your_username",
  "password": "your_password"
}
```

Returns `access` and `refresh` tokens. Include the access token in subsequent requests:

```
Authorization: Bearer <access_token>
```

### Refresh a token

```
POST /api/token/refresh/
{ "refresh": "<refresh_token>" }
```

---

## API Endpoints

### Event Endpoints

| Method | URL | Auth Required | Description |
|--------|-----|:---:|-------------|
| GET | `/api/events/` | No | List all events |
| POST | `/api/events/` | Yes | Create a new event |
| GET | `/api/events/{id}/` | No | Retrieve a single event |
| PUT | `/api/events/{id}/` | Yes | Update an event |
| PATCH | `/api/events/{id}/` | Yes | Partial update an event |
| DELETE | `/api/events/{id}/` | Yes | Delete an event |
| GET | `/api/events/?status=upcoming` | No | Filter by status |
| GET | `/api/events/?venue=mumbai` | No | Filter by venue (case-insensitive) |

### Reservation Endpoints

| Method | URL | Auth Required | Description |
|--------|-----|:---:|-------------|
| GET | `/api/reservations/` | Yes | List all reservations |
| POST | `/api/reservations/` | Yes | Create a reservation |
| GET | `/api/reservations/{id}/` | Yes | Retrieve a reservation |
| GET | `/api/reservations/?event_id=1` | Yes | Filter by event |
| POST | `/api/reservations/{id}/cancel/` | Yes | Cancel a reservation |

---

## Sample Requests

### Create an event

```json
POST /api/events/
{
  "title": "PyCon India 2025",
  "venue": "NIMHANS Convention Centre, Bangalore",
  "date": "2025-09-20",
  "total_seats": 500,
  "available_seats": 500,
  "status": "upcoming"
}
```

### Reserve seats

```json
POST /api/reservations/
{
  "event": 1,
  "attendee_name": "Priya Sharma",
  "attendee_email": "priya@example.com",
  "seats_reserved": 2
}
```

**201 Created:**
```json
{
  "id": 1,
  "event": 1,
  "attendee_name": "Priya Sharma",
  "attendee_email": "priya@example.com",
  "seats_reserved": 2,
  "status": "confirmed",
  "created_at": "2025-09-20T10:00:00Z"
}
```

**400 Overbooking:**
```json
{ "non_field_errors": ["Only 1 seat(s) available."] }
```

### Cancel a reservation

```
POST /api/reservations/1/cancel/
```

No request body needed. Returns the updated reservation with `"status": "cancelled"`.

---

## Running Tests

```bash
pytest
```

To see detailed output:

```bash
pytest -v
```

---

## Design Decision: Service Layer for Business Logic

Business rules — seat deduction, availability checks, cancellation, and atomicity — are isolated in `ReservationService` rather than embedded in serializers or views.

This follows the **Single Responsibility Principle**:
- **Serializers** validate data shape.
- **ViewSets** translate between HTTP and Python.
- **ReservationService** owns the domain rules.

The service uses `transaction.atomic()` combined with `select_for_update()` to lock the Event row during each reservation write. This prevents the classic **double-booking race condition** where two concurrent requests both pass the seat-availability check before either has committed its deduction.

The service also inherits from an abstract base class (`AbstractReservationService`), which satisfies the **Open/Closed Principle** — new booking strategies (e.g. waiting-list, group allocation) can be added as subclasses without modifying the existing ViewSets or the abstract interface.
