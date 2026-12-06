from flask import Blueprint, render_template, request, jsonify
from flask_login import login_required, current_user
from models import db, Token, ServiceCategory, ServiceCounter, QueueHistory
from services.queue_service import QueueService

admin_bp = Blueprint("admin", __name__)

@admin_bp.route("/admin")
@login_required
def dashboard():
    """Renders the main Administrator Control Panel."""
    categories = ServiceCategory.query.all()
    counters = ServiceCounter.query.all()
    stats = QueueService.get_dashboard_statistics()
    return render_template(
        "admin_dashboard.html",
        categories=categories,
        counters=counters,
        initial_stats=stats,
        admin=current_user
    )


@admin_bp.route("/admin/categories")
@login_required
def categories_view():
    """Renders the Category & Counter Configuration page."""
    categories = ServiceCategory.query.order_by(ServiceCategory.id.asc()).all()
    counters = ServiceCounter.query.order_by(ServiceCounter.id.asc()).all()
    return render_template(
        "admin_categories.html",
        categories=categories,
        counters=counters,
        admin=current_user
    )


@admin_bp.route("/api/admin/stats", methods=["GET"])
@login_required
def get_stats_api():
    """Provides up-to-date metrics for cards & Chart.js visual graphs."""
    stats = QueueService.get_dashboard_statistics()
    return jsonify({"success": True, "stats": stats})


@admin_bp.route("/api/admin/tokens", methods=["GET"])
@login_required
def list_tokens():
    """
    Returns tokens with filtering by status, search string, and category.
    """
    status_filter = request.args.get("status", "all").strip().lower()
    search = request.args.get("search", "").strip()
    category_id = request.args.get("category_id")

    query = Token.query

    # Status filter
    if status_filter and status_filter != "all":
        query = query.filter(Token.status == status_filter)

    # Category filter
    if category_id and category_id != "all":
        try:
            query = query.filter(Token.service_category_id == int(category_id))
        except ValueError:
            pass

    # Search filter (by token number or customer name)
    if search:
        search_pattern = f"%{search}%"
        query = query.join(Token.customer).filter(
            (Token.token_number.ilike(search_pattern)) |
            (Token.customer.has(name=search_pattern)) |
            (Token.token_number.contains(search))
        )

    # Order: serving first, then waiting by creation ASC, then completed/skipped/cancelled DESC
    query = query.order_by(
        db.case(
            (Token.status == "serving", 1),
            (Token.status == "waiting", 2),
            else_=3
        ),
        Token.created_at.desc()
    )

    tokens = query.limit(100).all()

    token_list = []
    for t in tokens:
        pos = QueueService.get_token_position(t.id) if t.status == "waiting" else None
        token_list.append(t.to_dict(position=pos))

    return jsonify({"success": True, "tokens": token_list, "total": len(token_list)})


@admin_bp.route("/api/admin/token/<int:token_id>/history", methods=["GET"])
@login_required
def token_history(token_id):
    """Returns chronological audit trail for a token."""
    entries = QueueHistory.query.filter_by(token_id=token_id).order_by(QueueHistory.action_time.asc()).all()
    return jsonify({
        "success": True,
        "token_id": token_id,
        "history": [h.to_dict() for h in entries]
    })


# ========================================================
# Category Management Endpoints
# ========================================================

@admin_bp.route("/api/admin/categories", methods=["GET", "POST"])
@login_required
def manage_categories():
    if request.method == "GET":
        categories = ServiceCategory.query.order_by(ServiceCategory.id.asc()).all()
        return jsonify({"success": True, "categories": [c.to_dict() for c in categories]})

    # POST: Add new category
    data = request.get_json() or {}
    name = data.get("category_name", "").strip()
    code = data.get("category_code", "").strip().upper()
    description = data.get("description", "").strip()
    avg_time = data.get("avg_service_time_mins", 5)

    if not name or not code:
        return jsonify({"success": False, "message": "Category Name and Code are required."}), 400

    # Check for duplicate code
    existing = ServiceCategory.query.filter_by(category_code=code).first()
    if existing:
        return jsonify({"success": False, "message": f"Category Code '{code}' already exists."}), 400

    try:
        category = ServiceCategory(
            category_name=name,
            category_code=code,
            description=description,
            avg_service_time_mins=int(avg_time),
            is_active=True
        )
        db.session.add(category)
        db.session.commit()
        return jsonify({"success": True, "category": category.to_dict(), "message": "Category created successfully!"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Error: {str(e)}"}), 500


@admin_bp.route("/api/admin/categories/<int:category_id>", methods=["PUT", "DELETE"])
@login_required
def update_category(category_id):
    category = ServiceCategory.query.get(category_id)
    if not category:
        return jsonify({"success": False, "message": "Category not found."}), 404

    if request.method == "DELETE":
        try:
            # Soft delete by deactivating or hard delete if no active tokens
            category.is_active = False
            db.session.commit()
            return jsonify({"success": True, "message": f"Category '{category.category_name}' deactivated."})
        except Exception as e:
            db.session.rollback()
            return jsonify({"success": False, "message": str(e)}), 500

    # PUT: Update details
    data = request.get_json() or {}
    name = data.get("category_name", "").strip()
    code = data.get("category_code", "").strip().upper()
    description = data.get("description", "").strip()
    avg_time = data.get("avg_service_time_mins")
    is_active = data.get("is_active")

    if name:
        category.category_name = name
    if code:
        category.category_code = code
    if description is not None:
        category.description = description
    if avg_time is not None:
        category.avg_service_time_mins = int(avg_time)
    if is_active is not None:
        category.is_active = bool(is_active)

    try:
        db.session.commit()
        return jsonify({"success": True, "category": category.to_dict(), "message": "Category updated successfully."})
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": str(e)}), 500


@admin_bp.route("/api/admin/categories/<int:category_id>/toggle", methods=["POST"])
@login_required
def toggle_category(category_id):
    category = ServiceCategory.query.get(category_id)
    if not category:
        return jsonify({"success": False, "message": "Category not found."}), 404

    category.is_active = not category.is_active
    db.session.commit()
    status_str = "activated" if category.is_active else "deactivated"
    return jsonify({"success": True, "is_active": category.is_active, "message": f"Category {status_str} successfully."})


# ========================================================
# Counter Management Endpoints
# ========================================================

@admin_bp.route("/api/admin/counters", methods=["GET", "POST"])
@login_required
def manage_counters():
    if request.method == "GET":
        counters = ServiceCounter.query.all()
        return jsonify({"success": True, "counters": [c.to_dict() for c in counters]})

    # POST: Add new counter
    data = request.get_json() or {}
    counter_name = data.get("counter_name", "").strip()
    category_id = data.get("service_category_id")

    if not counter_name:
        return jsonify({"success": False, "message": "Counter Name is required."}), 400

    try:
        cat_id = int(category_id) if category_id and str(category_id) != "0" else None
        counter = ServiceCounter(
            counter_name=counter_name,
            service_category_id=cat_id,
            is_active=True
        )
        db.session.add(counter)
        db.session.commit()
        return jsonify({"success": True, "counter": counter.to_dict(), "message": "Counter added successfully!"}), 201
    except Exception as e:
        db.session.rollback()
        return jsonify({"success": False, "message": f"Error: {str(e)}"}), 500


@admin_bp.route("/api/admin/counters/<int:counter_id>/toggle", methods=["POST"])
@login_required
def toggle_counter(counter_id):
    counter = ServiceCounter.query.get(counter_id)
    if not counter:
        return jsonify({"success": False, "message": "Counter not found."}), 404

    counter.is_active = not counter.is_active
    db.session.commit()
    status_str = "activated" if counter.is_active else "deactivated"
    return jsonify({"success": True, "is_active": counter.is_active, "message": f"Counter {status_str}."})

