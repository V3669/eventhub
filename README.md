# EventHub — Backend API

A Django REST Framework API for a simplified event ticketing platform.

## Table of Contents
- [How to Run the Project](#how-to-run-the-project)
- [API Endpoints](#api-endpoints)
- [Design Decision](#design-decision)
- [Postman Test Screenshots](#postman-test-screenshots)

## How to Run the Project

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd event-hub
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   ```

3. **Activate the virtual environment**
   - On Windows:
     ```bash
     venv\Scripts\activate
     ```
   - On macOS/Linux:
     ```bash
     source venv/bin/activate
     ```

4. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

5. **Apply migrations**
   ```bash
   python manage.py migrate
   ```

6. **Run the development server**
   ```bash
   python manage.py runserver
   ```

7. **Run the test suite**
   ```bash
   pytest
   ```
   or
   ```bash
   python manage.py test
   ```

## API Endpoints

### Event Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/events/` | List all events (supports filtering by `status` and `venue`) |
| POST | `/api/events/` | Create a new event (authentication required) |
| GET | `/api/events/{id}/` | Retrieve a single event |
| PUT | `/api/events/{id}/` | Update an event (authentication required) |
| DELETE | `/api/events/{id}/` | Delete an event (authentication required) |

**Query Parameters for Event List:**
- `status`: Filter by event status (`upcoming`, `ongoing`, `completed`, `cancelled`)
- `venue`: Filter by venue (case-insensitive partial match)

### Reservation Endpoints
| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/reservations/` | List all reservations (supports filtering by `event_id`) |
| POST | `/api/reservations/` | Create a new reservation (authentication required) |
| GET | `/api/reservations/{id}/` | Retrieve a single reservation |
| GET | `/api/reservations/?event_id={id}` | Filter reservations by event |
| POST | `/api/reservations/{id}/cancel/` | Cancel a reservation (authentication required) |

## Design Decision

**Service Layer for Business Logic**

We extracted the core business logic (seat deduction, availability validation, cancellation) into a service layer (`events/services.py`). This decision was made to:

1. **Separate Concerns**: Keep serializers focused on data validation and ViewSets focused on HTTP handling.
2. **Reusability**: The service layer can be reused by other parts of the application (e.g., management commands, other views).
3. **Testability**: Business logic can be unit tested in isolation without the overhead of Django's request/response cycle.
4. **Maintainability**: Changes to business rules (e.g., adding waiting lists) only require modifications in one place.

The service layer uses Django's `transaction.atomic()` and `select_for_update()` to prevent race conditions when multiple users attempt to reserve the last seat concurrently.

## Postman Test Screenshots

Below are the required Postman screenshots demonstrating the key functionality:

### 1. Successful Reservation (201 Created)
![Successful Reservation](postman-tests/Screenshot%20(6).png)

### 2. Overbooking Failure (400 Bad Request)
![Overbooking Failure](postman-tests/Screenshot%20(7).png)

### 3. Successful Cancellation
![Successful Cancellation](postman-tests/Screenshot%20(8).png)

---
*README generated as part of the EventHub backend API assignment.*