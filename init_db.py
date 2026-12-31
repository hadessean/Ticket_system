from app import create_app, db, seed_data

app = create_app()

with app.app_context():
    db.create_all()
    seed_data()

print("Database initialized successfully!")