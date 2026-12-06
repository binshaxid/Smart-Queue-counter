from flask import Blueprint, render_template, request, jsonify
from models import Token, ServiceCategory
from services.queue_service import QueueService

customer_bp = Blueprint("customer", __name__)

@customer_bp.route("/customer")
def index():
    categories = ServiceCategory.query.filter_by(is_active=True).all()
    return render_template("customer.html", categories=categories)


@customer_bp.route("/customer/token/<token_number>")
def view_token(token_number):
    token = Token.query.filter_by(token_number=token_number.upper()).first()
    if not token:
        return render_template("token.html", token=None, error=f"Token '{token_number}' not found.")
    
    position = QueueService.get_token_position(token.id)
    wait_time = QueueService.calculate_estimated_wait_time(token.id)
    token_dict = token.to_dict(position=position, wait_time=wait_time)
    
    # Get current serving token
    serving = Token.query.filter_by(status="serving").order_by(Token.called_at.desc()).first()
    current_serving_number = serving.token_number if serving else "None"
    
    return render_template(
        "token.html",
        token=token_dict,
        current_serving=current_serving_number,
        error=None
    )


@customer_bp.route("/api/customer/generate", methods=["POST"])
def generate_token():
    data = request.get_json() or {}
    name = data.get("name", "").strip()
    category_id = data.get("category_id")
    phone = data.get("phone", "").strip()

    if not name:
        return jsonify({"success": False, "message": "Please enter your name."}), 400
    if not category_id:
        return jsonify({"success": False, "message": "Please select a service category."}), 400

    try:
        category_id = int(category_id)
        result = QueueService.create_token(
            customer_name=name,
            category_id=category_id,
            phone=phone or None,
            performed_by="Customer Web Portal"
        )

        # Notify via SocketIO if available
        try:
            from app import socketio
            socketio.emit("queue_updated", {
                "event": "TOKEN_GENERATED",
                "token_number": result["token"]["token_number"],
                "customer_name": name,
                "category_name": result["token"]["category_name"]
            })
        except Exception:
            pass

        return jsonify(result), 201

    except ValueError as ve:
        return jsonify({"success": False, "message": str(ve)}), 400
    except Exception as e:
        return jsonify({"success": False, "message": f"Server error: {str(e)}"}), 500


@customer_bp.route("/api/customer/status/<token_number>", methods=["GET"])
def token_status(token_number):
    token = Token.query.filter_by(token_number=token_number.upper()).first()
    if not token:
        return jsonify({"success": False, "message": f"Token '{token_number}' does not exist."}), 404

    position = QueueService.get_token_position(token.id)
    wait_time = QueueService.calculate_estimated_wait_time(token.id)
    token_data = token.to_dict(position=position, wait_time=wait_time)

    # Currently serving token
    current_serving = Token.query.filter_by(status="serving").order_by(Token.called_at.desc()).first()
    next_token = Token.query.filter_by(status="waiting").order_by(Token.created_at.asc()).first()

    return jsonify({
        "success": True,
        "token": token_data,
        "current_serving": current_serving.token_number if current_serving else "None",
        "current_serving_counter": current_serving.assigned_counter.counter_name if current_serving and current_serving.assigned_counter else "None",
        "next_token": next_token.token_number if next_token else "None"
    })


@customer_bp.route("/api/customer/categories", methods=["GET"])
def get_categories():
    categories = ServiceCategory.query.filter_by(is_active=True).all()
    return jsonify({
        "success": True,
        "categories": [c.to_dict() for c in categories]
    })

