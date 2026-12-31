
import os

from dotenv import load_dotenv
from flask import Flask, jsonify, request
from postgrest import APIError
from supabase import Client, create_client

# Load environment variables
load_dotenv()

app = Flask(__name__)

# Supabase configuration
SUPABASE_URL = os.environ.get("SUPABASE_URL")
SUPABASE_KEY = os.environ.get("SUPABASE_PUBLISHABLE_KEY")

if not SUPABASE_URL or not SUPABASE_KEY:
    raise RuntimeError(
        "SUPABASE_URL and SUPABASE_PUBLISHABLE_KEY must be set"
    )

supabase: Client = create_client(SUPABASE_URL, SUPABASE_KEY)


@app.route("/health", methods=["GET"])
def health_check():
    return jsonify({"status": "ok"}), 200


# HOME PAGE ROUTE (ADD HERE)
@app.route("/")
def home():
    return jsonify({
        "message": "Event Registration API is running",
        "endpoints": [
            "/api/events",
            "/api/events/<event_id>",
            "/api/registrations",
            "/api/me/registrations?user_id=<user_id>",
            "/api/events/<event_id>/registrations"
        ]
    })

# Enable CORS
@app.after_request
def enable_cors(response):
    response.headers["Access-Control-Allow-Origin"] = "*"
    response.headers["Access-Control-Allow-Methods"] = (
        "GET, POST, OPTIONS"
    )
    response.headers["Access-Control-Allow-Headers"] = (
        "Content-Type, Authorization"
    )
    response.headers["Access-Control-Max-Age"] = "86400"
    return response


# Handle Supabase API errors
def api_error(error):
    return jsonify({
        "error": getattr(error, "message", str(error))
    }), 500


# 1. Get all events
@app.route("/api/events", methods=["GET", "OPTIONS"])
def list_events():

    if request.method == "OPTIONS":
        return "", 204

    try:
        result = (
            supabase.table("events")
            .select("*")
            .execute()
        )

        return jsonify(result.data), 200

    except APIError as error:
        return api_error(error)


# 2. Get event by ID
@app.route("/api/events/<event_id>", methods=["GET", "OPTIONS"])
def get_event(event_id):

    if request.method == "OPTIONS":
        return "", 204

    try:
        result = (
            supabase.table("events")
            .select("*")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )

        if not result.data:
            return jsonify({
                "error": "Event not found"
            }), 404

        return jsonify(result.data), 200

    except APIError as error:
        return api_error(error)


# 3. Create event registration
@app.route("/api/registrations", methods=["POST", "OPTIONS"])
def create_registration():

    if request.method == "OPTIONS":
        return "", 204

    payload = request.get_json(silent=True)

    if not isinstance(payload, dict):
        return jsonify({
            "error": "Request body must be a JSON object"
        }), 400

    event_id = payload.get("event_id")
    user_id = payload.get("user_id")

    if not event_id or not user_id:
        return jsonify({
            "error": "event_id and user_id are required"
        }), 400

    try:
        # Check whether event exists
        event_result = (
            supabase.table("events")
            .select("id, capacity")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )

        event = event_result.data

        if not event:
            return jsonify({
                "error": "Event not found"
            }), 404

        # Check duplicate registration
        existing = (
            supabase.table("registration")
            .select("id")
            .eq("event-id", event_id)
            .eq("user_id", user_id)
            .limit(1)
            .execute()
        )

        if existing.data:
            return jsonify({
                "error": "User is already registered for this event"
            }), 409

        # Check event capacity
        registrations = (
            supabase.table("registration")
            .select("id", count="exact")
            .eq("event-id", event_id)
            .execute()
        )

        registration_count = registrations.count or 0
        capacity = event.get("capacity")

        if (
            capacity is not None
            and registration_count >= capacity
        ):
            return jsonify({
                "error": "Event is at capacity"
            }), 409

        # Insert registration
        created = (
            supabase.table("registration")
            .insert({
                "user_id": user_id,
                "event-id": event_id
            })
            .execute()
        )

        registration = (
            created.data[0] if created.data else None
        )

        return jsonify(registration), 201

    except APIError as error:

        if getattr(error, "code", None) == "23505":
            return jsonify({
                "error": "User is already registered for this event"
            }), 409

        return api_error(error)


# 4. Get registrations of a particular user
@app.route("/api/me/registrations", methods=["GET", "OPTIONS"])
def list_my_registrations():

    if request.method == "OPTIONS":
        return "", 204

    user_id = request.args.get("user_id")

    if not user_id:
        return jsonify({
            "error": "user_id query parameter is required"
        }), 400

    try:
        result = (
            supabase.table("registration")
            .select("*, events(*)")
            .eq("user_id", user_id)
            .order("created_at", desc=True)
            .execute()
        )

        return jsonify(result.data), 200

    except APIError as error:
        return api_error(error)


# 5. Get all registrations for a particular event
@app.route(
    "/api/events/<event_id>/registrations",
    methods=["GET", "OPTIONS"]
)
def list_event_registrations(event_id):

    if request.method == "OPTIONS":
        return "", 204

    try:
        # Check event existence
        event_result = (
            supabase.table("events")
            .select("id")
            .eq("id", event_id)
            .maybe_single()
            .execute()
        )

        if not event_result.data:
            return jsonify({
                "error": "Event not found"
            }), 404

        # Get event registrations
        result = (
            supabase.table("registration")
            .select("*, users(id, email, role)")
            .eq("event-id", event_id)
            .order("created_at", desc=True)
            .execute()
        )

        return jsonify(result.data), 200

    except APIError as error:
        return api_error(error)


# Run Flask application
if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", "5000")),
        debug=os.environ.get("FLASK_DEBUG", "false").lower() == "true"
    )
