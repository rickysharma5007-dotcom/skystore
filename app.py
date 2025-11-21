from flask import Flask, render_template, request, redirect, url_for, send_from_directory
from pymongo import MongoClient
import os
from datetime import datetime
from dotenv import load_dotenv

# ------------------------
# Load environment variables
# ------------------------
load_dotenv()

app = Flask(__name__)

# ------------------------
# MongoDB connection
# ------------------------
MONGO_URI = os.environ.get(
    "MONGO_URI",
    "mongodb://localhost:27017/"  # fallback to local MongoDB if .env not set
)

MONGO_DB_NAME = os.environ.get("MONGO_DB_NAME", "SkyStoreDB")  # default DB name

try:
    client = MongoClient(MONGO_URI)
    db = client[MONGO_DB_NAME]
    print(f"Connected to MongoDB at {MONGO_URI}!")
except Exception as e:
    print("MongoDB connection failed:", e)

# ------------------------
# Upload folder setup
# ------------------------
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")

if not os.path.exists(UPLOAD_FOLDER):
    try:
        os.makedirs(UPLOAD_FOLDER, exist_ok=True)
        print(f"Uploads folder created at {UPLOAD_FOLDER}")
    except PermissionError:
        print(f"Permission denied! Please create folder manually: {UPLOAD_FOLDER}")

# ------------------------
# Logging function
# ------------------------
def log_action(username, action, filename=None):
    log_entry = {
        "username": username,
        "action": action,
        "filename": filename,
        "timestamp": datetime.utcnow()
    }
    db.logs.insert_one(log_entry)

# ------------------------
# Routes
# ------------------------
@app.route("/")
def home():
    return render_template("home.html")

@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        user = db.users.find_one({"username": username, "password": password})
        if user:
            log_action(username, "login")
            return redirect(url_for("dashboard", username=username))
        else:
            return "Invalid credentials."

    return render_template("login.html")

@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if db.users.find_one({"username": username}):
            return "User already exists!"

        db.users.insert_one({"username": username, "password": password})
        log_action(username, "register")
        return "Registration successful!"

    return render_template("register.html")

@app.route("/dashboard/<username>")
def dashboard(username):
    files = list(db.files.find({"username": username}))
    return render_template("dashboard.html", username=username, files=files)

@app.route("/upload/<username>", methods=["POST"])
def upload_file(username):
    if 'file' not in request.files:
        return "No file selected!"

    file = request.files['file']
    if file.filename == "":
        return "No file selected!"

    filepath = os.path.join(UPLOAD_FOLDER, file.filename)

    try:
        file.save(filepath)
    except PermissionError:
        return f"Permission denied! Cannot save file at {filepath}"

    db.files.insert_one({
        "username": username,
        "filename": file.filename,
        "filepath": filepath
    })

    log_action(username, "upload", filename=file.filename)
    return redirect(url_for("dashboard", username=username))

@app.route("/view/<username>/<filename>")
def view_file(username, filename):
    return send_from_directory(UPLOAD_FOLDER, filename)

@app.route("/download/<username>/<filename>")
def download_file(username, filename):
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)

# ------------------------
# Run the app
# ------------------------
if __name__ == "__main__":
    app.run(debug=True)
