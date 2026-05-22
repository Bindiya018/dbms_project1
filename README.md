# Smart Railway Tracking and Management System

Smart Railway Tracking and Management System is a full-stack DBMS mini project built with Flask, SQLite, HTML, CSS, and JavaScript. It is designed for college demonstrations with a clean railway-themed dashboard, normalized database structure, CRUD modules, live tracking simulation, and booking workflows.

## Features

- Admin login with session-based authentication
- Train, station, route, schedule, passenger, and booking management
- Live train tracking simulation with JavaScript status updates
- Railway-themed responsive dashboard with analytics cards
- Search-enabled tables for easier demo navigation
- Ticket generation page for booking output
- Ready-to-run SQLite schema, sample data, and SQL query collection

## Project Structure

```text
Smart Railway Tracking and Management System/
|-- app.py
|-- init_db.py
|-- validate_db.py
|-- railway.db
|-- schema.sql
|-- sample_data.sql
|-- sample_queries.sql
|-- requirements.txt
|-- README.md
|-- static/
|   |-- css/style.css
|   `-- js/app.js
`-- templates/
    |-- base.html
    |-- login.html
    |-- dashboard.html
    |-- trains.html
    |-- stations.html
    |-- routes.html
    |-- schedules.html
    |-- tracking.html
    |-- passengers.html
    |-- bookings.html
    |-- ticket.html
    `-- sql_queries.html
```

## Setup Instructions

1. Create a virtual environment:

   ```bash
   python -m venv venv
   ```

2. Activate the virtual environment:

   ```bash
   venv\Scripts\activate
   ```

3. Install dependencies:

   ```bash
   pip install -r requirements.txt
   ```

4. Initialize or reset the database:

   ```bash
   python init_db.py
   ```

5. Optionally validate the database integrity:

   ```bash
   python validate_db.py
   ```

6. Run the Flask app:

   ```bash
   python app.py
   ```

7. Open the browser:

   [http://127.0.0.1:5000](http://127.0.0.1:5000)

## Demo Login

- Username: `admin`
- Password: `admin123`

## Database Design and Normalization

The project uses SQLite with normalized tables and relationships:

- `trains`: stores master train details
- `stations`: stores station identity and location details
- `routes`: connects a train with source and destination stations
- `route_stops`: stores ordered intermediate stops for each route
- `train_schedule`: stores arrival, departure, platform, and distance details
- `live_tracking`: stores current movement status of trains
- `passengers`: stores passenger profile data
- `bookings`: stores journey and seat allocation details
- `admin_users`: stores admin login credentials for demo purposes

This structure is close to 3NF because repeated route-stop values are separated into `route_stops`, booking details reference master tables through foreign keys, and schedule data is route-specific instead of being duplicated inside train records.

## Extra Reliability Features

- `init_db.py` creates or resets the SQLite database with schema and sample data in one command
- `validate_db.py` checks required tables, foreign keys, and route-stop consistency
- Route creation now automatically stores the source station as the first stop and destination station as the last stop
- Intermediate station selection is still supported, but the route order stays logically consistent for demo output

## ER Diagram Explanation

You can explain the ER model in the demo using these relationships:

- One `train` can have many `routes`
- One `route` can have many `route_stops`
- One `station` can appear in many `route_stops`
- One `route` can have many `train_schedule` rows
- One `train` can have one active `live_tracking` row in this demo design
- One `passenger` can have many `bookings`
- One `booking` belongs to one train, one route, one source station, and one destination station

Suggested entities for drawing the ER diagram:

- `TRAINS (id, train_number, train_name, train_type, total_coaches)`
- `STATIONS (id, station_name, station_code, city, state)`
- `ROUTES (id, route_name, train_id, source_station_id, destination_station_id)`
- `ROUTE_STOPS (id, route_id, station_id, stop_order)`
- `TRAIN_SCHEDULE (id, route_id, station_id, stop_order, arrival_time, departure_time, platform_number, distance_from_source)`
- `LIVE_TRACKING (id, train_id, route_id, current_station_id, next_station_id, status, delay_minutes, last_updated)`
- `PASSENGERS (id, passenger_name, age, gender, phone, email)`
- `BOOKINGS (id, passenger_id, train_id, route_id, source_station_id, destination_station_id, journey_date, seat_number, coach_number, booking_status, fare_amount, created_at)`

## SQL Queries Included

The file `sample_queries.sql` includes ready-made queries for:

- delayed trains
- trains between stations
- station-wise schedules
- booking details
- live tracking information

## Notes for Presentation

- Start from the dashboard to show analytics
- Use the tracking page to demonstrate live movement simulation
- Open the SQL queries page to explain DBMS concepts
- Show the ticket page after creating a booking for a practical workflow demo
- Run `python validate_db.py` before the demo if you want to show that the database passes integrity checks

## Render Deployment

You can deploy this project on Render as a simple Flask web service.

1. Upload this project to GitHub
2. Login to Render and click `New +` -> `Blueprint`
3. Select your GitHub repository
4. Render will read `render.yaml` automatically
5. Deploy the service

Important note:

- This project uses SQLite, so on Render it is best for demo use only
- SQLite data on Render can be lost when the service is rebuilt or restarted because the filesystem is not persistent on the free setup
- The `startCommand` runs `init_db.py` before starting the app, so demo data is recreated on each deploy
