-- 1. Delayed trains
SELECT
    t.train_number,
    t.train_name,
    lt.status,
    lt.delay_minutes
FROM live_tracking lt
JOIN trains t ON t.id = lt.train_id
WHERE lt.delay_minutes > 0
ORDER BY lt.delay_minutes DESC;

-- 2. Trains between source and destination stations
SELECT
    t.train_number,
    t.train_name,
    r.route_name,
    src.station_name AS source_station,
    dest.station_name AS destination_station
FROM routes r
JOIN trains t ON t.id = r.train_id
JOIN stations src ON src.id = r.source_station_id
JOIN stations dest ON dest.id = r.destination_station_id
WHERE src.station_code = 'NDLS' AND dest.station_code = 'MAS';

-- 3. Station-wise schedules
SELECT
    s.station_name,
    s.station_code,
    t.train_name,
    ts.arrival_time,
    ts.departure_time,
    ts.platform_number
FROM train_schedule ts
JOIN stations s ON s.id = ts.station_id
JOIN routes r ON r.id = ts.route_id
JOIN trains t ON t.id = r.train_id
WHERE s.station_code = 'BPL'
ORDER BY ts.arrival_time;

-- 4. Booking details
SELECT
    b.id AS booking_id,
    p.passenger_name,
    t.train_name,
    b.journey_date,
    b.coach_number,
    b.seat_number,
    b.booking_status,
    b.fare_amount
FROM bookings b
JOIN passengers p ON p.id = b.passenger_id
JOIN trains t ON t.id = b.train_id
ORDER BY b.created_at DESC;

-- 5. Live tracking information
SELECT
    t.train_number,
    t.train_name,
    current_station.station_name AS current_station,
    next_station.station_name AS next_station,
    lt.status,
    lt.delay_minutes,
    lt.last_updated
FROM live_tracking lt
JOIN trains t ON t.id = lt.train_id
LEFT JOIN stations current_station ON current_station.id = lt.current_station_id
LEFT JOIN stations next_station ON next_station.id = lt.next_station_id
ORDER BY lt.last_updated DESC;
