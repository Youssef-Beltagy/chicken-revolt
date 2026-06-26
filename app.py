import os
import time
from functools import wraps
from flask import (
    Flask, render_template, request, redirect,
    url_for, session, jsonify, flash
)
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash
from flask_wtf import CSRFProtect
from mongita import MongitaClientDisk

app = Flask(__name__)
# TODO: Load this secret key from a file/volume/env-var when you actually deploy the app
app.secret_key = "chicken-revolt-secret-key-change-in-prod"

# ─────────────────────────────────────────────
# Security: CSRF protection + session cookie hardening
# ─────────────────────────────────────────────
app.config.update(
    SESSION_COOKIE_HTTPONLY=True,   # JS can't read the session cookie
    SESSION_COOKIE_SAMESITE="Lax",  # blocks the cookie on cross-site POST/DELETE
    # SESSION_COOKIE_SECURE=True,    # enable once served over HTTPS
)
# CSRFProtect guards every POST/PUT/PATCH/DELETE. HTML forms send a hidden
# csrf_token field; AJAX sends it in the X-CSRFToken header (see javascript.js).
csrf = CSRFProtect(app)

# ─────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────

UPLOAD_FOLDER   = os.path.join("static", "uploads")
ALLOWED_EXTENSIONS = {"jpg", "jpeg"}
COMPANY_DOMAIN  = "@chickenrevolt.com"
REACTIONS       = ["👍", "❤️", "😂", "😮"]

# Password policy (kept in sync with the client-side check in signup.html)
PASSWORD_MIN_LEN = 8
# The only special characters permitted in a password.
PASSWORD_SPECIAL_CHARS = "!@#$%^&*()-_=+?"

# Mongita (embedded, file-backed MongoDB-compatible DB) settings.
# All data is stored on disk under MONGITA_PATH — no separate DB server needed.
MONGITA_PATH = os.environ.get("MONGITA_PATH", os.path.join("data", "mongita"))
DB_NAME      = os.environ.get("MONGO_DBNAME", "chicken_revolt")

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(MONGITA_PATH, exist_ok=True)

# ─────────────────────────────────────────────
# Mongita persistence (embedded MongoDB-compatible, file-backed)
# ─────────────────────────────────────────────
#
# Collections
#   users    : { _id: <username>, email, password, about, photo }
#   friends  : { user, friend }                    (a follows b)
#   posts    : { id, auth, time, text, reactions: {emoji: [users]}, comments: [..] }
#   messages : { id, auth, recip, time, message }   (private DMs)
#   counters : { _id: "post"|"message"|"comment", seq }   (auto-increment)
#
# The client is created lazily on first use. Mongita stores everything on
# disk under MONGITA_PATH, so there is no separate database server to run.

_client = None


def get_db():
    """Return the application's database, creating the Mongita client lazily."""
    global _client
    if _client is None:
        _client = MongitaClientDisk(MONGITA_PATH)
    return _client[DB_NAME]


def users_col():    return get_db().users
def friends_col():  return get_db().friends
def posts_col():    return get_db().posts
def messages_col(): return get_db().messages
def counters_col(): return get_db().counters


def next_id(name):
    """Increment and return the integer counter for `name`.

    Mongita doesn't support find_one_and_update or upsert-on-update, so we
    read-modify-write with replace_one(upsert=True). The dev server is
    single-process, so this is sufficient here.
    """
    doc = counters_col().find_one({"_id": name})
    seq = (doc["seq"] if doc else 0) + 1
    counters_col().replace_one({"_id": name}, {"_id": name, "seq": seq}, upsert=True)
    return seq


# ─────────────────────────────────────────────
# Helper utilities
# ─────────────────────────────────────────────

def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def valid_company_email(email):
    return email.lower().endswith(COMPANY_DOMAIN)


def validate_username(username):
    """
    Usernames must contain only ASCII letters/digits and at least one letter.

    Restricting to alphanumerics keeps usernames safe in URLs and HTML, and
    requiring a letter rules out all-numeric names.
    """
    if not all(c.isascii() and c.isalnum() for c in username):
        return "Username may only contain letters and numbers."
    if not any(c.isalpha() for c in username):
        return "Username must include at least one letter."
    return None


def validate_password(password, username="", email=""):
    """
    Server-side password strength check.

    Returns an error string if the password is too weak, or None if it
    passes. Rules are intentionally mirrored by the client-side validation
    in signup.html — the client check is only a convenience; this one is
    the authoritative gate.
    """
    if len(password) < PASSWORD_MIN_LEN:
        return f"Password must be at least {PASSWORD_MIN_LEN} characters long."
    if not any(c.islower() for c in password):
        return "Password must include at least one lowercase letter."
    if not any(c.isupper() for c in password):
        return "Password must include at least one uppercase letter."
    if not any(c.isdigit() for c in password):
        return "Password must include at least one number."
    if not any(c in PASSWORD_SPECIAL_CHARS for c in password):
        return ("Password must include at least one special character "
                f"({PASSWORD_SPECIAL_CHARS}).")
    # Only ASCII letters, digits, and the approved specials are allowed.
    invalid = sorted({c for c in password
                      if not (c.isascii() and c.isalnum())
                      and c not in PASSWORD_SPECIAL_CHARS})
    if invalid:
        return ("Password contains characters that are not allowed: "
                f"{' '.join(invalid)}. Allowed special characters are: "
                f"{PASSWORD_SPECIAL_CHARS}")
    # Don't let people use their identity as their password
    # (this is the exact case that slipped through during testing).
    lowered = password.lower()
    if username and lowered == username.lower():
        return "Password must not be the same as your username."
    if email and lowered == email.lower():
        return "Password must not be the same as your email address."
    return None


def verify_password(username, password):
    """Check a submitted password against the stored salted hash."""
    user = users_col().find_one({"_id": username})
    return bool(user) and check_password_hash(user.get("password", ""), password)


def resolve_login(identifier):
    """
    Map a login identifier to a username.

    Accepts either a username (exact, case-sensitive — usernames are
    case-sensitive) or an email address (case-insensitive). Returns the
    matching username, or None if no account matches.
    """
    identifier = identifier.strip()
    if users_col().find_one({"_id": identifier}):
        return identifier
    user = users_col().find_one({"email": identifier.lower()})
    return user["_id"] if user else None


def is_following(user, target):
    return friends_col().count_documents({"user": user, "friend": target}) > 0


def following_list(user):
    return [f["friend"] for f in friends_col().find({"user": user})]


def followers_list(user):
    return [f["user"] for f in friends_col().find({"friend": user})]


def login_required(view_func):
    """
    Decorator for protected routes. Redirects to the login page when there
    is no valid session user, otherwise runs the view.
    """
    @wraps(view_func)
    def wrapped(*args, **kwargs):
        me = session.get("user")
        if not me:
            return redirect(url_for("login"))
        if not users_col().find_one({"_id": me}):
            session.pop("user", None)
            flash("Your session expired — please log in again.")
            return redirect(url_for("login"))
        return view_func(*args, **kwargs)
    return wrapped


def wants_json():
    """True when the request was made via AJAX (and expects a JSON reply)."""
    return request.headers.get("X-Requested-With") == "XMLHttpRequest"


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
        password = request.form.get("password", "")
        confirm  = request.form.get("confirm",  "")

        pw_error    = validate_password(password, username, email)
        uname_error = validate_username(username)

        if not username or not email or not password:
            error = "All fields are required."
        elif not valid_company_email(email):
            error = f"Only {COMPANY_DOMAIN} email addresses are allowed."
        elif uname_error:
            error = uname_error
        elif users_col().find_one({"email": email}):
            error = "An account with that email already exists."
        elif users_col().find_one({"_id": username}):
            error = "That username is already taken."
        elif password != confirm:
            error = "Passwords do not match."
        elif pw_error:
            error = pw_error
        else:
            users_col().insert_one({
                "_id":      username,
                "password": generate_password_hash(password),
                "email":    email,
                "about":    "",
                "photo":    "default.png",
            })
            session["user"] = username
            flash(f"Welcome to Chicken Revolt, {username}!")
            return redirect(url_for("feed"))

    return render_template("signup.html", error=error, domain=COMPANY_DOMAIN)


@app.route("/check_user", methods=["POST"])
@csrf.exempt
def check_user():
    username = request.form.get("username", "").strip()
    taken    = bool(users_col().find_one({"_id": username}))
    return jsonify({"taken": taken})


# ── Login / Logout ──────────────────────────

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("feed"))

    error = None
    if request.method == "POST":
        identifier = request.form.get("username", "").strip()
        password   = request.form.get("password", "")

        # If the user is logging in with an email, it must be a company email.
        if "@" in identifier and not valid_company_email(identifier):
            error = f"Email must be a {COMPANY_DOMAIN} address."
        else:
            username = resolve_login(identifier)
            if username and verify_password(username, password):
                session["user"] = username
                if wants_json():
                    return jsonify({"success": True, "redirect": url_for("feed")})
                flash(f"Welcome back, {username}!")
                return redirect(url_for("feed"))
            else:
                error = "Invalid username/email or password."

        # Failed login. For AJAX, return the error as JSON so the page (and
        # the user's typed input) is preserved instead of reloading.
        if wants_json():
            return jsonify({"success": False, "error": error})

    return render_template("login.html", error=error)


@app.route("/logout")
def logout():
    user = session.pop("user", None)
    return render_template("logout.html", user=user)


# ── Profile ─────────────────────────────────

@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    me   = session["user"]
    view = request.args.get("view", me)

    if request.method == "POST" and view == me:
        update = {"about": request.form.get("about", "").strip()}

        file = request.files.get("photo")
        if file and file.filename:
            if allowed_file(file.filename):
                filename = secure_filename(f"{me}_{file.filename}")
                file.save(os.path.join(UPLOAD_FOLDER, filename))
                update["photo"] = filename
            else:
                flash("Profile photo must be a JPG file (.jpg or .jpeg).")
                return redirect(url_for("profile"))

        users_col().update_one({"_id": me}, {"$set": update})
        flash("Profile updated!")
        return redirect(url_for("profile"))

    profile_user = users_col().find_one({"_id": view})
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
@login_required
def members():
    me = session["user"]

    following = {f["friend"] for f in friends_col().find({"user": me})}
    member_list = [
        {
            "username":  u["_id"],
            "photo":     u.get("photo", "default.png"),
            "about":     u.get("about", ""),
            "following": u["_id"] in following,
        }
        for u in users_col().find({"_id": {"$ne": me}})
    ]

    return render_template("members.html", user=me, members=member_list)


@app.route("/follow", methods=["POST", "DELETE"])
@login_required
def follow():
    me      = session["user"]
    target  = (request.args.get("target") or
               request.form.get("target", "")).strip()

    # ── Follow ──
    if request.method == "POST":
        if (target and target != me
                and users_col().find_one({"_id": target})
                and not is_following(me, target)):
            friends_col().insert_one({"user": me, "friend": target})

    # ── Unfollow ──
    elif request.method == "DELETE":
        friends_col().delete_many({"user": me, "friend": target})

    if wants_json():
        return jsonify({"success": True, "following": is_following(me, target)})

    return redirect(url_for("members"))


# ── Friends ──────────────────────────────────

@app.route("/friends")
@login_required
def friends_page():
    me   = session["user"]
    view = request.args.get("view", me)

    photos = {u["_id"]: u.get("photo", "default.png") for u in users_col().find()}

    return render_template("friends.html",
                           user=me,
                           view=view,
                           photos=photos,
                           following=following_list(view),
                           followers=followers_list(view))


# ── Messages ────────────────────────────────

@app.route("/messages", methods=["GET", "POST", "DELETE"])
@login_required
def messages_page():
    me    = session["user"]
    view  = request.args.get("view",  me)

    # ── Create a message (always private) ──
    if request.method == "POST":
        text = request.form.get("message", "").strip()
        # All messages are private. The recipient is the person whose board
        # you're posting on; on your own board you choose one from the form.
        if view == me:
            recip = request.form.get("recip", "").strip()
        else:
            recip = view

        if text and recip and users_col().find_one({"_id": recip}):
            messages_col().insert_one({
                "id":      next_id("message"),
                "auth":    me,
                "recip":   recip,
                "time":    int(time.time()),
                "message": text,
            })
        return redirect(url_for("messages_page", view=view))

    # ── Erase a message ──
    if request.method == "DELETE":
        mid = request.args.get("mid", type=int)
        # Authorize against the session user only — never the client-supplied
        # `view`. You may erase a message you authored or one addressed to you.
        erased = False
        if mid is not None:
            msg = messages_col().find_one({"id": mid})
            if msg and (msg["auth"] == me or msg["recip"] == me):
                erased = messages_col().delete_one({"id": mid}).deleted_count > 0
        return jsonify({"success": erased})

    # ── Render the board (GET) ──
    # All messages are private DMs, so a message is visible here when both
    # the current user and the viewed user are participants. (Mongita can't
    # evaluate $or, so we filter in Python.)
    visible = [
        m for m in messages_col().find()
        if me in (m["auth"], m["recip"]) and view in (m["auth"], m["recip"])
    ]
    visible.sort(key=lambda m: m["time"], reverse=True)

    view_user = users_col().find_one({"_id": view})
    view_profile = view_user or {"photo": "default.png", "about": "", "email": ""}
    all_users = [u["_id"] for u in users_col().find({"_id": {"$ne": me}})]

    return render_template("messages.html",
                           user=me,
                           view=view,
                           view_profile=view_profile,
                           messages=visible,
                           all_users=all_users)


# ── Global Feed ─────────────────────────────

@app.route("/feed", methods=["GET", "POST", "DELETE"])
@login_required
def feed():
    me = session["user"]

    # ── Create a post ──
    if request.method == "POST":
        text = request.form.get("text", "").strip()
        if text:
            posts_col().insert_one({
                "id":        next_id("post"),
                "auth":      me,
                "time":      int(time.time()),
                "text":      text,
                "reactions": {r: [] for r in REACTIONS},
                "comments":  [],
            })
        return redirect(url_for("feed"))

    # ── Delete a post ──
    if request.method == "DELETE":
        pid = request.args.get("id", type=int)
        deleted = False
        if pid is not None:
            result = posts_col().delete_one({"id": pid, "auth": me})
            deleted = result.deleted_count > 0
        return jsonify({"success": deleted})

    # ── Render the feed (GET) ──
    posts = list(posts_col().find().sort("time", -1))
    users_map = {u["_id"]: u for u in users_col().find()}
    follower_count = friends_col().count_documents({"friend": me})

    return render_template("feed.html",
                           user=me,
                           posts=posts,
                           reactions=REACTIONS,
                           users=users_map,
                           follower_count=follower_count)


# ── Comment on a post ────────────────────────

@app.route("/post/<int:post_id>/comments", methods=["POST", "DELETE"])
@login_required
def add_comment(post_id):
    me   = session["user"]
    post = posts_col().find_one({"id": post_id})

    # ── Delete a comment (author-only) ──
    if request.method == "DELETE":
        cid = request.args.get("cid", type=int)
        removed = False
        if post and cid is not None:
            kept = [c for c in post["comments"]
                    if not (c["id"] == cid and c["auth"] == me)]
            if len(kept) != len(post["comments"]):
                posts_col().update_one({"id": post_id},
                                       {"$set": {"comments": kept}})
                removed = True
        return jsonify({"success": removed})

    text = request.form.get("text", "").strip()

    if not post or not text:
        if wants_json():
            return jsonify({"success": False})
        return redirect(url_for("feed") + f"#post-{post_id}")

    new_comment = {
        "id":   next_id("comment"),
        "auth": me,
        "time": int(time.time()),
        "text": text,
    }
    posts_col().update_one({"id": post_id}, {"$push": {"comments": new_comment}})

    if wants_json():
        me_user = users_col().find_one({"_id": me}) or {}
        return jsonify({"success": True, "comment": new_comment,
                        "photo": me_user.get("photo", "default.png")})

    return redirect(url_for("feed") + f"#post-{post_id}")


# ── React to a post ──────────────────────────

@app.route("/post/<int:post_id>/reactions/<emoji>", methods=["POST"])
@login_required
def react(post_id, emoji):
    me   = session["user"]
    post = posts_col().find_one({"id": post_id})

    reacted = False
    count   = 0
    if post and emoji in REACTIONS:
        reactor_list = post["reactions"].get(emoji, [])
        if me in reactor_list:
            reactor_list.remove(me)
        else:
            reactor_list.append(me)
        post["reactions"][emoji] = reactor_list
        posts_col().update_one({"id": post_id},
                               {"$set": {"reactions": post["reactions"]}})
        reacted = me in reactor_list
        count   = len(reactor_list)

    if wants_json():
        return jsonify({"reacted": reacted, "count": count})

    return redirect(url_for("feed") + f"#post-{post_id}")


# ─────────────────────────────────────────────

if __name__ == "__main__":
    app.run(debug=True)
