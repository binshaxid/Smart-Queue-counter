from flask import Blueprint, render_template, request, jsonify
from flask_login import current_user
from services.queue_service import QueueService
from models import Token, ServiceCounter, ServiceCategory

queue_bp = Blueprint("queue", __name__)

def emit_socket_event(event_name: str, payload: dict):
    """Safely emits event to connected WebSockets."""
    try:
        from app import socketio
        socketio.emit(event_name, payload)
        # Also always emit the general queue_updated event
        if event_name != "queue_updated":
            socketio.emit("queue_updated", payload)
    except Exception:
        pass


@queue_bp.route("/display")
def public_display():
    """Renders the high-contrast TV / Public Kiosk Screen."""
    data = QueueService.get_public_display_data()
    return render_template("display.html", initial_data=data)


@queue_bp.route("/api/queue/public-display", methods=["GET"])
def get_public_display_api():
    """API endpoint providing real-time data for TV display screen."""
    data = QueueService.get_public_display_data()
    return jsonify({"success": True, "data": data})


@queue_bp.route("/api/queue/call-next", methods=["POST"])
def call_next():
    """Calls the next waiting token in line."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Unauthorized. Please log in as admin."}), 401

    data = request.get_json() or {}
    counter_id = data.get("counter_id")
    category_id = data.get("category_id")
    token_id = data.get("token_id")
    admin_name = current_user.username

    try:
        if counter_id:
            counter_id = int(counter_id)
        if category_id:
            category_id = int(category_id)
        if token_id:
            token_id = int(token_id)

        result = QueueService.call_next_token(
            counter_id=counter_id,
            category_id=category_id,
            token_id=token_id,
            performed_by=f"Admin ({admin_name})"
        )

        # Broadcast call event
        token_data = result["token"]
        emit_socket_event("token_called", {
            "event": "TOKEN_CALLED",
            "token_number": token_data["token_number"],
            "counter_name": token_data["counter_name"],
            "category_name": token_data["category_name"],
            "customer_name": token_data["customer_name"],
            "message": result["message"]
        })

        return jsonify(result), 200

    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500


@queue_bp.route("/api/queue/complete", methods=["POST"])
def complete_token():
    """Completes service for a token."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Unauthorized."}), 401

    data = request.get_json() or {}
    token_id = data.get("token_id")
    if not token_id:
        return jsonify({"success": False, "message": "token_id is required."}), 400

    try:
        result = QueueService.complete_token(int(token_id), performed_by=f"Admin ({current_user.username})")
        emit_socket_event("token_completed", {
            "event": "TOKEN_COMPLETED",
            "token_number": result["token"]["token_number"]
        })
        return jsonify(result), 200
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@queue_bp.route("/api/queue/skip", methods=["POST"])
def skip_token():
    """Skips a token."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Unauthorized."}), 401

    data = request.get_json() or {}
    token_id = data.get("token_id")
    if not token_id:
        return jsonify({"success": False, "message": "token_id is required."}), 400

    try:
        result = QueueService.skip_token(int(token_id), performed_by=f"Admin ({current_user.username})")
        emit_socket_event("token_skipped", {
            "event": "TOKEN_SKIPPED",
            "token_number": result["token"]["token_number"]
        })
        return jsonify(result), 200
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@queue_bp.route("/api/queue/recall", methods=["POST"])
def recall_token():
    """Recalls currently serving token and plays chime again."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Unauthorized."}), 401

    data = request.get_json() or {}
    token_id = data.get("token_id")
    if not token_id:
        return jsonify({"success": False, "message": "token_id is required."}), 400

    try:
        result = QueueService.recall_token(int(token_id), performed_by=f"Admin ({current_user.username})")
        emit_socket_event("token_called", {
            "event": "TOKEN_RECALLED",
            "token_number": result["token"]["token_number"],
            "counter_name": result["token"]["counter_name"],
            "category_name": result["token"]["category_name"],
            "customer_name": result["token"]["customer_name"],
            "message": f"Token {result['token']['token_number']} has been recalled!"
        })
        return jsonify(result), 200
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@queue_bp.route("/api/queue/cancel", methods=["POST"])
def cancel_token():
    """Cancels a token."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Unauthorized."}), 401

    data = request.get_json() or {}
    token_id = data.get("token_id")
    reason = data.get("reason", "")
    if not token_id:
        return jsonify({"success": False, "message": "token_id is required."}), 400

    try:
        result = QueueService.cancel_token(int(token_id), performed_by=f"Admin ({current_user.username})", reason=reason)
        emit_socket_event("token_cancelled", {
            "event": "TOKEN_CANCELLED",
            "token_number": result["token"]["token_number"]
        })
        return jsonify(result), 200
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@queue_bp.route("/api/queue/reset", methods=["POST"])
def reset_queue():
    """Resets the active queue session after admin confirmation."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Unauthorized."}), 401

    try:
        result = QueueService.reset_queue(performed_by=f"Admin ({current_user.username})")
        emit_socket_event("queue_reset", {
            "event": "QUEUE_RESET",
            "message": result["message"]
        })
        return jsonify(result), 200
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500


@queue_bp.route("/api/queue/admin-generate", methods=["POST"])
def admin_generate_token():
    """Generates a token directly by an admin at the desk."""
    if not current_user.is_authenticated:
        return jsonify({"success": False, "message": "Unauthorized."}), 401

    data = request.get_json() or {}
    name = data.get("name", "").strip()
    category_id = data.get("category_id")
    phone = data.get("phone", "").strip()

    if not name or not category_id:
        return jsonify({"success": False, "message": "Customer name and category are required."}), 400

    try:
        result = QueueService.create_token(
            customer_name=name,
            category_id=int(category_id),
            phone=phone or None,
            performed_by=f"Admin Desk ({current_user.username})"
        )
        emit_socket_event("queue_updated", {
            "event": "TOKEN_GENERATED",
            "token_number": result["token"]["token_number"]
        })
        return jsonify(result), 201
    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

