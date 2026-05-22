DROP TABLE IF EXISTS bookings;
DROP TABLE IF EXISTS live_tracking;
DROP TABLE IF EXISTS train_schedule;
DROP TABLE IF EXISTS route_stops;
DROP TABLE IF EXISTS routes;
DROP TABLE IF EXISTS passengers;
DROP TABLE IF EXISTS stations;
DROP TABLE IF EXISTS trains;
DROP TABLE IF EXISTS admin_users;

CREATE TABLE admin_users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password TEXT NOT NULL,
    full_name TEXT NOT NULL
);

CREATE TABLE trains (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    train_number TEXT NOT NULL UNIQUE,
    train_name TEXT NOT NULL,
    train_type TEXT NOT NULL,
    total_coaches INTEGER NOT NULL CHECK (total_coaches > 0)
);

CREATE TABLE stations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    station_name TEXT NOT NULL,
    station_code TEXT NOT NULL UNIQUE CHECK (LENGTH(station_code) BETWEEN 2 AND 5),
    city TEXT NOT NULL,
    state TEXT NOT NULL
);

CREATE TABLE passengers (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    passenger_name TEXT NOT NULL,
    age INTEGER NOT NULL CHECK (age BETWEEN 1 AND 120),
    gender TEXT NOT NULL CHECK (gender IN ('Male', 'Female', 'Other')),
    phone TEXT NOT NULL UNIQUE,
    email TEXT NOT NULL UNIQUE
);

CREATE TABLE routes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    route_name TEXT NOT NULL UNIQUE,
    train_id INTEGER NOT NULL,
    source_station_id INTEGER NOT NULL,
    destination_station_id INTEGER NOT NULL,
    FOREIGN KEY (train_id) REFERENCES trains(id) ON DELETE CASCADE,
    FOREIGN KEY (source_station_id) REFERENCES stations(id) ON DELETE CASCADE,
    FOREIGN KEY (destination_station_id) REFERENCES stations(id) ON DELETE CASCADE,
    CHECK (source_station_id <> destination_station_id)
);

CREATE TABLE route_stops (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    route_id INTEGER NOT NULL,
    station_id INTEGER NOT NULL,
    stop_order INTEGER NOT NULL CHECK (stop_order > 0),
    FOREIGN KEY (route_id) REFERENCES routes(id) ON DELETE CASCADE,
    FOREIGN KEY (station_id) REFERENCES stations(id) ON DELETE CASCADE,
    UNIQUE (route_id, station_id),
    UNIQUE (route_id, stop_order)
);

CREATE TABLE train_schedule (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    route_id INTEGER NOT NULL,
    station_id INTEGER NOT NULL,
    stop_order INTEGER NOT NULL CHECK (stop_order > 0),
    arrival_time TEXT NOT NULL,
    departure_time TEXT NOT NULL,
    platform_number INTEGER NOT NULL CHECK (platform_number > 0),
    distance_from_source REAL NOT NULL CHECK (distance_from_source >= 0),
    FOREIGN KEY (route_id) REFERENCES routes(id) ON DELETE CASCADE,
    FOREIGN KEY (station_id) REFERENCES stations(id) ON DELETE CASCADE,
    UNIQUE (route_id, station_id),
    UNIQUE (route_id, stop_order)
);

CREATE TABLE live_tracking (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    train_id INTEGER NOT NULL UNIQUE,
    route_id INTEGER NOT NULL,
    current_station_id INTEGER,
    next_station_id INTEGER,
    status TEXT NOT NULL CHECK (status IN ('On Time', 'Delayed', 'Arriving', 'Departed')),
    delay_minutes INTEGER NOT NULL DEFAULT 0 CHECK (delay_minutes >= 0),
    last_updated TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (train_id) REFERENCES trains(id) ON DELETE CASCADE,
    FOREIGN KEY (route_id) REFERENCES routes(id) ON DELETE CASCADE,
    FOREIGN KEY (current_station_id) REFERENCES stations(id) ON DELETE SET NULL,
    FOREIGN KEY (next_station_id) REFERENCES stations(id) ON DELETE SET NULL
);

CREATE TABLE bookings (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    passenger_id INTEGER NOT NULL,
    train_id INTEGER NOT NULL,
    route_id INTEGER NOT NULL,
    source_station_id INTEGER NOT NULL,
    destination_station_id INTEGER NOT NULL,
    journey_date TEXT NOT NULL,
    seat_number TEXT NOT NULL,
    coach_number TEXT NOT NULL,
    booking_status TEXT NOT NULL CHECK (booking_status IN ('Confirmed', 'Waiting', 'Cancelled')),
    fare_amount REAL NOT NULL CHECK (fare_amount >= 0),
    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (passenger_id) REFERENCES passengers(id) ON DELETE CASCADE,
    FOREIGN KEY (train_id) REFERENCES trains(id) ON DELETE CASCADE,
    FOREIGN KEY (route_id) REFERENCES routes(id) ON DELETE CASCADE,
    FOREIGN KEY (source_station_id) REFERENCES stations(id) ON DELETE CASCADE,
    FOREIGN KEY (destination_station_id) REFERENCES stations(id) ON DELETE CASCADE,
    CHECK (source_station_id <> destination_station_id)
);
