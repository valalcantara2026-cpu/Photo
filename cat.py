import os
import io
import uuid
import hmac
import hashlib
import sqlite3
from pathlib import Path
from datetime import datetime, date, timedelta

import pandas as pd
import streamlit as st
from PIL import Image, ImageOps, UnidentifiedImageError

# ============================================================
# LUMIÈRE — COMMUNITY PHOTO GALLERY
# ============================================================

st.set_page_config(
    page_title="Lumière | Community Photo Gallery",
    page_icon="📸",
    layout="wide",
    initial_sidebar_state="expanded",
)

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "albums.db"
UPLOAD_DIR = BASE_DIR / "uploads"
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# Local-development defaults. For public deployment, set these
# as environment variables or Streamlit secrets and change the password.
ADMIN_USERNAME = os.getenv("LUMIERE_ADMIN_USERNAME", "Barats")
ADMIN_PASSWORD = os.getenv("LUMIERE_ADMIN_PASSWORD", "12345678")
MAX_IMAGE_MB = 15
ALLOWED_FORMATS = {"JPEG": ".jpg", "PNG": ".png", "WEBP": ".webp"}

# ============================================================
# DESIGN SYSTEM — HIGH CONTRAST, RESPONSIVE, VIBRANT
# ============================================================

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Playfair+Display:wght@600;700;800&display=swap');

    :root {
        --ink: #18251F;
        --muted: #52645A;
        --paper: #F5F8F2;
        --surface: #FFFFFF;
        --green: #176B45;
        --green-dark: #104A34;
        --mint: #DDF5E7;
        --lime: #D8F36A;
        --orange: #FFB36B;
        --line: #D7E2D8;
    }

    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif !important;
    }

    .stApp {
        background:
          radial-gradient(circle at 8% 5%, rgba(216,243,106,.22), transparent 24%),
          radial-gradient(circle at 92% 15%, rgba(255,179,107,.18), transparent 25%),
          linear-gradient(135deg, #F7FAF4 0%, #EEF6EF 55%, #F8F5ED 100%) !important;
        color: var(--ink) !important;
    }

    .block-container {
        max-width: 1540px;
        padding-top: 1.7rem;
        padding-bottom: 3.5rem;
    }

    /* Main text: explicit dark text on the light canvas */
    .stApp p, .stApp li, .stApp label, .stApp small,
    .stApp [data-testid="stMarkdownContainer"] {
        color: var(--ink);
    }

    .stApp h1, .stApp h2, .stApp h3, .stApp h4,
    .stApp h5, .stApp h6 {
        color: #173B2B !important;
        font-family: 'Playfair Display', serif !important;
        letter-spacing: -.02em;
    }

    [data-testid="stCaptionContainer"],
    [data-testid="stCaptionContainer"] * {
        color: #52645A !important;
    }

    /* Sidebar is intentionally dark, therefore all ordinary text is light. */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, #123D2C 0%, #176B45 58%, #0D3527 100%) !important;
        border-right: 1px solid rgba(255,255,255,.14);
    }

    section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] *,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] span,
    section[data-testid="stSidebar"] small,
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3 {
        color: #FFFFFF !important;
    }

    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] * {
        color: #D7EBDD !important;
    }

    /* Sidebar input controls keep a light surface and dark entered text. */
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] textarea {
        background: #FFFFFF !important;
        color: #18251F !important;
        -webkit-text-fill-color: #18251F !important;
    }

    .hero {
        position: relative;
        overflow: hidden;
        padding: clamp(25px, 4vw, 48px);
        margin-bottom: 26px;
        border-radius: 25px;
        background: linear-gradient(115deg, #103D2C 0%, #176B45 56%, #39945C 100%);
        box-shadow: 0 18px 45px rgba(18, 75, 49, .18);
    }

    .hero:after {
        content: "✦";
        position: absolute;
        right: 5%;
        top: -48px;
        font-size: 210px;
        line-height: 1;
        color: rgba(255,255,255,.09);
        pointer-events: none;
    }

    .hero h1, .hero h2, .hero p, .hero span {
        color: #FFFFFF !important;
        position: relative;
        z-index: 1;
    }

    .hero h1, .hero h2 {
        font-size: clamp(2rem, 4vw, 3rem) !important;
        margin-bottom: .45rem;
    }

    .hero p {
        color: #E7F7EA !important;
        font-size: 1.04rem;
        max-width: 760px;
        margin-bottom: 0;
    }

    .eyebrow {
        color: #E3F5A5 !important;
        text-transform: uppercase;
        letter-spacing: .17em;
        font-size: .74rem;
        font-weight: 800;
        margin-bottom: 10px;
    }

    /* Buttons: dark green fill + white text, including nested spans. */
    .stButton > button, .stDownloadButton > button,
    .stFormSubmitButton > button {
        background: linear-gradient(120deg, #176B45, #218454) !important;
        color: #FFFFFF !important;
        border: 1px solid #176B45 !important;
        border-radius: 12px !important;
        min-height: 44px;
        font-weight: 700 !important;
        box-shadow: 0 5px 14px rgba(23,107,69,.12);
        transition: transform .15s ease, box-shadow .15s ease;
    }

    .stButton > button *, .stDownloadButton > button *,
    .stFormSubmitButton > button * {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }

    .stButton > button:hover, .stDownloadButton > button:hover,
    .stFormSubmitButton > button:hover {
        background: #104A34 !important;
        border-color: #104A34 !important;
        transform: translateY(-1px);
        box-shadow: 0 8px 18px rgba(16,74,52,.2);
    }

    .stButton > button:focus, .stDownloadButton > button:focus {
        outline: 3px solid #D8F36A !important;
        outline-offset: 2px;
    }

    /* Inputs */
    .stTextInput input, .stTextArea textarea, .stNumberInput input,
    .stDateInput input, [data-baseweb="input"] input {
        background: #FFFFFF !important;
        color: #18251F !important;
        -webkit-text-fill-color: #18251F !important;
        border: 1px solid #AFC4B4 !important;
        border-radius: 10px !important;
    }

    .stTextInput input::placeholder, .stTextArea textarea::placeholder {
        color: #687A6E !important;
        -webkit-text-fill-color: #687A6E !important;
        opacity: 1 !important;
    }

    .stTextInput label, .stTextArea label, .stSelectbox label,
    .stMultiSelect label, .stNumberInput label, .stDateInput label,
    .stFileUploader label, .stCheckbox label, .stRadio label {
        color: #20372A !important;
        font-weight: 600 !important;
    }

    /* Select controls and dropdown popovers */
    .stSelectbox [data-baseweb="select"],
    .stMultiSelect [data-baseweb="select"] {
        background: #FFFFFF !important;
        border-radius: 10px !important;
    }

    .stSelectbox [data-baseweb="select"] *,
    .stMultiSelect [data-baseweb="select"] * {
        color: #18251F !important;
    }

    div[data-baseweb="popover"], div[data-baseweb="menu"],
    div[role="listbox"] {
        background: #FFFFFF !important;
    }

    div[data-baseweb="popover"] *, div[data-baseweb="menu"] *,
    div[role="listbox"] *, div[role="option"] {
        color: #18251F !important;
    }

    /* Tabs: visible inactive and active labels. */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
        border-bottom: 1px solid #D7E2D8;
    }

    .stTabs [data-baseweb="tab"] {
        background: #E6EFE7 !important;
        border-radius: 10px 10px 0 0 !important;
        padding: 11px 16px !important;
    }

    .stTabs [data-baseweb="tab"] p,
    .stTabs [data-baseweb="tab"] span {
        color: #254333 !important;
        font-weight: 700 !important;
    }

    .stTabs [aria-selected="true"] {
        background: #176B45 !important;
        border-bottom: 3px solid #D8F36A !important;
    }

    .stTabs [aria-selected="true"] p,
    .stTabs [aria-selected="true"] span {
        color: #FFFFFF !important;
    }

    /* Cards, metrics, expanders */
    [data-testid="stMetric"] {
        background: #FFFFFF !important;
        border: 1px solid var(--line) !important;
        border-radius: 17px !important;
        padding: 18px 20px !important;
        box-shadow: 0 7px 20px rgba(28,65,42,.055);
    }

    [data-testid="stMetricLabel"],
    [data-testid="stMetricLabel"] * {
        color: #52645A !important;
        font-weight: 700 !important;
    }

    [data-testid="stMetricValue"],
    [data-testid="stMetricValue"] * {
        color: #176B45 !important;
        font-weight: 800 !important;
    }

    [data-testid="stExpander"] {
        background: #FFFFFF !important;
        border: 1px solid var(--line) !important;
        border-radius: 13px !important;
    }

    [data-testid="stExpander"] summary,
    [data-testid="stExpander"] summary * {
        color: #20372A !important;
        font-weight: 650 !important;
    }

    /* Alerts */
    [data-testid="stAlert"] {
        border-radius: 13px !important;
    }

    [data-testid="stAlert"] p,
    [data-testid="stAlert"] span,
    [data-testid="stAlert"] [data-testid="stMarkdownContainer"] {
        color: #183528 !important;
        -webkit-text-fill-color: #183528 !important;
    }

    /* Uploader */
    [data-testid="stFileUploader"] {
        background: #FFFFFF !important;
        border: 2px dashed #79A88A !important;
        border-radius: 16px !important;
        padding: 14px !important;
    }

    [data-testid="stFileUploaderDropzone"] {
        background: #F0F8F1 !important;
        border-radius: 12px !important;
    }

    [data-testid="stFileUploaderDropzone"] *,
    [data-testid="stFileUploader"] small {
        color: #20372A !important;
        -webkit-text-fill-color: #20372A !important;
    }

    [data-testid="stFileUploaderDropzone"] button {
        background: #176B45 !important;
        color: #FFFFFF !important;
    }

    [data-testid="stFileUploaderDropzone"] button * {
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
    }

    /* Dataframe/table */
    [data-testid="stDataFrame"], [data-testid="stTable"] {
        background: #FFFFFF !important;
        border: 1px solid #D7E2D8 !important;
        border-radius: 12px !important;
    }

    /* Checkboxes, radio, date picker */
    .stCheckbox label *, .stRadio label * {
        color: #20372A !important;
    }

    [data-baseweb="calendar"] {
        background: #FFFFFF !important;
    }

    [data-baseweb="calendar"] * {
        color: #18251F !important;
    }

    /* Image gallery */
    [data-testid="stImage"] img {
        border-radius: 15px !important;
        border: 1px solid #D7E2D8;
        box-shadow: 0 8px 20px rgba(24,55,36,.08);
    }

    .photo-meta {
        background: #FFFFFF;
        border: 1px solid #DCE7DD;
        border-radius: 0 0 14px 14px;
        padding: 12px;
        margin-top: -4px;
    }

    .footer {
        text-align: center;
        color: #52645A !important;
        font-size: 13px;
        padding: 26px 0 8px;
    }

    .footer strong { color: #176B45 !important; }

    hr { border-color: #D7E2D8 !important; }

    @media (max-width: 768px) {
        .block-container { padding: 1rem 1rem 2.5rem; }
        .hero { padding: 25px 22px; border-radius: 18px; }
        .hero h1, .hero h2 { font-size: 1.9rem !important; }
        .stTabs [data-baseweb="tab"] { padding: 8px 10px !important; }
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# ============================================================
# DATABASE
# ============================================================

def get_db():
    conn = sqlite3.connect(DB_PATH, timeout=30, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute("PRAGMA journal_mode = WAL")
    return conn


def init_db():
    with get_db() as conn:
        conn.execute("""
                        CREATE TABLE IF NOT EXISTS users (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            username TEXT UNIQUE NOT NULL COLLATE NOCASE,
                            password TEXT NOT NULL,
                            role TEXT NOT NULL DEFAULT 'user',
                            created_at TEXT NOT NULL
                        )
                    """)
        conn.execute("""
                        CREATE TABLE IF NOT EXISTS photos (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            user_id INTEGER NOT NULL,
                            filename TEXT NOT NULL,
                            path TEXT NOT NULL,
                            uploaded_at TEXT NOT NULL,
                            caption TEXT NOT NULL DEFAULT '',
                            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                        )
                    """)
        conn.execute("""
                        CREATE TABLE IF NOT EXISTS favorites (
                            user_id INTEGER NOT NULL,
                            photo_id INTEGER NOT NULL,
                            created_at TEXT NOT NULL,
                            PRIMARY KEY(user_id, photo_id),
                            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE,
                            FOREIGN KEY(photo_id) REFERENCES photos(id) ON DELETE CASCADE
                        )
                    """)
        conn.execute("""
                        CREATE TABLE IF NOT EXISTS login_events (
                            id INTEGER PRIMARY KEY AUTOINCREMENT,
                            user_id INTEGER,
                            username TEXT NOT NULL,
                            event_type TEXT NOT NULL,
                            event_time TEXT NOT NULL,
                            FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE SET NULL
                        )
                    """)

        # Migrate older Lumière databases without deleting existing records.
        user_cols = {r["name"] for r in conn.execute("PRAGMA table_info(users)")}
        if "role" not in user_cols:
            conn.execute("ALTER TABLE users ADD COLUMN role TEXT DEFAULT 'user'")
        if "created_at" not in user_cols:
            conn.execute("ALTER TABLE users ADD COLUMN created_at TEXT")
        photo_cols = {r["name"] for r in conn.execute("PRAGMA table_info(photos)")}
        if "uploaded_at" not in photo_cols:
            conn.execute("ALTER TABLE photos ADD COLUMN uploaded_at TEXT")
        if "caption" not in photo_cols:
            conn.execute("ALTER TABLE photos ADD COLUMN caption TEXT DEFAULT ''")

        now = datetime.now().isoformat(timespec="seconds")
        conn.execute("UPDATE users SET created_at=? WHERE created_at IS NULL", (now,))
        conn.execute("UPDATE photos SET uploaded_at=? WHERE uploaded_at IS NULL", (now,))


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, 310000)
    return f"pbkdf2:{salt.hex()}:{digest.hex()}"


def verify_password(password: str, stored: str) -> bool:
    if not stored:
        return False
    if stored.startswith("pbkdf2:"):
        try:
            _, salt_hex, hash_hex = stored.split(":")
            digest = hashlib.pbkdf2_hmac(
                "sha256", password.encode("utf-8"), bytes.fromhex(salt_hex), 310000
            )
            return hmac.compare_digest(digest.hex(), hash_hex)
        except (ValueError, TypeError):
            return False
    # Legacy SHA-256 compatibility.
    legacy = hashlib.sha256(password.encode("utf-8")).hexdigest()
    return hmac.compare_digest(legacy, stored)


def setup_admin():
    if not ADMIN_USERNAME or not ADMIN_PASSWORD:
        return
    with get_db() as conn:
        row = conn.execute(
            "SELECT id, password FROM users WHERE username=?",
            (ADMIN_USERNAME,),
        ).fetchone()
        if row:
            if not verify_password(ADMIN_PASSWORD, row["password"]):
                conn.execute(
                    "UPDATE users SET password=?, role='admin' WHERE id=?",
                    (hash_password(ADMIN_PASSWORD), row["id"]),
                )
            else:
                conn.execute("UPDATE users SET role='admin' WHERE id=?", (row["id"],))
        else:
            conn.execute(
                "INSERT INTO users(username,password,role,created_at) VALUES(?,?,?,?)",
                (
                    ADMIN_USERNAME,
                    hash_password(ADMIN_PASSWORD),
                    "admin",
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )


def log_event(user_id, username, event_type):
    with get_db() as conn:
        conn.execute(
            "INSERT INTO login_events(user_id,username,event_type,event_time) VALUES(?,?,?,?)",
            (user_id, username, event_type, datetime.now().isoformat(timespec="seconds")),
        )


def register_user(username, password):
    try:
        with get_db() as conn:
            conn.execute(
                "INSERT INTO users(username,password,role,created_at) VALUES(?,?,?,?)",
                (
                    username.strip(),
                    hash_password(password),
                    "user",
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
        return True
    except sqlite3.IntegrityError:
        return False


def authenticate(username, password):
    with get_db() as conn:
        row = conn.execute(
            "SELECT id,username,password,role FROM users WHERE username=?",
            (username.strip(),),
        ).fetchone()

        if not row:
            log_event(None, username.strip() or "(blank username)", "FAILED LOGIN")
            return None

        if not verify_password(password, row["password"]):
            log_event(row["id"], row["username"], "FAILED LOGIN")
            return None

        if not row["password"].startswith("pbkdf2:"):
            conn.execute(
                "UPDATE users SET password=? WHERE id=?",
                (hash_password(password), row["id"]),
            )

        result = (row["id"], row["username"], row["role"])

    log_event(result[0], result[1], "SUCCESSFUL LOGIN")
    return result


# ============================================================
# PHOTO AND FAVORITE OPERATIONS
# ============================================================

def save_photo(user_id, uploaded_file, caption=""):
    raw = uploaded_file.getvalue()
    if not raw or len(raw) > MAX_IMAGE_MB * 1024 * 1024:
        return False, f"{uploaded_file.name}: file is empty or exceeds {MAX_IMAGE_MB} MB."

    try:
        with Image.open(io.BytesIO(raw)) as im:
            fmt = im.format
            if fmt not in ALLOWED_FORMATS:
                return False, f"{uploaded_file.name}: unsupported image format."
            im.verify()

        # Reopen, normalize orientation, and re-encode to strip unsafe metadata.
        with Image.open(io.BytesIO(raw)) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode not in ("RGB", "RGBA"):
                im = im.convert("RGB")
            elif fmt == "JPEG" and im.mode == "RGBA":
                im = im.convert("RGB")
            buffer = io.BytesIO()
            save_format = "JPEG" if fmt == "JPEG" else fmt
            im.save(buffer, format=save_format, quality=92, optimize=True)
            clean_bytes = buffer.getvalue()

        folder = UPLOAD_DIR / str(user_id)
        folder.mkdir(parents=True, exist_ok=True)
        ext = ALLOWED_FORMATS[fmt]
        stored_name = f"{uuid.uuid4().hex}{ext}"
        path = folder / stored_name
        path.write_bytes(clean_bytes)

        try:
            with get_db() as conn:
                conn.execute(
                    """INSERT INTO photos(user_id,filename,path,uploaded_at,caption)
                       VALUES(?,?,?,?,?)""",
                    (
                        user_id,
                        Path(uploaded_file.name).name,
                        str(path),
                        datetime.now().isoformat(timespec="seconds"),
                        caption.strip(),
                    ),
                )
        except Exception:
            path.unlink(missing_ok=True)
            raise
        return True, ""
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        return False, f"{uploaded_file.name}: could not process image ({exc})."


def get_shared_photos():
    with get_db() as conn:
        return conn.execute(
            """SELECT p.id,p.user_id,u.username,p.filename,p.path,
                      p.uploaded_at,p.caption
               FROM photos p JOIN users u ON p.user_id=u.id
               ORDER BY p.uploaded_at DESC, p.id DESC"""
        ).fetchall()


def get_favorites(user_id):
    with get_db() as conn:
        rows = conn.execute(
            "SELECT photo_id FROM favorites WHERE user_id=?",
            (user_id,),
        ).fetchall()
    return {r["photo_id"] for r in rows}


def toggle_favorite(user_id, photo_id):
    with get_db() as conn:
        exists = conn.execute(
            "SELECT 1 FROM favorites WHERE user_id=? AND photo_id=?",
            (user_id, photo_id),
        ).fetchone()
        if exists:
            conn.execute(
                "DELETE FROM favorites WHERE user_id=? AND photo_id=?",
                (user_id, photo_id),
            )
        else:
            conn.execute(
                "INSERT OR IGNORE INTO favorites(user_id,photo_id,created_at) VALUES(?,?,?)",
                (user_id, photo_id, datetime.now().isoformat(timespec="seconds")),
            )


def update_caption(photo_id, user_id, caption):
    with get_db() as conn:
        conn.execute(
            "UPDATE photos SET caption=? WHERE id=? AND user_id=?",
            (caption.strip(), photo_id, user_id),
        )


def delete_photo(photo_id, user_id):
    with get_db() as conn:
        row = conn.execute(
            "SELECT path FROM photos WHERE id=? AND user_id=?",
            (photo_id, user_id),
        ).fetchone()
        if not row:
            return False

        file_path = Path(row["path"]).resolve()
        owner_folder = (UPLOAD_DIR / str(user_id)).resolve()
        try:
            file_path.relative_to(owner_folder)
        except ValueError:
            return False

        conn.execute("DELETE FROM photos WHERE id=? AND user_id=?", (photo_id, user_id))
        # Favorites are removed by the foreign-key cascade.
    file_path.unlink(missing_ok=True)
    return True


# ============================================================
# ADMIN REPORTING
# ============================================================

def get_admin_data():
    with get_db() as conn:
        users = conn.execute(
            "SELECT id,username,role,created_at FROM users ORDER BY created_at DESC"
        ).fetchall()
        events = conn.execute(
            """SELECT username,event_type,event_time
               FROM login_events ORDER BY event_time DESC LIMIT 1000"""
        ).fetchall()
        photos = conn.execute(
            """SELECT p.id,u.username,p.filename,p.uploaded_at,p.caption
               FROM photos p JOIN users u ON p.user_id=u.id
               ORDER BY p.uploaded_at DESC"""
        ).fetchall()
        stats = {
            "users": conn.execute("SELECT COUNT(*) FROM users").fetchone()[0],
            "admins": conn.execute("SELECT COUNT(*) FROM users WHERE role='admin'").fetchone()[0],
            "photos": conn.execute("SELECT COUNT(*) FROM photos").fetchone()[0],
            "logins": conn.execute(
                "SELECT COUNT(*) FROM login_events WHERE event_type='SUCCESSFUL LOGIN'"
            ).fetchone()[0],
            "failed": conn.execute(
                "SELECT COUNT(*) FROM login_events WHERE event_type='FAILED LOGIN'"
            ).fetchone()[0],
            "events": conn.execute("SELECT COUNT(*) FROM login_events").fetchone()[0],
        }
    return users, events, photos, stats


# ============================================================
# INITIALIZE APP
# ============================================================

init_db()
setup_admin()

if "user" not in st.session_state:
    st.session_state.user = None
if "page" not in st.session_state:
    st.session_state.page = "Community Gallery"


def set_page(page):
    st.session_state.page = page


# ============================================================
# SIGN-IN / REGISTRATION
# ============================================================

if st.session_state.user is None:
    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">A community for your moments</div>
            <h1>Every picture tells a story.</h1>
            <p>Welcome to Lumière — a vibrant shared gallery where people
            can upload, discover, and celebrate photographs together.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    left, center, right = st.columns([1, 1.15, 1])
    with center:
        st.markdown("## 📸 Lumière")
        st.caption("SHARED PHOTO COMMUNITY")
        login_tab, signup_tab = st.tabs(["Sign in", "Create account"])

        with login_tab:
            with st.form("login_form", clear_on_submit=False):
                login_name = st.text_input("Username", key="login_username")
                login_password = st.text_input(
                    "Password", type="password", key="login_password"
                )
                submitted = st.form_submit_button("Sign in", use_container_width=True)
            if submitted:
                if not login_name.strip() or not login_password:
                    st.warning("Enter both your username and password.")
                else:
                    result = authenticate(login_name, login_password)
                    if result:
                        st.session_state.user = result
                        st.session_state.page = "Community Gallery"
                        st.rerun()
                    else:
                        st.error("Incorrect username or password.")

        with signup_tab:
            with st.form("register_form", clear_on_submit=True):
                new_name = st.text_input("Choose a username")
                new_password = st.text_input("Create a password", type="password")
                confirm_password = st.text_input("Confirm password", type="password")
                create = st.form_submit_button(
                    "Create account", use_container_width=True
                )
            if create:
                clean_name = new_name.strip()
                if len(clean_name) < 3 or len(clean_name) > 24:
                    st.warning("Username must contain 3–24 characters.")
                elif not clean_name.replace("_", "").replace("-", "").isalnum():
                    st.warning("Use letters, numbers, underscores, or hyphens only.")
                elif len(new_password) < 8:
                    st.warning("Password must contain at least 8 characters.")
                elif new_password != confirm_password:
                    st.error("Passwords do not match.")
                elif clean_name.casefold() == ADMIN_USERNAME.casefold():
                    st.error("That username is reserved.")
                elif register_user(clean_name, new_password):
                    st.success("Your account has been created. Sign in to continue.")
                else:
                    st.error("That username is already registered.")

    st.markdown(
        '<div class="footer"><strong>LUMIÈRE</strong> · Share memories. Discover stories. Connect.</div>',
        unsafe_allow_html=True,
    )
    st.stop()

# ============================================================
# AUTHENTICATED APP SHELL + NAVIGATION
# ============================================================

user_id, username, role = st.session_state.user
is_admin = role == "admin"

pages = [
    ("🌍 Community Gallery", "Community Gallery"),
    ("🖼️ My Uploads", "My Uploads"),
    ("⭐ My Favorites", "My Favorites"),
    ("⬆️ Upload Photos", "Upload"),
]
if is_admin:
    pages.append(("🛡️ Admin Dashboard", "Admin Dashboard"))

with st.sidebar:
    st.markdown("# 📸 LUMIÈRE")
    st.caption("SHARED PHOTO COMMUNITY")
    st.divider()
    st.markdown("**SIGNED IN AS**")
    st.markdown(f"### {username}")
    if is_admin:
        st.success("ADMINISTRATOR")
    else:
        st.info("COMMUNITY MEMBER")
    st.divider()
    st.markdown("### EXPLORE")
    for label, page_name in pages:
        if st.button(
                label,
                key=f"nav_{page_name}",
                use_container_width=True,
                type="primary" if st.session_state.page == page_name else "secondary",
        ):
            set_page(page_name)
            st.rerun()
    st.divider()
    if st.button("🚪 Sign out", use_container_width=True):
        log_event(user_id, username, "LOGOUT")
        st.session_state.user = None
        st.session_state.page = "Community Gallery"
        st.rerun()
    st.markdown(
        "<div style='padding-top:28px;color:#D7EBDD;font-size:12px'>"
        "<hr style='border-color:#6D9A7A'>LUMIÈRE © 2026<br>Preserve every moment.</div>",
        unsafe_allow_html=True,
    )

# ============================================================
# ADMIN DASHBOARD
# ============================================================

if st.session_state.page == "Admin Dashboard":
    if not is_admin:
        st.error("You are not authorized to access this page.")
        st.session_state.page = "Community Gallery"
        st.stop()

    st.markdown(
        """
        <div class="hero">
            <div class="eyebrow">Control center</div>
            <h1>Administrator Dashboard</h1>
            <p>Monitor community accounts, sign-in activity, and all uploaded photo records.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    users, events, photo_records, stats = get_admin_data()
    a, b, c, d = st.columns(4)
    a.metric("Registered users", f"{stats['users']:,}")
    b.metric("Administrators", f"{stats['admins']:,}")
    c.metric("Community photos", f"{stats['photos']:,}")
    d.metric("Successful logins", f"{stats['logins']:,}")
    e, f = st.columns(2)
    e.metric("Failed login attempts", f"{stats['failed']:,}")
    f.metric("Total activity records", f"{stats['events']:,}")

    st.divider()
    users_tab, activity_tab, photos_tab = st.tabs(
        ["👥 Registered Users", "🔐 Login Activity", "🖼️ Photo Records"]
    )

    with users_tab:
        st.subheader("Registered community members")
        if users:
            user_data = [
                {
                    "User ID": r["id"],
                    "Username": r["username"],
                    "Role": r["role"].title(),
                    "Account Created": r["created_at"],
                }
                for r in users
            ]
            st.dataframe(
                pd.DataFrame(user_data),
                use_container_width=True,
                hide_index=True,
            )
            st.download_button(
                "⬇️ Download user list (CSV)",
                pd.DataFrame(user_data).to_csv(index=False).encode("utf-8"),
                "lumiere_users.csv",
                "text/csv",
            )
        else:
            st.info("No registered users yet.")

    with activity_tab:
        st.subheader("Login and account activity")
        st.caption(
            "Includes successful logins, failed login attempts, and logout events."
        )
        if events:
            activity_data = [
                {
                    "Username": r["username"],
                    "Activity": r["event_type"],
                    "Date and Time": r["event_time"],
                }
                for r in events
            ]
            st.dataframe(
                pd.DataFrame(activity_data),
                use_container_width=True,
                hide_index=True,
            )
            st.download_button(
                "⬇️ Download activity log (CSV)",
                pd.DataFrame(activity_data).to_csv(index=False).encode("utf-8"),
                "lumiere_activity.csv",
                "text/csv",
            )
        else:
            st.info("No account activity has been recorded.")

    with photos_tab:
        st.subheader("Community photo records")
        if photo_records:
            photo_data = [
                {
                    "Photo ID": r["id"],
                    "Uploaded By": r["username"],
                    "Filename": r["filename"],
                    "Upload Date": r["uploaded_at"],
                    "Caption": r["caption"],
                }
                for r in photo_records
            ]
            st.dataframe(
                pd.DataFrame(photo_data),
                use_container_width=True,
                hide_index=True,
            )
            st.download_button(
                "⬇️ Download photo records (CSV)",
                pd.DataFrame(photo_data).to_csv(index=False).encode("utf-8"),
                "lumiere_photo_records.csv",
                "text/csv",
            )
        else:
            st.info("No photographs have been uploaded.")

    st.divider()
    st.info(
        "This dashboard records account registration, sign-ins, failed sign-ins, "
        "logouts, and photo uploads. It does not provide exact live-online status, "
        "IP addresses, device details, or users' browsing activity."
    )


# ============================================================
# MEMBER EXPERIENCE
# ============================================================

else:
    all_photos = get_shared_photos()
    favorites = get_favorites(user_id)

    with get_db() as conn:
        community_users = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    st.markdown(
        f"""
                    <div class="hero">
                        <div class="eyebrow">Welcome to the community</div>
                        <h1>Hello, {username}.</h1>
                        <p>Explore the community's photographs, save your favorites, and share your own moments.</p>
                    </div>
                    """,
        unsafe_allow_html=True,
    )

    m1, m2, m3 = st.columns(3)
    m1.metric("Community photos", f"{len(all_photos):,}")
    m2.metric("Community members", f"{community_users:,}")
    m3.metric("Your favorites", f"{len(favorites):,}")

    st.divider()

    # --------------------------------------------------------
    # UPLOAD
    # --------------------------------------------------------
    if st.session_state.page == "Upload":
        st.title("⬆️ Upload your memories")
        st.write("Share photographs with every member of the Lumière community.")
        st.info(
            f"Accepted formats: JPG, JPEG, PNG, WEBP · Maximum {MAX_IMAGE_MB} MB per image."
        )
        with st.form("upload_photos_form", clear_on_submit=True):
            files = st.file_uploader(
                "Choose one or more photographs",
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=True,
            )
            caption = st.text_input(
                "Optional caption for all selected photos",
                max_chars=250,
            )
            upload_now = st.form_submit_button(
                "Upload selected photographs",
                use_container_width=True,
            )

        if upload_now:
            if not files:
                st.warning("Please select at least one photograph.")
            else:
                progress = st.progress(0)
                success_count = 0
                errors = []
                for i, file in enumerate(files):
                    ok, message = save_photo(user_id, file, caption)
                    if ok:
                        success_count += 1
                    else:
                        errors.append(message)
                    progress.progress((i + 1) / len(files))
                if success_count:
                    st.success(f"{success_count} photograph(s) uploaded successfully.")
                for message in errors:
                    st.error(message)
                if success_count:
                    st.rerun()

    # --------------------------------------------------------
    # GALLERY, MY UPLOADS, FAVORITES
    # --------------------------------------------------------
    elif st.session_state.page in ("Community Gallery", "My Uploads", "My Favorites"):
        page = st.session_state.page
        if page == "Community Gallery":
            st.title("🌍 Community Gallery")
            st.caption("Discover photographs shared by all members.")
            photos = list(all_photos)
        elif page == "My Uploads":
            st.title("🖼️ My Uploads")
            st.caption("Manage the photographs you have shared.")
            photos = [p for p in all_photos if p["user_id"] == user_id]
        else:
            st.title("⭐ My Favorites")
            st.caption("Your personally saved community photographs.")
            photos = [p for p in all_photos if p["id"] in favorites]

        with st.expander("🔎 Search and filter photographs", expanded=True):
            filter_col1, filter_col2 = st.columns([1.4, 1])
            with filter_col1:
                search_term = st.text_input(
                    "Search filename, caption, or uploader",
                    placeholder="Type to search...",
                    key=f"search_{page}",
                )
            with filter_col2:
                sort_by = st.selectbox(
                    "Sort by",
                    ["Newest first", "Oldest first", "Filename A–Z", "Filename Z–A"],
                    key=f"sort_{page}",
                )
            filter_dates = st.checkbox("Filter by upload date", key=f"dates_{page}")
            if filter_dates:
                date_col1, date_col2 = st.columns(2)
                with date_col1:
                    start_date = st.date_input(
                        "From",
                        value=date.today() - timedelta(days=30),
                        key=f"from_{page}",
                    )
                with date_col2:
                    end_date = st.date_input(
                        "Until",
                        value=date.today(),
                        key=f"until_{page}",
                    )

        if search_term:
            term = search_term.casefold()
            photos = [
                p for p in photos
                if term in p["filename"].casefold()
                   or term in (p["caption"] or "").casefold()
                   or term in p["username"].casefold()
            ]

        if filter_dates:
            if start_date > end_date:
                st.error("The start date cannot be later than the end date.")
                photos = []
            else:
                photos = [
                    p for p in photos
                    if p["uploaded_at"]
                       and start_date.isoformat() <= p["uploaded_at"][:10] <= end_date.isoformat()
                ]

        if sort_by == "Oldest first":
            photos.sort(key=lambda p: p["uploaded_at"] or "")
        elif sort_by == "Filename A–Z":
            photos.sort(key=lambda p: p["filename"].casefold())
        elif sort_by == "Filename Z–A":
            photos.sort(key=lambda p: p["filename"].casefold(), reverse=True)
        else:
            photos.sort(key=lambda p: p["uploaded_at"] or "", reverse=True)

        st.markdown(f"**{len(photos):,} photograph(s) found**")

        if not photos:
            st.info("No photographs match your selection. Try another search or upload a photo.")
        else:
            # Responsive layout: fewer columns on narrow screens.
            try:
                wide = st.columns(4)
            except Exception:
                wide = st.columns(3)

            for index, photo in enumerate(photos):
                photo_id = photo["id"]
                owner_id = photo["user_id"]
                uploader = photo["username"]
                filename = photo["filename"]
                image_path = Path(photo["path"])
                uploaded_at = photo["uploaded_at"]
                caption_text = photo["caption"] or ""
                is_owner = owner_id == user_id
                is_favorite = photo_id in favorites

                with wide[index % len(wide)]:
                    if not image_path.is_file():
                        st.warning(f"Image file is missing: {filename}")
                        continue

                    try:
                        with Image.open(image_path) as im:
                            st.image(im.copy(), use_container_width=True)
                    except (OSError, UnidentifiedImageError):
                        st.warning("This photograph cannot be displayed.")
                        continue

                    st.markdown(f"**{filename[:38]}{'…' if len(filename) > 38 else ''}**")
                    st.caption(f"👤 {uploader} · 📅 {(uploaded_at or '')[:10]}")
                    if caption_text:
                        st.write(caption_text)

                    if st.button(
                            "★ Remove favorite" if is_favorite else "☆ Add to favorites",
                            key=f"favorite_{photo_id}",
                            use_container_width=True,
                    ):
                        toggle_favorite(user_id, photo_id)
                        st.rerun()

                    try:
                        image_bytes = image_path.read_bytes()
                    except OSError:
                        image_bytes = None
                    if image_bytes:
                        ext = image_path.suffix.lower()
                        mime = "image/png" if ext == ".png" else (
                            "image/webp" if ext == ".webp" else "image/jpeg"
                        )
                        st.download_button(
                            "⬇️ Download photo",
                            data=image_bytes,
                            file_name=filename,
                            mime=mime,
                            key=f"download_{photo_id}",
                            use_container_width=True,
                        )

                    with st.expander("Photo details"):
                        st.write(f"**Uploaded by:** {uploader}")
                        st.write(f"**Filename:** {filename}")
                        st.write(f"**Upload date:** {uploaded_at or 'Unknown'}")
                        if image_path.is_file():
                            st.write(f"**File size:** {image_path.stat().st_size / 1024:.1f} KB")

                        if is_owner:
                            st.divider()
                            with st.form(f"caption_form_{photo_id}"):
                                edited_caption = st.text_input(
                                    "Edit caption",
                                    value=caption_text,
                                    max_chars=250,
                                )
                                save_caption = st.form_submit_button("Save caption")
                            if save_caption:
                                update_caption(photo_id, user_id, edited_caption)
                                st.success("Caption updated.")
                                st.rerun()

                            if st.button(
                                    "🗑️ Delete this photograph",
                                    key=f"delete_{photo_id}",
                                    use_container_width=True,
                            ):
                                if delete_photo(photo_id, user_id):
                                    st.success("Photograph deleted.")
                                else:
                                    st.error("Unable to delete this photograph.")
                                st.rerun()
                        else:
                            st.caption(
                                "You can view, favorite, and download this photo. "
                                "Only its uploader can edit or delete it."
                            )

                    st.markdown("---")

    else:
        st.session_state.page = "Community Gallery"
        st.rerun()

# ============================================================
# FOOTER
# ============================================================

st.divider()
st.markdown(
    """
    <div class="footer">
        <strong>LUMIÈRE · SHARED PHOTO COMMUNITY</strong><br>
        Share memories. Discover stories. Connect through photographs.<br>
        © 2026 · Preserve every moment.
    </div>
    """,
    unsafe_allow_html=True,
)
