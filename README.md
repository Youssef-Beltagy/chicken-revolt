# 🐔 Chicken Revolt

A social networking web app for Chicken Revolt startup employees — built as a class project for **DEV 640: Web Programming II**.

---

## What It Does

Chicken Revolt is an internal social platform where company employees can:

- Sign up and log in (restricted to `@chickenrevolt.com` email addresses)
- Edit their profile with a bio and profile photo
- Browse all members and follow / unfollow them
- View following, followers, and mutual friends
- Post messages on any user's board (public or private whisper)
- Post to a global company feed and engage via emoji reactions and threaded comments

---

## Tech Stack

| Layer | Technology |
|---|---|
| Backend | Python 3, Flask 2.3+ |
| Templating | Jinja2 |
| Frontend | HTML5, CSS3, JavaScript (ES6) |
| UI Framework | jQuery 2.2.4, jQuery Mobile 1.4.5 |
| Styling | Custom CSS with CSS custom properties (design tokens) |
| Fonts | Google Fonts — Inter |
| File Uploads | Werkzeug (secure_filename) |
| Data Storage | JSON file (`data/db.json`) — temporary skeleton DB |
| Auth | Flask sessions (signed cookies) |

---

## Project Structure

```
chicken-revolut/
├── app.py                  # Flask app — all routes and logic
├── requirements.txt        # Python dependencies
├── data/
│   └── db.json             # Auto-generated JSON database (gitignored)
├── static/
│   ├── css/
│   │   └── styles.css      # Full custom stylesheet
│   ├── js/
│   │   └── javascript.js   # Helper utilities (O, S, C functions)
│   └── uploads/
│       └── default.png     # Default avatar
└── templates/
    ├── base.html           # Base layout with nav bar
    ├── index.html          # Landing / home page
    ├── signup.html         # Registration form
    ├── login.html          # Login form
    ├── logout.html         # Logged-out confirmation
    ├── feed.html           # Global company feed
    ├── profile.html        # User profile page
    ├── members.html        # Member directory
    ├── friends.html        # Following / followers / mutuals
    └── messages.html       # User message boards
```

---

## Pages & Routes

| Route | Page | Auth Required |
|---|---|---|
| `/` | Landing page | No |
| `/signup` | Create account | No |
| `/login` | Log in | No |
| `/logout` | Log out | No |
| `/feed` | Global feed | Yes |
| `/profile` | View / edit profile | Yes |
| `/members` | Browse all members | Yes |
| `/friends` | Following / followers | Yes |
| `/messages` | Message boards | Yes |
| `/post/<id>/react/<emoji>` | React to a post (AJAX) | Yes |
| `/post/<id>/comment` | Comment on a post (AJAX) | Yes |
| `/post/<id>/delete` | Delete a post | Yes |
| `/check_user` | Username availability check | No |

---

## Getting Started (Local Development)

### 1. Clone the repo

```bash
git clone https://github.com/Youssef-Beltagy/chicken-revolut.git
cd chicken-revolut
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

> Sign up with a `@chickenrevolt.com` email address to access the app.

---

## Notes

- `data/db.json` is gitignored — it is auto-created on first run and persists all data between server restarts.
- Uploaded profile photos are stored in `static/uploads/` and are also gitignored (except `default.png`).
- Passwords are currently stored in plain text — this will be replaced with bcrypt hashing in a future milestone.
- The JSON file store is a temporary skeleton — it will be replaced with a proper relational database (SQLite or MySQL) in the next milestone.

---

## Team

- Anish Patel
- Youssef Beltagy
- Shlok Wagle
- Haofeng Zhu

**Course:** DEV 640 — Web Programming II
