
import os
from flask import Flask, jsonify, render_template, request
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import UniqueConstraint, select
from sqlalchemy.exc import IntegrityError

db = SQLAlchemy()


class Show(db.Model):
    id = db.Column(db.String(12), primary_key=True)
    title = db.Column(db.String(120), nullable=False)
    venue = db.Column(db.String(120), nullable=False)
    starts_at = db.Column(db.String(80), nullable=False)
    price = db.Column(db.Integer, nullable=False)


class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    show_id = db.Column(db.String(12), db.ForeignKey("show.id"), nullable=False)
    seat = db.Column(db.String(8), nullable=False)
    customer = db.Column(db.String(100), nullable=False)
    created_at = db.Column(
        db.DateTime, server_default=db.func.now(), nullable=False
    )

    __table_args__ = (
        UniqueConstraint("show_id", "seat", name="uq_booking_show_seat"),
    )


def seed_data():
    if db.session.get(Show, "S0") is None:
        db.session.add_all([
            Show(
                id="S0",
                title="Interstellar: Re-release",
                venue="Screen 1",
                starts_at="Today · 7:30 PM",
                price=250
            ),
            Show(
                id="S1",
                title="The Grand Adventure",
                venue="Screen 2",
                starts_at="Today · 9:00 PM",
                price=200
            ),
            Show(
                id="S2",
                title="Midnight Mystery",
                venue="Screen 3",
                starts_at="Tomorrow · 6:30 PM",
                price=180
            ),
        ])
        db.session.commit()


def create_app(test_config=None):
    app = Flask(
        __name__,
        template_folder="templates",
        static_folder="static"
    )

    database_url = os.getenv(
        "DATABASE_URL",
        "sqlite:///ticket_booking.db"
    )

    app.config.update(
        SQLALCHEMY_DATABASE_URI=database_url,
        SQLALCHEMY_TRACK_MODIFICATIONS=False
    )

    if test_config:
        app.config.update(test_config)

    db.init_app(app)

    # Home page
    @app.get("/")
    def home():
        return render_template("index.html")

    # Health check
    @app.get("/health")
    def health():
        try:
            db.session.execute(select(1))
            return jsonify(status="ok", database="connected"), 200
        except Exception:
            db.session.rollback()
            return jsonify(
                status="unhealthy",
                database="disconnected"
            ), 503

    # List shows
    @app.get("/api/shows")
    def shows():
        rows = db.session.scalars(
            select(Show).order_by(Show.id)
        ).all()

        return jsonify([
            {
                "id": s.id,
                "title": s.title,
                "venue": s.venue,
                "starts_at": s.starts_at,
                "price": s.price
            }
            for s in rows
        ])

    # Show available seats
    @app.get("/api/shows/<show_id>/seats")
    def seats(show_id):
        if db.session.get(Show, show_id) is None:
            return jsonify(error="Show not found"), 404

        booked = set(
            db.session.scalars(
                select(Booking.seat).where(
                    Booking.show_id == show_id
                )
            ).all()
        )

        layout = [
            f"{row}{number}"
            for row in "ABCDE"
            for number in range(1, 9)
        ]

        return jsonify({
            "show_id": show_id,
            "seats": [
                {
                    "seat": seat,
                    "status": "booked" if seat in booked else "available"
                }
                for seat in layout
            ]
        })

    # Book a seat
    @app.post("/api/bookings")
    def book():
        payload = request.get_json(silent=True) or {}

        show_id = str(payload.get("show_id", "")).strip()
        seat = str(payload.get("seat", "")).strip().upper()
        customer = str(payload.get("customer", "")).strip()

        if not show_id or not seat or not customer:
            return jsonify(
                error="show_id, seat and customer are required"
            ), 400

        valid_seats = {
            f"{r}{n}" for r in "ABCDE" for n in range(1, 9)
        }

        if len(customer) > 100 or seat not in valid_seats:
            return jsonify(error="Invalid customer or seat"), 400

        if db.session.get(Show, show_id) is None:
            return jsonify(error="Show not found"), 404

        booking = Booking(
            show_id=show_id,
            seat=seat,
            customer=customer
        )

        db.session.add(booking)

        try:
            db.session.commit()
        except IntegrityError:
            db.session.rollback()
            return jsonify(
                error=f"Seat {seat} is already booked for this show"
            ), 409

        return jsonify(
            message="Booking confirmed",
            booking_id=booking.id,
            show_id=show_id,
            seat=seat,
            customer=customer
        ), 201

    # List bookings
    @app.get("/api/bookings")
    def list_bookings():
        rows = db.session.scalars(
            select(Booking).order_by(Booking.id.desc())
        ).all()

        return jsonify([
            {
                "id": b.id,
                "show_id": b.show_id,
                "seat": b.seat,
                "customer": b.customer
            }
            for b in rows
        ])

    # IMPORTANT: Return only after registering all routes
    return app
