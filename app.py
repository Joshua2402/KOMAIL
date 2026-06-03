from flask import Flask, render_template, request, redirect, session
import json
import os
import hashlib

app = Flask(__name__)
app.secret_key = "komail_secret"

# Utiliser les chemins absolus basés sur le répertoire du script
ACCOUNTS_FILE = os.path.join(os.path.dirname(__file__), "accounts.json")
MESSAGES_FILE = os.path.join(os.path.dirname(__file__), "messages.json")


# -----------------------------
# OUTILS
# -----------------------------
def hash_password(p):
    return hashlib.sha256(p.encode()).hexdigest()


def is_valid_email(email):
    """Valide que l'email contient @ et un domaine"""
    return email.count("@") == 1 and "." in email.split("@")[1]


def is_valid_password(password):
    """Valide que le mot de passe fait au moins 8 caractères avec majuscule et chiffre"""
    return (
        len(password) >= 8
        and any(c.isupper() for c in password)
        and any(c.isdigit() for c in password)
    )


def load_accounts():
    if not os.path.exists(ACCOUNTS_FILE):
        return []
    with open(ACCOUNTS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_accounts(data):
    with open(ACCOUNTS_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


def load_messages():
    if not os.path.exists(MESSAGES_FILE):
        return []
    with open(MESSAGES_FILE, "r", encoding="utf-8") as f:
        return json.load(f)


def save_messages(data):
    with open(MESSAGES_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)


# -----------------------------
# ROUTES
# -----------------------------
@app.route("/")
def home():
    return redirect("/login")


# -----------------------------
# REGISTER
# -----------------------------
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        # Valider l'email
        if not email or not is_valid_email(email):
            return "❌ Email invalide! Doit contenir @ et un domaine.", 400

        # Valider le mot de passe
        if not password or not is_valid_password(password):
            return "❌ Mot de passe invalide! Minimum 8 caractères avec majuscule et chiffre.", 400

        accounts = load_accounts()

        # Vérifier que l'email n'existe pas déjà
        if any(a["email"] == email for a in accounts):
            return "❌ Email déjà existant!", 400

        accounts.append({
            "email": email,
            "password_hash": hash_password(password)
        })

        save_accounts(accounts)

        return redirect("/login")

    return render_template("register.html")


# -----------------------------
# LOGIN
# -----------------------------
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        if not email or not password:
            return "❌ Email et mot de passe requis!", 400

        password_hash = hash_password(password)
        accounts = load_accounts()

        user = next(
            (a for a in accounts if a["email"] == email and a["password_hash"] == password_hash),
            None
        )

        if user:
            session["user"] = email
            return redirect("/inbox")

        return "❌ Email ou mot de passe incorrect!", 401

    return render_template("login.html")


# -----------------------------
# INBOX
# -----------------------------
@app.route("/inbox")
def inbox():
    if "user" not in session:
        return redirect("/login")

    messages = load_messages()

    user_messages = [
        m for m in messages if m["recipient"] == session["user"]
    ]

    return render_template("inbox.html", messages=user_messages, user=session["user"])


# -----------------------------
# SEND MESSAGE
# -----------------------------
@app.route("/send", methods=["GET", "POST"])
def send():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        messages = load_messages()

        messages.append({
            "sender": session["user"],
            "recipient": request.form["recipient"],
            "subject": request.form["subject"],
            "body": request.form["body"],
            "read": False
        })

        save_messages(messages)

        return redirect("/inbox")

    return render_template("send.html")


# -----------------------------
# LOGOUT
# -----------------------------
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=3000, debug=False)