INSERT INTO admin_users (username, password, full_name) VALUES
('admin', 'admin123', 'Railway Control Admin');

INSERT INTO trains (train_number, train_name, train_type, total_coaches) VALUES
('12001', 'Shatabdi Express', 'Superfast', 18),
('12951', 'Rajdhani Connect', 'Rajdhani', 22),
('12627', 'Karnataka Corridor', 'Express', 20),
('16345', 'Coastal Tracker', 'Mail', 16);

INSERT INTO stations (station_name, station_code, city, state) VALUES
('New Delhi', 'NDLS', 'New Delhi', 'Delhi'),
('Agra Cantt', 'AGC', 'Agra', 'Uttar Pradesh'),
('Bhopal Junction', 'BPL', 'Bhopal', 'Madhya Pradesh'),
('Nagpur Junction', 'NGP', 'Nagpur', 'Maharashtra'),
('Secunderabad', 'SC', 'Hyderabad', 'Telangana'),
('Bengaluru City', 'SBC', 'Bengaluru', 'Karnataka'),
('Chennai Central', 'MAS', 'Chennai', 'Tamil Nadu'),
('Howrah Junction', 'HWH', 'Kolkata', 'West Bengal');

INSERT INTO routes (route_name, train_id, source_station_id, destination_station_id) VALUES
('Delhi to Bengaluru Business Route', 1, 1, 6),
('Delhi to Chennai Capital Route', 2, 1, 7),
('Bengaluru to Kolkata Commerce Route', 3, 6, 8),
('Hyderabad to Chennai Coastal Route', 4, 5, 7);

INSERT INTO route_stops (route_id, station_id, stop_order) VALUES
(1, 1, 1), (1, 2, 2), (1, 3, 3), (1, 4, 4), (1, 6, 5),
(2, 1, 1), (2, 3, 2), (2, 5, 3), (2, 7, 4),
(3, 6, 1), (3, 5, 2), (3, 7, 3), (3, 8, 4),
(4, 5, 1), (4, 4, 2), (4, 7, 3);

INSERT INTO train_schedule (route_id, station_id, stop_order, arrival_time, departure_time, platform_number, distance_from_source) VALUES
(1, 1, 1, '06:00', '06:15', 1, 0),
(1, 2, 2, '08:10', '08:20', 2, 195),
(1, 3, 3, '11:30', '11:40', 3, 708),
(1, 4, 4, '15:10', '15:20', 4, 1060),
(1, 6, 5, '22:00', '22:15', 5, 2380),
(2, 1, 1, '07:00', '07:20', 6, 0),
(2, 3, 2, '12:20', '12:30', 2, 700),
(2, 5, 3, '18:00', '18:15', 4, 1560),
(2, 7, 4, '23:45', '23:55', 1, 2180),
(3, 6, 1, '05:45', '06:00', 7, 0),
(3, 5, 2, '11:00', '11:10', 3, 570),
(3, 7, 3, '17:40', '17:50', 5, 1260),
(3, 8, 4, '23:20', '23:35', 6, 1960),
(4, 5, 1, '09:15', '09:25', 2, 0),
(4, 4, 2, '13:15', '13:25', 4, 500),
(4, 7, 3, '19:10', '19:20', 3, 910);

INSERT INTO live_tracking (train_id, route_id, current_station_id, next_station_id, status, delay_minutes) VALUES
(1, 1, 2, 3, 'On Time', 0),
(2, 2, 3, 5, 'Delayed', 18),
(3, 3, 5, 7, 'Arriving', 4),
(4, 4, 4, 7, 'Departed', 0);

INSERT INTO passengers (passenger_name, age, gender, phone, email) VALUES
('Aarav Mehta', 21, 'Male', '9876500011', 'aarav@example.com'),
('Sneha Reddy', 22, 'Female', '9876500022', 'sneha@example.com'),
('Vikram Das', 24, 'Male', '9876500033', 'vikram@example.com'),
('Priya Nair', 23, 'Female', '9876500044', 'priya@example.com');

INSERT INTO bookings (
    passenger_id, train_id, route_id, source_station_id, destination_station_id,
    journey_date, seat_number, coach_number, booking_status, fare_amount
) VALUES
(1, 1, 1, 1, 6, '2026-05-25', '21', 'C1', 'Confirmed', 1850),
(2, 2, 2, 1, 7, '2026-05-27', '14', 'A2', 'Waiting', 2250),
(3, 3, 3, 6, 8, '2026-05-28', '33', 'B3', 'Confirmed', 1990),
(4, 4, 4, 5, 7, '2026-05-29', '08', 'S1', 'Confirmed', 1290);
