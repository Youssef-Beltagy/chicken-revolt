import os
import json
import time
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, flash
)
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "chicken-revolt-secret-key-change-in-prod"

# ─────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────

UPLOAD_FOLDER   = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif"}
DB_FILE         = os.path.join("data", "db.json")
COMPANY_DOMAIN  = "@chickenrevolt.com"
REACTIONS       = ["👍", "❤️", "😂", "😮"]

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs("data", exist_ok=True)

# ─────────────────────────────────────────────
# In-memory data stores
# ─────────────────────────────────────────────

users    = {}
friends  = []
messages = []
posts    = []

msg_id_counter     = [1]
post_id_counter    = [1]
comment_id_counter = [1]

# ─────────────────────────────────────────────
# JSON persistence  (swap these two functions
# for real DB calls in the next milestone)
# ─────────────────────────────────────────────

def load_db():
    """Load all data from db.json into memory on startup."""
    global users, friends, messages, posts
    if not os.path.exists(DB_FILE):
        return
    try:
        with open(DB_FILE, "r") as f:
            data = json.load(f)
        users    = data.get("users",    {})
        friends  = data.get("friends",  [])
        messages = data.get("messages", [])
        posts    = data.get("posts",    [])
        msg_id_counter[0]     = data.get("msg_id_counter",     1)
        post_id_counter[0]    = data.get("post_id_counter",    1)
        comment_id_counter[0] = data.get("comment_id_counter", 1)
    except (json.JSONDecodeError, KeyError):
        pass   # corrupted file — start fresh


def save_db():
    """Persist the current in-memory state to db.json."""
    with open(DB_FILE, "w") as f:
        json.dump({
            "users":              users,
            "friends":            friends,
            "messages":           messages,
            "posts":              posts,
            "msg_id_counter":     msg_id_counter[0],
            "post_id_counter":    post_id_counter[0],
            "comment_id_counter": comment_id_counter[0],
        }, f, indent=2, ensure_ascii=False)


# Load saved data when the app starts
load_db()

# ─────────────────────────────────────────────
# Helper utilities
# ─────────────────────────────────────────────

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def valid_company_email(email):
    return email.lower().endswith(COMPANY_DOMAIN)


def is_following(user, target):
    return any(f["user"] == user and f["friend"] == target for f in friends)


def mutual_friends(user):
    following = {f["friend"] for f in friends if f["user"] == user}
    followers = {f["user"]   for f in friends if f["friend"] == user}
    return following & followers


def following_list(user):
    return [f["friend"] for f in friends if f["user"] == user]


def followers_list(user):
    return [f["user"] for f in friends if f["friend"] == user]


def require_login():
    """
    Call at the top of every protected route.
    Returns a redirect on failure, None when all clear.
    """
    me = session.get("user")
    if not me:
        return redirect(url_for("login"))
    if me not in users:
        session.pop("user", None)
        flash("Your session expired — please log in again.")
        return redirect(url_for("login"))
    return None


# ─────────────────────────────────────────────
# Routes
# ─────────────────────────────────────────────

@app.route("/")
def index():
    user = session.get("user")
    return render_template("index.html", user=user)


# ── Signup ──────────────────────────────────

@app.route("/signup", methods=["GET", "POST"])
def signup():
    if session.get("user"):
        return redirect(url_for("feed"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        email    = request.form.get("email",    "").strip().lower()
        password = request.form.get("password", "").strip()
        confirm  = request.form.get("confirm",  "").strip()

        if not username or not email or not password:
            error = "All fields are required."
        elif not valid_company_email(email):
            error = f"Only {COMPANY_DOMAIN} email addresses are allowed."
        elif any(u["email"] == email for u in users.values()):
            error = "An account with that email already exists."
        elif username in users:
            error = "That username is already taken."
        elif password != confirm:
            error = "Passwords do not match."
        else:
            users[username] = {
                "password": password,
                "email":    email,
                "about":    "",
                "photo":    "default.png",
            }
            save_db()
            session["user"] = username
            flash(f"Welcome to Chicken Revolt, {username}!")
            return redirect(url_for("feed"))

    return render_template("signup.html", error=error, domain=COMPANY_DOMAIN)


@app.route("/check_user", methods=["POST"])
def check_user():
    username = request.form.get("username", "").strip()
    taken    = username in users
    return jsonify({"taken": taken})


# ── Login / Logout ──────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("feed"))

    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "").strip()

        if username in users and users[username]["password"] == password:
            session["user"] = username
            flash(f"Welcome back, {username}!")
            return redirect(url_for("feed"))
        else:
            error = "Invalid username or password."

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    user = session.pop("user", None)
    return render_template("logout.html", user=user)


# ── Profile ─────────────────────────────────

@app.route("/profile", methods=["GET", "POST"])
def profile():
    redir = require_login()
    if redir: return redir

    me   = session["user"]
    view = request.args.get("view", me)

    if request.method == "POST" and view == me:
        about = request.form.get("about", "").strip()
        users[me]["about"] = about

        file = request.files.get("photo")
        if file and file.filename and allowed_file(file.filename):
            filename = secure_filename(f"{me}_{file.filename}")
            file.save(os.path.join(UPLOAD_FOLDER, filename))
            users[me]["photo"] = filename

        save_db()
        flash("Profile updated!")
        return redirect(url_for("profile"))

    profile_user = users.get(view)
    if not profile_user:
        flash("User not found.")
        return redirect(url_for("members"))

    return render_template("profile.html",
                           user=me,
                           view=view,
                           profile=profile_user,
                           is_me=(view == me))


# ── Members directory ────────────────────────

@app.route("/members")
def members():
    redir = require_login()
    if redir: return redir

    me     = session["user"]
    add    = request.args.get("add",    None)
    remove = request.args.get("remove", None)

    if add and add in users and add != me:
        if not is_following(me, add):
            friends.append({"user": me, "friend": add})
            save_db()

    if remove and remove in users:
        before = len(friends)
        friends[:] = [f for f in friends
                      if not (f["user"] == me and f["friend"] == remove)]
        if len(friends) != before:
            save_db()

    member_list = [
        {
            "username":  u,
            "photo":     data["photo"],
            "about":     data["about"],
            "following": is_following(me, u),
        }
        for u, data in users.items() if u != me
    ]

    return render_template("members.html", user=me, members=member_list)


# ── Friends ──────────────────────────────────

@app.route("/friends")
def friends_page():
    redir = require_login()
    if redir: return redir

    me   = session["user"]
    view = request.args.get("view", me)

    return render_template("friends.html",
                           user=me,
                           view=view,
                           mutuals=list(mutual_friends(view)),
                           following=following_list(view),
                           followers=followers_list(view))


# ── Messages ────────────────────────────────

@app.route("/messages", methods=["GET", "POST"])
def messages_page():
    redir = require_login()
    if redir: return redir

    me    = session["user"]
    view  = request.args.get("view",  me)
    erase = request.args.get("erase", None)

    if erase:
        mid    = int(erase)
        before = len(messages)
        messages[:] = [
            m for m in messages
            if not (m["id"] == mid and (m["auth"] == me or m["recip"] == view))
        ]
        if len(messages) != before:
            save_db()

    if request.method == "POST":
        text  = request.form.get("message", "").strip()
        recip = request.form.get("recip",   view).strip()
        pm    = request.form.get("pm", "0")

        if text:
            messages.append({
                "id":      msg_id_counter[0],
                "auth":    me,
                "recip":   recip,
                "pm":      pm,
                "time":    int(time.time()),
                "message": text,
            })
            msg_id_counter[0] += 1
            save_db()
        return redirect(url_for("messages_page", view=view))

    visible = []
    for m in messages:
        involves_view = (m["auth"] == view or m["recip"] == view)
        if not involves_view:
            continue
        if m["pm"] == "1":
            if me == m["auth"] or me == m["recip"]:
                visible.append(m)
        else:
            visible.append(m)

    view_profile = users.get(view, {"photo": "default.png", "about": "", "email": ""})

    return render_template("messages.html",
                           user=me,
                           view=view,
                           view_profile=view_profile,
                           messages=sorted(visible, key=lambda m: m["time"], reverse=True),
                           all_users=[u for u in users if u != me])


# ── Global Feed ─────────────────────────────

@app.route("/feed", methods=["GET", "POST"])
def feed():
    redir = require_login()
    if redir: return redir

    me = session["user"]

    if request.method == "POST":
        text = request.form.get("text", "").strip()
        if text:
            posts.append({
                "id":        post_id_counter[0],
                "auth":      me,
                "time":      int(time.time()),
                "text":      text,
                "reactions": {r: [] for r in REACTIONS},
                "comments":  [],
            })
            post_id_counter[0] += 1
            save_db()
        return redirect(url_for("feed"))

    return render_template("feed.html",
                           user=me,
                           posts=sorted(posts, key=lambda p: p["time"], reverse=True),
                           reactions=REACTIONS,
                           users=users)


# ── Comment on a post ────────────────────────

@app.route("/post/<int:post_id>/comment", methods=["POST"])
def add_comment(post_id):
    redir = require_login()
    if redir: return redir

    me   = session["user"]
    text = request.form.get("text", "").strip()
    post = next((p for p in posts if p["id"] == post_id), None)

    new_comment = None
    if post and text:
        new_comment = {
            "id":   comment_id_counter[0],
            "auth": me,
            "time": int(time.time()),
            "text": text,
        }
        post["comments"].append(new_comment)
        comment_id_counter[0] += 1
        save_db()

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        if new_comment:
            return jsonify({"success": True, "comment": new_comment,
                            "photo": users[me].get("photo", "default.png")})
        return jsonify({"success": False})

    return redirect(url_for("feed") + f"#post-{post_id}")


# ── React to a post ──────────────────────────

@app.route("/post/<int:post_id>/react/<emoji>")
def react(post_id, emoji):
    redir = require_login()
    if redir: return redir

    me   = session["user"]
    post = next((p for p in posts if p["id"] == post_id), None)

    reacted = False
    count   = 0
    if post and emoji in REACTIONS:
        reactor_list = post["reactions"][emoji]
        if me in reactor_list:
            reactor_list.remove(me)
        else:
            reactor_list.append(me)
        save_db()
        reacted = me in reactor_list
        count   = len(reactor_list)

    if request.headers.get("X-Requested-With") == "XMLHttpRequest":
        return jsonify({"reacted": reacted, "count": count})

    return redirect(url_for("feed") + f"#post-{post_id}")


# ── Delete a post ────────────────────────────

@app.route("/post/<int:post_id>/delete")
def delete_post(post_id):
    redir = require_login()
    if redir: return redir

    me = session["user"]
    before = len(posts)
    posts[:] = [p for p in posts if not (p["id"] == post_id and p["auth"] == me)]
    if len(posts) != before:
        save_db()

    return redirect(url_for("feed"))


# ─────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True)
