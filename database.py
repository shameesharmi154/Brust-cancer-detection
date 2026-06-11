"""
Database module for QuantumMed AI Breast Cancer Detection System
Tables: users, patients, predictions, chat_history, appointments
"""
import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash

DB_PATH = os.path.join(os.path.dirname(__file__), 'quantummed.db')

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    username    TEXT    UNIQUE NOT NULL,
    password    TEXT    NOT NULL,
    role        TEXT    NOT NULL CHECK(role IN ('patient','doctor','admin','staff')),
    full_name   TEXT    NOT NULL,
    email       TEXT    UNIQUE,
    phone       TEXT,
    language    TEXT    DEFAULT 'en',
    created_at  TEXT    DEFAULT (datetime('now')),
    last_login  TEXT,
    is_active   INTEGER DEFAULT 1
);

CREATE TABLE IF NOT EXISTS patients (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id         INTEGER NOT NULL REFERENCES users(id),
    age             INTEGER,
    gender          TEXT,
    blood_group     TEXT,
    address         TEXT,
    emergency_contact TEXT,
    medical_history TEXT,
    allergies       TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS predictions (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id      INTEGER REFERENCES users(id),
    doctor_id       INTEGER REFERENCES users(id),
    features_json   TEXT,
    classical_pred  TEXT,
    quantum_pred    TEXT,
    classical_conf  REAL,
    risk_level      TEXT,
    notes           TEXT,
    status          TEXT DEFAULT 'pending',
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS chat_history (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER REFERENCES users(id),
    role_ctx    TEXT,
    message     TEXT NOT NULL,
    response    TEXT NOT NULL,
    language    TEXT DEFAULT 'en',
    session_id  TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS appointments (
    id              INTEGER PRIMARY KEY AUTOINCREMENT,
    patient_id      INTEGER REFERENCES users(id),
    doctor_id       INTEGER REFERENCES users(id),
    appointment_date TEXT,
    appointment_time TEXT,
    reason          TEXT,
    status          TEXT DEFAULT 'scheduled',
    notes           TEXT,
    created_at      TEXT DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS system_logs (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER,
    action      TEXT,
    details     TEXT,
    ip_address  TEXT,
    created_at  TEXT DEFAULT (datetime('now'))
);
"""

DEMO_USERS = [
    ("admin",    "Admin@123",   "admin",   "Dr. Admin Singh",    "admin@quantummed.ai",    "+91-9000000001"),
    ("doctor1",  "Doctor@123",  "doctor",  "Dr. Priya Sharma",   "priya@quantummed.ai",    "+91-9000000002"),
    ("doctor2",  "Doctor@123",  "doctor",  "Dr. Rajesh Kumar",   "rajesh@quantummed.ai",   "+91-9000000003"),
    ("staff1",   "Staff@123",   "staff",   "Ms. Anita Devi",     "anita@quantummed.ai",    "+91-9000000004"),
    ("staff2",   "Staff@123",   "staff",   "Mr. Suresh Babu",    "suresh@quantummed.ai",   "+91-9000000005"),
    ("patient1", "Patient@123", "patient", "Mrs. Lakshmi R",     "lakshmi@gmail.com",      "+91-9000000006"),
    ("patient2", "Patient@123", "patient", "Ms. Fatima K",       "fatima@gmail.com",       "+91-9000000007"),
    ("patient3", "Patient@123", "patient", "Mrs. Savitha M",     "savitha@gmail.com",      "+91-9000000008"),
]

DEMO_PATIENTS = [
    (6, 45, "Female", "B+",  "Hyderabad", "+91-9100000001", "None",          "None"),
    (7, 38, "Female", "O+",  "Bangalore", "+91-9100000002", "Diabetes Type2","Penicillin"),
    (8, 52, "Female", "A+",  "Chennai",   "+91-9100000003", "Hypertension",  "None"),
]

def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def init_db():
    """Initialize database with schema and demo data."""
    conn = get_connection()
    try:
        conn.executescript(SCHEMA)
        # Insert demo users if not exist
        for uname, pwd, role, name, email, phone in DEMO_USERS:
            existing = conn.execute("SELECT id FROM users WHERE username=?", (uname,)).fetchone()
            if not existing:
                conn.execute(
                    "INSERT INTO users (username,password,role,full_name,email,phone) VALUES (?,?,?,?,?,?)",
                    (uname, generate_password_hash(pwd), role, name, email, phone)
                )
        # Insert demo patient profiles
        for uid, age, gender, bg, addr, ec, mh, allg in DEMO_PATIENTS:
            existing = conn.execute("SELECT id FROM patients WHERE user_id=?", (uid,)).fetchone()
            if not existing:
                conn.execute(
                    "INSERT INTO patients (user_id,age,gender,blood_group,address,emergency_contact,medical_history,allergies) VALUES (?,?,?,?,?,?,?,?)",
                    (uid, age, gender, bg, addr, ec, mh, allg)
                )
        conn.commit()
        print("[✓] Database initialized with demo accounts.")
    finally:
        conn.close()

def log_action(user_id, action, details="", ip=""):
    conn = get_connection()
    try:
        conn.execute("INSERT INTO system_logs (user_id,action,details,ip_address) VALUES (?,?,?,?)",
                     (user_id, action, details, ip))
        conn.commit()
    finally:
        conn.close()

def save_chat(user_id, role_ctx, message, response, language="en", session_id=""):
    conn = get_connection()
    try:
        conn.execute(
            "INSERT INTO chat_history (user_id,role_ctx,message,response,language,session_id) VALUES (?,?,?,?,?,?)",
            (user_id, role_ctx, message, response, language, session_id)
        )
        conn.commit()
    finally:
        conn.close()

def get_chat_history(user_id, limit=50):
    conn = get_connection()
    try:
        rows = conn.execute(
            "SELECT message,response,language,created_at FROM chat_history WHERE user_id=? ORDER BY created_at DESC LIMIT ?",
            (user_id, limit)
        ).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def save_prediction(patient_id, doctor_id, features_json, classical_pred, quantum_pred,
                    classical_conf, risk_level, notes=""):
    conn = get_connection()
    try:
        cur = conn.execute(
            "INSERT INTO predictions (patient_id,doctor_id,features_json,classical_pred,quantum_pred,classical_conf,risk_level,notes) VALUES (?,?,?,?,?,?,?,?)",
            (patient_id, doctor_id, features_json, classical_pred, quantum_pred, classical_conf, risk_level, notes)
        )
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()

def get_predictions(patient_id=None, doctor_id=None, limit=100):
    conn = get_connection()
    try:
        if patient_id:
            rows = conn.execute(
                "SELECT p.*, u.full_name as doctor_name FROM predictions p LEFT JOIN users u ON p.doctor_id=u.id WHERE p.patient_id=? ORDER BY p.created_at DESC LIMIT ?",
                (patient_id, limit)
            ).fetchall()
        elif doctor_id:
            rows = conn.execute(
                "SELECT p.*, u.full_name as patient_name FROM predictions p LEFT JOIN users u ON p.patient_id=u.id WHERE p.doctor_id=? ORDER BY p.created_at DESC LIMIT ?",
                (doctor_id, limit)
            ).fetchall()
        else:
            rows = conn.execute("SELECT * FROM predictions ORDER BY created_at DESC LIMIT ?", (limit,)).fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def get_dashboard_stats():
    conn = get_connection()
    try:
        stats = {}
        stats['total_patients']  = conn.execute("SELECT COUNT(*) FROM users WHERE role='patient'").fetchone()[0]
        stats['total_doctors']   = conn.execute("SELECT COUNT(*) FROM users WHERE role='doctor'").fetchone()[0]
        stats['total_staff']     = conn.execute("SELECT COUNT(*) FROM users WHERE role='staff'").fetchone()[0]
        stats['total_predictions'] = conn.execute("SELECT COUNT(*) FROM predictions").fetchone()[0]
        stats['malignant_cases'] = conn.execute("SELECT COUNT(*) FROM predictions WHERE classical_pred='malignant'").fetchone()[0]
        stats['benign_cases']    = conn.execute("SELECT COUNT(*) FROM predictions WHERE classical_pred='benign'").fetchone()[0]
        stats['total_chats']     = conn.execute("SELECT COUNT(*) FROM chat_history").fetchone()[0]
        stats['appointments']    = conn.execute("SELECT COUNT(*) FROM appointments WHERE status='scheduled'").fetchone()[0]
        return stats
    finally:
        conn.close()

def get_all_users(role=None):
    conn = get_connection()
    try:
        if role:
            rows = conn.execute("SELECT id,username,full_name,role,email,phone,created_at,is_active FROM users WHERE role=? ORDER BY created_at DESC", (role,)).fetchall()
        else:
            rows = conn.execute("SELECT id,username,full_name,role,email,phone,created_at,is_active FROM users ORDER BY role,created_at DESC").fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

if __name__ == '__main__':
    init_db()
    print("Database setup complete.")
