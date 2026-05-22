from app import app, validate_database


if __name__ == "__main__":
    with app.app_context():
        issues = validate_database()

    if issues:
        print("Database validation failed:")
        for issue in issues:
            print(f"- {issue}")
    else:
        print("Database validation passed successfully.")
