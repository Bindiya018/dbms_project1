from app import app, init_database


if __name__ == "__main__":
    with app.app_context():
        init_database(force_reset=True)
    print("Database created successfully with sample data.")
