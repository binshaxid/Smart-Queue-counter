from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_user, logout_user, login_required, current_user
from models import Admin

auth_bp = Blueprint("auth", __name__)

@auth_bp.route("/admin/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard"))

    if request.method == "POST":
        # Handle both JSON requests and HTML form submissions
        if request.is_json:
            data = request.get_json() or {}
            username = data.get("username", "").strip()
            password = data.get("password", "")
        else:
            username = request.form.get("username", "").strip()
            password = request.form.get("password", "")

        if not username or not password:
            if request.is_json:
                return jsonify({"success": False, "message": "Please enter both username and password."}), 400
            flash("Please enter both username and password.", "danger")
            return render_template("login.html")

        admin = Admin.query.filter_by(username=username).first()
        if admin and admin.check_password(password):
            login_user(admin, remember=True)
            if request.is_json:
                return jsonify({"success": True, "redirect": url_for("admin.dashboard")})
            return redirect(url_for("admin.dashboard"))
        else:
            if request.is_json:
                return jsonify({"success": False, "message": "Invalid username or password. Please try again."}), 401
            flash("Invalid administrator credentials. Please try again.", "danger")
            return render_template("login.html")

    return render_template("login.html")


@auth_bp.route("/admin/logout")
@login_required
def logout():
    logout_user()
    flash("You have been successfully logged out.", "info")
    return redirect(url_for("auth.login"))

