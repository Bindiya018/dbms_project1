from __future__ import annotations

import os
import sqlite3
from functools import wraps
from pathlib import Path
from typing import Any

from flask import Flask, flash, g, jsonify, redirect, render_template, request, session, url_for


BASE_DIR = Path(__file__).resolve().parent
DATABASE_PATH = BASE_DIR / "railway.db"

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "smart-railway-demo-secret-key")
app.config["DATABASE"] = DATABASE_PATH


def get_db() -> sqlite3.Connection:
    """Return one SQLite connection per request with dict-like rows."""
    if "db" not in g:
        connection = sqlite3.connect(app.config["DATABASE"])
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        g.db = connection
    return g.db


@app.teardown_appcontext
def close_db(_error: Exception | None) -> None:
    connection = g.pop("db", None)
    if connection is not None:
        connection.close()


def execute_script(filename: str) -> None:
    db = get_db()
    sql = (BASE_DIR / filename).read_text(encoding="utf-8")
    db.executescript(sql)
    db.commit()


def init_database(force_reset: bool = False) -> None:
    """Create schema and demo records, optionally resetting the database first."""
    with app.app_context():
        db = get_db()
        if force_reset:
            execute_script("schema.sql")
            execute_script("sample_data.sql")
            return
        table_exists = db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' AND name='trains'"
        ).fetchone()
        if table_exists is None:
            execute_script("schema.sql")
            execute_script("sample_data.sql")


def normalize_route_stops(
    source_station_id: int, destination_station_id: int, selected_station_ids: list[int]
) -> list[int]:
    """Always keep source first and destination last in the stored route sequence."""
    ordered_unique_ids: list[int] = []
    for station_id in selected_station_ids:
        if station_id not in ordered_unique_ids:
            ordered_unique_ids.append(station_id)

    middle_stops = [
        station_id
        for station_id in ordered_unique_ids
        if station_id not in {source_station_id, destination_station_id}
    ]
    return [source_station_id, *middle_stops, destination_station_id]


def validate_database() -> list[str]:
    """Run a few simple integrity checks that are easy to explain in a DBMS demo."""
    issues: list[str] = []
    db = get_db()

    required_tables = {
        "admin_users",
        "trains",
        "stations",
        "passengers",
        "routes",
        "route_stops",
        "train_schedule",
        "live_tracking",
        "bookings",
    }
    existing_tables = {
        row["name"]
        for row in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table'"
        ).fetchall()
    }
    missing_tables = sorted(required_tables - existing_tables)
    if missing_tables:
        issues.append(f"Missing tables: {', '.join(missing_tables)}")

    foreign_key_errors = db.execute("PRAGMA foreign_key_check").fetchall()
    if foreign_key_errors:
        issues.append(f"Foreign key issues found: {len(foreign_key_errors)}")

    route_stop_issues = db.execute(
        """
        SELECT r.id
        FROM routes r
        LEFT JOIN route_stops rs_source
            ON rs_source.route_id = r.id
            AND rs_source.station_id = r.source_station_id
            AND rs_source.stop_order = 1
        LEFT JOIN (
            SELECT route_id, station_id, MAX(stop_order) AS stop_order
            FROM route_stops
            GROUP BY route_id
        ) rs_destination
            ON rs_destination.route_id = r.id
            AND rs_destination.station_id = r.destination_station_id
        WHERE rs_source.id IS NULL OR rs_destination.route_id IS NULL
        """
    ).fetchall()
    if route_stop_issues:
        issues.append(f"Route stop order issues found: {len(route_stop_issues)}")

    return issues


def login_required(view):
    @wraps(view)
    def wrapped_view(*args, **kwargs):
        if "admin_id" not in session:
            flash("Please login to continue.", "warning")
            return redirect(url_for("login"))
        return view(*args, **kwargs)

    return wrapped_view


def fetch_all(query: str, params: tuple[Any, ...] = ()) -> list[sqlite3.Row]:
    return get_db().execute(query, params).fetchall()


def fetch_one(query: str, params: tuple[Any, ...] = ()) -> sqlite3.Row | None:
    return get_db().execute(query, params).fetchone()


def execute_query(query: str, params: tuple[Any, ...] = ()) -> None:
    db = get_db()
    db.execute(query, params)
    db.commit()


def get_dashboard_metrics() -> dict[str, int]:
    db = get_db()
    metrics = {
        "total_trains": db.execute("SELECT COUNT(*) FROM trains").fetchone()[0],
        "total_stations": db.execute("SELECT COUNT(*) FROM stations").fetchone()[0],
        "active_routes": db.execute("SELECT COUNT(*) FROM routes").fetchone()[0],
        "delayed_trains": db.execute("SELECT COUNT(*) FROM live_tracking WHERE delay_minutes > 0").fetchone()[0],
        "live_train_count": db.execute("SELECT COUNT(*) FROM live_tracking").fetchone()[0],
    }
    return metrics


def get_route_display_rows(search: str = "") -> list[dict[str, Any]]:
    # Build a presentation-friendly route view that also lists intermediate stops.
    query = """
        SELECT
            routes.id,
            routes.route_name,
            trains.train_number,
            trains.train_name,
            source.station_name AS source_station,
            destination.station_name AS destination_station
        FROM routes
        JOIN trains ON trains.id = routes.train_id
        JOIN stations AS source ON source.id = routes.source_station_id
        JOIN stations AS destination ON destination.id = routes.destination_station_id
        WHERE routes.route_name LIKE ? OR trains.train_name LIKE ? OR trains.train_number LIKE ?
        ORDER BY routes.id DESC
    """
    rows = fetch_all(query, (f"%{search}%", f"%{search}%", f"%{search}%"))
    enriched_rows: list[dict[str, Any]] = []
    for row in rows:
        stops = fetch_all(
            """
            SELECT stations.station_name
            FROM route_stops
            JOIN stations ON stations.id = route_stops.station_id
            WHERE route_stops.route_id = ?
            ORDER BY route_stops.stop_order
            """,
            (row["id"],),
        )
        enriched_rows.append(
            {
                "id": row["id"],
                "route_name": row["route_name"],
                "train_number": row["train_number"],
                "train_name": row["train_name"],
                "source_station": row["source_station"],
                "destination_station": row["destination_station"],
                "intermediate_stations": ", ".join(stop["station_name"] for stop in stops[1:-1]) if len(stops) > 2 else "Direct route",
                "stop_count": len(stops),
            }
        )
    return enriched_rows


def seed_live_statuses() -> list[str]:
    return ["On Time", "Delayed", "Arriving", "Departed"]


@app.route("/")
def home() -> Any:
    if "admin_id" in session:
        return redirect(url_for("dashboard"))
    return redirect(url_for("login"))


@app.route("/login", methods=["GET", "POST"])
def login() -> Any:
    if request.method == "POST":
        username = request.form["username"].strip()
        password = request.form["password"].strip()
        admin = fetch_one(
            "SELECT * FROM admin_users WHERE username = ? AND password = ?",
            (username, password),
        )
        if admin:
            session["admin_id"] = admin["id"]
            session["admin_name"] = admin["full_name"]
            flash("Login successful. Welcome to Smart Railway Tracking.", "success")
            return redirect(url_for("dashboard"))
        flash("Invalid username or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout() -> Any:
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("login"))


@app.route("/dashboard")
@login_required
def dashboard() -> Any:
    metrics = get_dashboard_metrics()
    recent_bookings = fetch_all(
        """
        SELECT bookings.id, passengers.passenger_name, trains.train_name, bookings.journey_date, bookings.booking_status
        FROM bookings
        JOIN passengers ON passengers.id = bookings.passenger_id
        JOIN trains ON trains.id = bookings.train_id
        ORDER BY bookings.created_at DESC
        LIMIT 5
        """
    )
    live_trains = fetch_all(
        """
        SELECT trains.train_name, trains.train_number, lt.status, lt.delay_minutes
        FROM live_tracking lt
        JOIN trains ON trains.id = lt.train_id
        ORDER BY lt.last_updated DESC
        LIMIT 5
        """
    )
    return render_template(
        "dashboard.html",
        metrics=metrics,
        recent_bookings=recent_bookings,
        live_trains=live_trains,
    )


@app.route("/trains", methods=["GET", "POST"])
@login_required
def trains() -> Any:
    db = get_db()
    if request.method == "POST":
        execute_query(
            """
            INSERT INTO trains (train_number, train_name, train_type, total_coaches)
            VALUES (?, ?, ?, ?)
            """,
            (
                request.form["train_number"].strip(),
                request.form["train_name"].strip(),
                request.form["train_type"].strip(),
                request.form["total_coaches"],
            ),
        )
        flash("Train added successfully.", "success")
        return redirect(url_for("trains"))

    search = request.args.get("search", "").strip()
    edit_id = request.args.get("edit", type=int)
    edit_train = fetch_one("SELECT * FROM trains WHERE id = ?", (edit_id,)) if edit_id else None
    rows = db.execute(
        """
        SELECT * FROM trains
        WHERE train_number LIKE ? OR train_name LIKE ? OR train_type LIKE ?
        ORDER BY id DESC
        """,
        (f"%{search}%", f"%{search}%", f"%{search}%"),
    ).fetchall()
    return render_template("trains.html", trains=rows, search=search, edit_train=edit_train)


@app.route("/trains/update/<int:train_id>", methods=["POST"])
@login_required
def update_train(train_id: int) -> Any:
    execute_query(
        """
        UPDATE trains
        SET train_number = ?, train_name = ?, train_type = ?, total_coaches = ?
        WHERE id = ?
        """,
        (
            request.form["train_number"].strip(),
            request.form["train_name"].strip(),
            request.form["train_type"].strip(),
            request.form["total_coaches"],
            train_id,
        ),
    )
    flash("Train updated successfully.", "success")
    return redirect(url_for("trains"))


@app.route("/trains/delete/<int:train_id>", methods=["POST"])
@login_required
def delete_train(train_id: int) -> Any:
    execute_query("DELETE FROM trains WHERE id = ?", (train_id,))
    flash("Train deleted successfully.", "info")
    return redirect(url_for("trains"))


@app.route("/stations", methods=["GET", "POST"])
@login_required
def stations() -> Any:
    if request.method == "POST":
        execute_query(
            """
            INSERT INTO stations (station_name, station_code, city, state)
            VALUES (?, ?, ?, ?)
            """,
            (
                request.form["station_name"].strip(),
                request.form["station_code"].strip().upper(),
                request.form["city"].strip(),
                request.form["state"].strip(),
            ),
        )
        flash("Station added successfully.", "success")
        return redirect(url_for("stations"))

    search = request.args.get("search", "").strip()
    edit_id = request.args.get("edit", type=int)
    edit_station = fetch_one("SELECT * FROM stations WHERE id = ?", (edit_id,)) if edit_id else None
    rows = fetch_all(
        """
        SELECT * FROM stations
        WHERE station_name LIKE ? OR station_code LIKE ? OR city LIKE ? OR state LIKE ?
        ORDER BY station_name
        """,
        (f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%"),
    )
    return render_template("stations.html", stations=rows, search=search, edit_station=edit_station)


@app.route("/stations/update/<int:station_id>", methods=["POST"])
@login_required
def update_station(station_id: int) -> Any:
    execute_query(
        """
        UPDATE stations
        SET station_name = ?, station_code = ?, city = ?, state = ?
        WHERE id = ?
        """,
        (
            request.form["station_name"].strip(),
            request.form["station_code"].strip().upper(),
            request.form["city"].strip(),
            request.form["state"].strip(),
            station_id,
        ),
    )
    flash("Station updated successfully.", "success")
    return redirect(url_for("stations"))


@app.route("/stations/delete/<int:station_id>", methods=["POST"])
@login_required
def delete_station(station_id: int) -> Any:
    execute_query("DELETE FROM stations WHERE id = ?", (station_id,))
    flash("Station deleted successfully.", "info")
    return redirect(url_for("stations"))


@app.route("/routes", methods=["GET", "POST"])
@login_required
def routes() -> Any:
    train_list = fetch_all("SELECT id, train_number, train_name FROM trains ORDER BY train_name")
    station_list = fetch_all("SELECT id, station_name, station_code FROM stations ORDER BY station_name")

    if request.method == "POST":
        db = get_db()
        cursor = db.cursor()
        source_station_id = int(request.form["source_station_id"])
        destination_station_id = int(request.form["destination_station_id"])
        selected_station_ids = [int(value) for value in request.form.getlist("station_ids")]
        normalized_stops = normalize_route_stops(
            source_station_id, destination_station_id, selected_station_ids
        )

        # Route stops are stored separately to keep the design normalized.
        cursor.execute(
            """
            INSERT INTO routes (route_name, train_id, source_station_id, destination_station_id)
            VALUES (?, ?, ?, ?)
            """,
            (
                request.form["route_name"].strip(),
                request.form["train_id"],
                source_station_id,
                destination_station_id,
            ),
        )
        route_id = cursor.lastrowid
        for index, station_id in enumerate(normalized_stops, start=1):
            cursor.execute(
                """
                INSERT INTO route_stops (route_id, station_id, stop_order)
                VALUES (?, ?, ?)
                """,
                (route_id, station_id, index),
            )
        db.commit()
        flash("Route created successfully.", "success")
        return redirect(url_for("routes"))

    search = request.args.get("search", "").strip()
    route_rows = get_route_display_rows(search)
    return render_template(
        "routes.html",
        routes=route_rows,
        trains=train_list,
        stations=station_list,
        search=search,
    )


@app.route("/routes/delete/<int:route_id>", methods=["POST"])
@login_required
def delete_route(route_id: int) -> Any:
    execute_query("DELETE FROM routes WHERE id = ?", (route_id,))
    flash("Route deleted successfully.", "info")
    return redirect(url_for("routes"))


@app.route("/schedules", methods=["GET", "POST"])
@login_required
def schedules() -> Any:
    routes_list = fetch_all("SELECT id, route_name FROM routes ORDER BY route_name")
    station_list = fetch_all("SELECT id, station_name, station_code FROM stations ORDER BY station_name")

    if request.method == "POST":
        execute_query(
            """
            INSERT INTO train_schedule (
                route_id, station_id, stop_order, arrival_time, departure_time, platform_number, distance_from_source
            )
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["route_id"],
                request.form["station_id"],
                request.form["stop_order"],
                request.form["arrival_time"],
                request.form["departure_time"],
                request.form["platform_number"],
                request.form["distance_from_source"],
            ),
        )
        flash("Schedule entry added successfully.", "success")
        return redirect(url_for("schedules"))

    search = request.args.get("search", "").strip()
    rows = fetch_all(
        """
        SELECT
            ts.id,
            r.route_name,
            s.station_name,
            s.station_code,
            ts.stop_order,
            ts.arrival_time,
            ts.departure_time,
            ts.platform_number,
            ts.distance_from_source
        FROM train_schedule ts
        JOIN routes r ON r.id = ts.route_id
        JOIN stations s ON s.id = ts.station_id
        WHERE r.route_name LIKE ? OR s.station_name LIKE ? OR s.station_code LIKE ?
        ORDER BY r.route_name, ts.stop_order
        """,
        (f"%{search}%", f"%{search}%", f"%{search}%"),
    )
    return render_template(
        "schedules.html",
        schedules=rows,
        routes=routes_list,
        stations=station_list,
        search=search,
    )


@app.route("/schedules/delete/<int:schedule_id>", methods=["POST"])
@login_required
def delete_schedule(schedule_id: int) -> Any:
    execute_query("DELETE FROM train_schedule WHERE id = ?", (schedule_id,))
    flash("Schedule entry deleted successfully.", "info")
    return redirect(url_for("schedules"))


@app.route("/tracking")
@login_required
def tracking() -> Any:
    rows = fetch_all(
        """
        SELECT
            lt.id,
            trains.train_number,
            trains.train_name,
            routes.route_name,
            current_station.station_name AS current_station,
            next_station.station_name AS next_station,
            lt.status,
            lt.delay_minutes
        FROM live_tracking lt
        JOIN trains ON trains.id = lt.train_id
        JOIN routes ON routes.id = lt.route_id
        LEFT JOIN stations AS current_station ON current_station.id = lt.current_station_id
        LEFT JOIN stations AS next_station ON next_station.id = lt.next_station_id
        ORDER BY trains.train_number
        """
    )
    tracking_payload = [
        {
            "id": row["id"],
            "trainNumber": row["train_number"],
            "trainName": row["train_name"],
            "routeName": row["route_name"],
            "currentStation": row["current_station"],
            "nextStation": row["next_station"],
            "status": row["status"],
            "delayMinutes": row["delay_minutes"],
        }
        for row in rows
    ]
    return render_template("tracking.html", tracking_rows=rows, tracking_payload=tracking_payload)


@app.route("/api/live-tracking")
@login_required
def live_tracking_api() -> Any:
    # This endpoint is available if you want to extend the simulation into AJAX polling later.
    db_rows = fetch_all(
        """
        SELECT
            lt.id,
            trains.train_number,
            trains.train_name,
            routes.route_name,
            current_station.station_name AS current_station,
            next_station.station_name AS next_station,
            lt.status,
            lt.delay_minutes
        FROM live_tracking lt
        JOIN trains ON trains.id = lt.train_id
        JOIN routes ON routes.id = lt.route_id
        LEFT JOIN stations AS current_station ON current_station.id = lt.current_station_id
        LEFT JOIN stations AS next_station ON next_station.id = lt.next_station_id
        ORDER BY trains.train_number
        """
    )
    return jsonify(
        [
            {
                "id": row["id"],
                "trainNumber": row["train_number"],
                "trainName": row["train_name"],
                "routeName": row["route_name"],
                "currentStation": row["current_station"],
                "nextStation": row["next_station"],
                "status": row["status"],
                "delayMinutes": row["delay_minutes"],
            }
            for row in db_rows
        ]
    )


@app.route("/passengers", methods=["GET", "POST"])
@login_required
def passengers() -> Any:
    if request.method == "POST":
        execute_query(
            """
            INSERT INTO passengers (passenger_name, age, gender, phone, email)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                request.form["passenger_name"].strip(),
                request.form["age"],
                request.form["gender"],
                request.form["phone"].strip(),
                request.form["email"].strip(),
            ),
        )
        flash("Passenger added successfully.", "success")
        return redirect(url_for("passengers"))

    search = request.args.get("search", "").strip()
    rows = fetch_all(
        """
        SELECT * FROM passengers
        WHERE passenger_name LIKE ? OR phone LIKE ? OR email LIKE ?
        ORDER BY id DESC
        """,
        (f"%{search}%", f"%{search}%", f"%{search}%"),
    )
    return render_template("passengers.html", passengers=rows, search=search)


@app.route("/passengers/delete/<int:passenger_id>", methods=["POST"])
@login_required
def delete_passenger(passenger_id: int) -> Any:
    execute_query("DELETE FROM passengers WHERE id = ?", (passenger_id,))
    flash("Passenger deleted successfully.", "info")
    return redirect(url_for("passengers"))


@app.route("/bookings", methods=["GET", "POST"])
@login_required
def bookings() -> Any:
    passenger_list = fetch_all("SELECT id, passenger_name FROM passengers ORDER BY passenger_name")
    train_list = fetch_all("SELECT id, train_number, train_name FROM trains ORDER BY train_name")
    route_list = fetch_all("SELECT id, route_name FROM routes ORDER BY route_name")
    station_list = fetch_all("SELECT id, station_name, station_code FROM stations ORDER BY station_name")

    if request.method == "POST":
        execute_query(
            """
            INSERT INTO bookings (
                passenger_id, train_id, route_id, source_station_id, destination_station_id,
                journey_date, seat_number, coach_number, booking_status, fare_amount
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                request.form["passenger_id"],
                request.form["train_id"],
                request.form["route_id"],
                request.form["source_station_id"],
                request.form["destination_station_id"],
                request.form["journey_date"],
                request.form["seat_number"].strip(),
                request.form["coach_number"].strip(),
                request.form["booking_status"],
                request.form["fare_amount"],
            ),
        )
        flash("Booking created successfully.", "success")
        return redirect(url_for("bookings"))

    search = request.args.get("search", "").strip()
    rows = fetch_all(
        """
        SELECT
            bookings.id,
            passengers.passenger_name,
            trains.train_number,
            trains.train_name,
            source.station_name AS source_station,
            destination.station_name AS destination_station,
            bookings.journey_date,
            bookings.seat_number,
            bookings.coach_number,
            bookings.booking_status,
            bookings.fare_amount
        FROM bookings
        JOIN passengers ON passengers.id = bookings.passenger_id
        JOIN trains ON trains.id = bookings.train_id
        JOIN stations AS source ON source.id = bookings.source_station_id
        JOIN stations AS destination ON destination.id = bookings.destination_station_id
        WHERE passengers.passenger_name LIKE ? OR trains.train_name LIKE ? OR trains.train_number LIKE ?
        ORDER BY bookings.created_at DESC
        """,
        (f"%{search}%", f"%{search}%", f"%{search}%"),
    )
    return render_template(
        "bookings.html",
        bookings=rows,
        passengers=passenger_list,
        trains=train_list,
        routes=route_list,
        stations=station_list,
        search=search,
    )


@app.route("/bookings/delete/<int:booking_id>", methods=["POST"])
@login_required
def delete_booking(booking_id: int) -> Any:
    execute_query("DELETE FROM bookings WHERE id = ?", (booking_id,))
    flash("Booking deleted successfully.", "info")
    return redirect(url_for("bookings"))


@app.route("/bookings/ticket/<int:booking_id>")
@login_required
def ticket(booking_id: int) -> Any:
    booking = fetch_one(
        """
        SELECT
            bookings.id,
            bookings.journey_date,
            bookings.seat_number,
            bookings.coach_number,
            bookings.booking_status,
            bookings.fare_amount,
            passengers.passenger_name,
            passengers.age,
            passengers.gender,
            trains.train_number,
            trains.train_name,
            routes.route_name,
            source.station_name AS source_station,
            destination.station_name AS destination_station
        FROM bookings
        JOIN passengers ON passengers.id = bookings.passenger_id
        JOIN trains ON trains.id = bookings.train_id
        JOIN routes ON routes.id = bookings.route_id
        JOIN stations AS source ON source.id = bookings.source_station_id
        JOIN stations AS destination ON destination.id = bookings.destination_station_id
        WHERE bookings.id = ?
        """,
        (booking_id,),
    )
    return render_template("ticket.html", booking=booking)


@app.route("/sql-queries")
@login_required
def sql_queries() -> Any:
    sql_content = (BASE_DIR / "sample_queries.sql").read_text(encoding="utf-8")
    return render_template("sql_queries.html", sql_content=sql_content)


@app.errorhandler(sqlite3.IntegrityError)
def handle_integrity_error(error: sqlite3.IntegrityError) -> Any:
    flash(f"Database constraint error: {error}", "danger")
    return redirect(request.referrer or url_for("dashboard"))


@app.context_processor
def inject_globals() -> dict[str, Any]:
    return {"tracking_statuses": seed_live_statuses()}


init_database()


if __name__ == "__main__":
    debug_mode = os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port, debug=debug_mode)
