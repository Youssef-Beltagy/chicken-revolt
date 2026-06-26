# 🐔 Chicken Revolt

A social networking web app for Chicken Revolt startup employees — built as a class project for **DEV 640: Web Programming II**.

---

## What It Does

Chicken Revolt is an internal social platform where company employees can:

- Sign up and log in (restricted to `@chickenrevolt.com` email addresses)
- Edit their profile with a bio and profile photo
- Browse all members and follow / unfollow them
- View who they follow and who follows them
- Send private messages to other members
- Post to a global company feed and engage via emoji reactions and threaded comments

---

## Getting Started (Local Development)

### 1. Clone the repo

```bash
git clone https://github.com/Youssef-Beltagy/chicken-revolt.git
cd chicken-revolt
```

### 2. Create a virtual environment

```bash
python3 -m venv venv
source venv/bin/activate       # Mac / Linux
venv\Scripts\activate          # Windows
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Run the app

```bash
python app.py
```

Open your browser at **http://127.0.0.1:5000**

> Data is stored locally by **Mongita** — an embedded, file-backed
> MongoDB-compatible database. No separate database server is required; the
> data files are created automatically under `data/mongita/` on first run.
> Override the location with the `MONGITA_PATH` environment variable if needed.

> Sign up with a `@chickenrevolt.com` email address to access the app.

---

## User Guide

### Creating an account & signing in

1. Open the app at **http://127.0.0.1:5000** and click **Sign Up**.
2. Register with a `@chickenrevolt.com` email, a unique username (letters and
   numbers, with at least one letter — usernames are case-sensitive), and a
   password (at least 8 characters with an uppercase letter, a lowercase
   letter, a number, and one special character).
3. You're logged in automatically and taken to the Feed.
4. To sign out, click **Log Out** in the nav bar. Log back in anytime via
   **Log In** using either your username **or** your email, plus your password.

### Feed

The Feed is the main page. Type in the composer and click **Post** to share
with everyone. On any post you can:

- **React** — click an emoji to react; click again to undo.
- **Comment** — type in the reply field below a post and click **Reply**.
  Comments appear instantly without reloading the page.
- **Delete** — click the red **Delete** button on your own posts (and the
  ✕ on your own comments). Posts and comments are removed in place.

### Profile

Click **Profile** in the nav bar to view and edit your profile:

- **About Me** — write a short bio.
- **Profile Photo** — upload a JPG image (`.jpg` or `.jpeg`).

Click another user's name anywhere in the app to view their profile.

### Members

The **Members** page lists all other registered users. From here you can:

- **Search** — filter members by name using the search bar.
- **Follow / Unfollow** — toggle the button on any member's card.
- **Message** — jump to that user's board to send them a private message.

### Friends

The **Friends** page shows two lists: **Following** (people you follow) and
**Followers** (people who follow you). You can also view another user's friends
from their profile.

### Messages

All messages are **private** — only you and the recipient can see them.

1. Go to **Messages** (your own board) and choose a recipient from the
   dropdown, or open another user's board via **Message** on their member card
   or profile (the recipient is then that person).
2. Write your message and click **Post**.
3. Use **Delete** to remove a message you sent or one addressed to you.


---

## Tech Stack

| Layer        | Technology                                                                     |
| ------------ | ------------------------------------------------------------------------------ |
| Backend      | Python 3, Flask 2.3+                                                           |
| Templating   | Jinja2                                                                         |
| Frontend     | HTML5, CSS3, JavaScript (ES6)                                                  |
| UI           | Vanilla JavaScript (no framework) + custom CSS                                 |
| Styling      | Custom CSS with CSS custom properties (design tokens)                          |
| Fonts        | Google Fonts — Inter                                                           |
| File Uploads | Werkzeug (secure_filename)                                                     |
| Data Storage | Mongita (embedded, file-backed MongoDB-compatible DB)                          |
| Auth         | Flask sessions (signed cookies); passwords hashed + salted (Werkzeug / scrypt) |
| Security     | CSRF protection (Flask-WTF) + `SameSite`/`HTTPOnly` session cookies            |

---

## Project Structure

```
chicken-revolt/
├── app.py                  # Flask app — all routes and logic
├── requirements.txt        # Python dependencies
├── static/
│   ├── css/
│   │   └── styles.css      # Full custom stylesheet
│   ├── js/
│   │   └── javascript.js   # Vanilla JS helpers (DOM, AJAX/CSRF, relative time)
│   └── uploads/
│       └── default.png     # Default avatar
└── templates/
    ├── _macros.html        # Reusable Jinja macros (avatar)
    ├── base.html           # Base layout with nav bar
    ├── index.html          # Landing / home page
    ├── signup.html         # Registration form
    ├── login.html          # Login form
    ├── logout.html         # Logged-out confirmation
    ├── feed.html           # Global company feed
    ├── profile.html        # User profile page
    ├── members.html        # Member directory
    ├── friends.html        # Following / followers
    └── messages.html       # User message boards
```

---

## Pages & Routes

| Route                          | Page / Action                                          | Auth Required |
| ------------------------------ | ------------------------------------------------------ | ------------- |
| `/`                            | Landing page                                           | No            |
| `/signup`                      | Create account                                         | No            |
| `/login`                       | Log in (AJAX)                                          | No            |
| `/logout`                      | Log out                                                | No            |
| `/check_user`                  | Username availability check (AJAX)                     | No            |
| `/feed`                        | Feed (GET) · post (POST) · delete post (DELETE `?id=`) | Yes           |
| `/post/<id>/comments`          | Add (POST) / delete (DELETE `?cid=`) a comment — AJAX  | Yes           |
| `/post/<id>/reactions/<emoji>` | Toggle a reaction (POST, AJAX)                         | Yes           |
| `/profile`                     | View / edit profile (GET / POST)                       | Yes           |
| `/members`                     | Browse all members                                     | Yes           |
| `/follow`                      | Follow (POST) / unfollow (DELETE) `?target=` — AJAX    | Yes           |
| `/friends`                     | Following / followers                                  | Yes           |
| `/messages`                    | Boards (GET) · send (POST) · delete (DELETE `?mid=`)   | Yes           |

All state-changing requests (POST/DELETE) are CSRF-protected; AJAX calls send
the token via the `X-CSRFToken` header and forms via a hidden `csrf_token`
field. `/check_user` is exempt (read-only lookup).

---

## Notes

- All application data (users, posts, messages, follows) is stored in Mongita, a file-backed MongoDB-compatible database (data files live under `data/mongita/`, gitignored). Integer IDs for posts, messages, and comments are generated via a `counters` collection.
- Uploaded profile photos are stored in `static/uploads/` and are gitignored (except `default.png`).
- Passwords are hashed and salted with Werkzeug (`scrypt`) before storage; plaintext passwords are never persisted.
- All state-changing requests are CSRF-protected (Flask-WTF), and session cookies use `HTTPOnly` + `SameSite=Lax`.

---

## Appendix: Screen Recordings

1. We review group 2's app: [https://drive.google.com/file/d/1mMtYBJDscM8n6B10JAH4fQGGnEUfTRJK](https://drive.google.com/file/d/1mMtYBJDscM8n6B10JAH4fQGGnEUfTRJK)
2. Group 2 reviews our app: [https://drive.google.com/file/d/1ycJOsBqA6VqecWkxOO3c3i3ZlHqY4SVS](https://drive.google.com/file/d/1ycJOsBqA6VqecWkxOO3c3i3ZlHqY4SVS)

---

## Team

- Youssef Beltagy
- Anish Patel
- Haofeng Zhu
- Shlok Wagle

**Course:** DEV 640 — Web Programming II
