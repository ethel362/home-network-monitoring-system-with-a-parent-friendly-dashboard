from flask import Flask, render_template, request, redirect, url_for, session, jsonify, Response, flash, abort
from flask_bcrypt import Bcrypt
import os
import random
import time
import sqlite3
import psutil
import csv
import secrets

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', secrets.token_hex(32))
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour session timeout

# ✅ bcrypt MUST come AFTER app creation
bcrypt = Bcrypt(app)

# ---------------- LOGIN DETAILS ----------------
PARENT_USERNAME = "parent"

PARENT_PASSWORD_HASH = bcrypt.generate_password_hash(
    "0000"
).decode('utf-8')

SECURITY_QUESTION = "What is your favorite device?"
SECURITY_ANSWER = "phone"

# ---------------- CSRF PROTECTION ----------------
def generate_csrf_token():
    """Generate CSRF token for form protection"""
    if '_csrf_token' not in session:
        session['_csrf_token'] = secrets.token_hex(32)
    return session['_csrf_token']

def validate_csrf_token():
    """Validate CSRF token from form submission"""
    token = request.form.get('csrf_token')
    if not token or token != session.get('_csrf_token'):
        abort(400, description='CSRF token validation failed')

# Make csrf_token available in all templates
app.jinja_env.globals['csrf_token'] = generate_csrf_token

# ---------------- GLOBAL STORAGE ----------------
devices = []
activity_log = []
bandwidth_history = []

# ---------------- BANDWIDTH SETUP ----------------
previous_data = psutil.net_io_counters()

def get_bandwidth():
    global previous_data

    current = psutil.net_io_counters()

    download_speed = current.bytes_recv - previous_data.bytes_recv
    upload_speed = current.bytes_sent - previous_data.bytes_sent

    previous_data = current

    # Convert to Mbps
    download_mbps = round((download_speed * 8) / (1024 * 1024), 2)
    upload_mbps = round((upload_speed * 8) / (1024 * 1024), 2)

    return download_mbps, upload_mbps


# ---------------- LOGIN ----------------
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":
        # Validate CSRF token
        validate_csrf_token()
        
        username = request.form["username"]
        password = request.form["password"]

        if username == PARENT_USERNAME and bcrypt.check_password_hash(
            PARENT_PASSWORD_HASH,
            password
        ):

            session["logged_in"] = True
            session["last_activity"] = time.time()
            session.permanent = True

            return redirect(url_for("dashboard"))

        else:

            return render_template(
                "login.html",
                error="Invalid username or password"
            )

    return render_template("login.html")
# ---------------- SESSION TIMEOUT CHECK ----------------
@app.before_request
def check_session_timeout():
    """Check for session timeout on each request"""
    if session.get("logged_in"):
        last_activity = session.get("last_activity")
        if last_activity:
            if time.time() - last_activity > 3600:  # 1 hour
                session.pop("logged_in", None)
                flash("Session expired due to inactivity. Please login again.", "warning")
                return redirect(url_for("login"))
        session["last_activity"] = time.time()

# ---------------- ERROR HANDLERS ----------------
@app.errorhandler(400)
def bad_request(error):
    return render_template("error.html", error_code=400, error_message="Bad Request"), 400

@app.errorhandler(404)
def not_found(error):
    return render_template("error.html", error_code=404, error_message="Page Not Found"), 404

@app.errorhandler(500)
def internal_error(error):
    return render_template("error.html", error_code=500, error_message="Internal Server Error"), 500

# ---------------- DASHBOARD ----------------
@app.route("/")
def dashboard():

    if not session.get("logged_in"):
        return redirect(url_for("login"))
    
    # Update last activity
    session["last_activity"] = time.time()

    alert = "All devices operating normally."

    for d in devices:

        if d["status"] == "ACTIVE":

            d["bandwidth"] = random.randint(5, 100)
            d["last_seen"] = time.strftime("%Y-%m-%d %H:%M:%S")

            if "activity_level" not in d:
                d["activity_level"] = "Low"

            previous_level = d["activity_level"]

            if d["bandwidth"] > 80:
                d["activity_level"] = "High"

            elif d["bandwidth"] > 30:
                d["activity_level"] = "Medium"

            else:
                d["activity_level"] = "Low"

            if previous_level != d["activity_level"]:

                save_log(
                    d["name"],
                    f"Activity changed from {previous_level} to {d['activity_level']}"
                )

                if d["activity_level"] == "High":
                    alert = f"⚠ High bandwidth usage on {d['name']}!"

    if len(devices) == 0:
        alert = "No devices connected."

    total_devices = len(devices)

    active_devices = len([
        d for d in devices
        if d["status"] == "ACTIVE"
    ])

    suspicious_devices = len([
        d for d in devices
        if d["activity_level"] == "High"
    ])

    total_logs = len(get_logs())

    return render_template(
        "dashboard.html",
        devices=devices,
        alert=alert,
        logs=get_logs(),
        total_devices=total_devices,
        active_devices=active_devices,
        suspicious_devices=suspicious_devices,
        total_logs=total_logs
    )


# ---------------- ADD DEVICE ----------------
@app.route("/add_device", methods=["POST"])
def add_device():

    if not session.get("logged_in"):
        return redirect(url_for("login"))

    device_name = request.form.get("device_name")

    if device_name:

        new_device = {
            "name": device_name,
            "status": "ACTIVE",
            "bandwidth": 0,
            "last_seen": time.strftime("%Y-%m-%d %H:%M:%S"),
            "activity_level": "Low"
        }

        devices.append(new_device)

        save_log(device_name, "Device added to network")
        flash(f"{device_name} added successfully!", "success")

    return redirect(url_for("dashboard"))

# ---------------- BLOCK DEVICE ----------------
@app.route("/block_device", methods=["POST"])
def block_device():

    name = request.form.get("device_name")

    for d in devices:
        if d["name"] == name:
            d["status"] = "BLOCKED"
            save_log(name, "Device BLOCKED")
            flash(f"{name} blocked successfully!", "danger")
            break

    return redirect(url_for("dashboard"))

# ---------------- UNBLOCK DEVICE ----------------
@app.route("/unblock_device", methods=["POST"])
def unblock_device():

    name = request.form.get("device_name")

    for d in devices:
        if d["name"] == name:
            d["status"] = "ACTIVE"
            save_log(name, "Device UNBLOCKED")
            flash(f"{name} unblocked successfully!", "success")
            break

    return redirect(url_for("dashboard"))

# ---------------- REMOVE DEVICE ----------------
@app.route("/remove_device", methods=["POST"])
def remove_device():

    name = request.form.get("device_name")

    global devices

    devices = [d for d in devices if d["name"] != name]

    save_log(name, "Device REMOVED")
    flash(f"{name} removed successfully!", "warning")

    return redirect(url_for("dashboard"))

# ---------------- LOGOUT ----------------   
@app.route("/logout")
def logout():
    session.pop("logged_in", None)
    return redirect(url_for("login"))

# ---------------- BANDWIDTH API ----------------

@app.route("/bandwidth")
def get_bandwidth_route():
    global bandwidth_history

    data = []

    # Get real bandwidth
    download, upload = get_bandwidth()
    current_bandwidth = download

    # Store history (keep last 10 values)
    bandwidth_history.append(current_bandwidth)
    if len(bandwidth_history) > 10:
        bandwidth_history.pop(0)

    # Calculate average
    avg_bandwidth = sum(bandwidth_history) / len(bandwidth_history)

    # Detect anomaly
    alert_message = None
    if len(bandwidth_history) > 3:  # avoid false alerts at start
        if current_bandwidth > (avg_bandwidth * 2):
            alert_message = "⚠ Unusual high network usage detected"

    # Update devices
    for d in devices:
        if d["status"] == "ACTIVE":
            d["bandwidth"] = current_bandwidth

            data.append({
                "name": d["name"],
                "bandwidth": d["bandwidth"]
            })

    return jsonify({
        "devices": data,
        "alert": alert_message
    })

# ---------------- DATABASE SETUP ----------------
def init_db():
    conn = sqlite3.connect('network_logs.db')
    cursor = conn.cursor()

    cursor.execute('''
        CREATE TABLE IF NOT EXISTS activity_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device TEXT,
            action TEXT,
            timestamp TEXT
        )
    ''')

    conn.commit()
    conn.close()

    
    # ---------------- SAVE LOG FUNCTION ----------------
def save_log(device, action):
    conn = sqlite3.connect('network_logs.db')
    cursor = conn.cursor()

    cursor.execute(
        "INSERT INTO activity_logs (device, action, timestamp) VALUES (?, ?, ?)",
        (device, action, time.strftime("%Y-%m-%d %H:%M:%S"))
    )

    conn.commit()
    conn.close()
    # ---------------- GET LOGS FUNCTION ----------------
def get_logs():
    conn = sqlite3.connect('network_logs.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT device, action, timestamp
        FROM activity_logs
        ORDER BY id DESC
        LIMIT 5
    """)

    logs = cursor.fetchall()

    conn.close()

    return logs
# ---------------- FORGOT PASSWORD ----------------
@app.route("/forgot_password", methods=["GET", "POST"])
def forgot_password():
    if request.method == "POST":
        # Validate CSRF token
        validate_csrf_token()
        
        username = request.form["username"]

        if username != PARENT_USERNAME:
            return render_template("forgot_password.html", error="User not found")

        return redirect(url_for("security_question"))

    return render_template("forgot_password.html")

# ---------------- SECURITY QUESTION ----------------
@app.route("/security_question", methods=["GET", "POST"])
def security_question():
    if request.method == "POST":
        # Validate CSRF token
        validate_csrf_token()
        
        answer = request.form["answer"].strip().lower()

        if answer == SECURITY_ANSWER:
            session["verified"] = True
            return redirect(url_for("reset_password"))
        else:
            return render_template(
                "security_question.html",
                question=SECURITY_QUESTION,
                error="Incorrect answer"
            )

    return render_template("security_question.html", question=SECURITY_QUESTION)


# ---------------- RESET PASSWORD ----------------
@app.route("/reset_password", methods=["GET", "POST"])
def reset_password():
    global PARENT_PASSWORD_HASH

    if not session.get("verified"):
        return redirect(url_for("login"))

    if request.method == "POST":
        # Validate CSRF token
        validate_csrf_token()
        
        new_password = request.form["new_password"]
        confirm_password = request.form["confirm_password"]

        if new_password != confirm_password:
            return render_template("reset_password.html", error="Passwords do not match")

        PARENT_PASSWORD_HASH = bcrypt.generate_password_hash(
            new_password
        ).decode('utf-8')

        session.pop("verified", None)

        return redirect(url_for("login"))

    return render_template("reset_password.html")

# ---------------- EXPORT LOGS ----------------
@app.route("/export_logs")
def export_logs():

    conn = sqlite3.connect('network_logs.db')
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, device, action, timestamp
        FROM activity_logs
    """)

    logs = cursor.fetchall()

    conn.close()

    def generate():
        yield "ID,Device,Action,Timestamp\n"

        for row in logs:
            yield f"{row[0]},{row[1]},{row[2]},{row[3]}\n"

    return Response(
        generate(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=network_logs.csv"
        }
    )

# ---------------- RUN APP ----------------
if __name__ == "__main__":
    init_db()
    app.run(debug=True)