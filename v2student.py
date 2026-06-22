import os
import shutil
import json
import tkinter as tk
from tkinter import filedialog, ttk, messagebox
import sqlite3
import logging
import smtplib
import ssl
import secrets
import hashlib
try:
    from PIL import Image, ImageTk
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False
DEBUG = True
logging.basicConfig(level=logging.DEBUG if DEBUG else logging.INFO, format='[%(levelname)s] %(message)s')
DB_PATH = "sms.db"
PROFILE_PIC_DIR = "profile_pics"
CONFIG_PATH = "app_config.json"
EMAIL_HOST = "smtp.gmail.com"
EMAIL_PORT = 465
EMAIL_USER = "your-email@gmail.com"
EMAIL_PASS = "your-email-password"
EMAIL_FROM = EMAIL_USER
os.makedirs(PROFILE_PIC_DIR, exist_ok=True)
def load_config():
    global EMAIL_HOST, EMAIL_PORT, EMAIL_USER, EMAIL_PASS, EMAIL_FROM
    if not os.path.exists(CONFIG_PATH):
        return
    try:
        with open(CONFIG_PATH, "r", encoding="utf-8") as f:
            config = json.load(f)
        EMAIL_HOST = config.get("EMAIL_HOST", EMAIL_HOST)
        EMAIL_PORT = config.get("EMAIL_PORT", EMAIL_PORT)
        EMAIL_USER = config.get("EMAIL_USER", EMAIL_USER)
        EMAIL_PASS = config.get("EMAIL_PASS", EMAIL_PASS)
        EMAIL_FROM = config.get("EMAIL_FROM", EMAIL_USER)
    except Exception as exc:
        logging.error(f"Could not load config: {exc}")
APP_BG = "#eef2f6"
SECTION_BG = "#ffffff"
ACCENT = "#2f80ed"
TEXT_COLOR = "#2c3e50"
BUTTON_BG = "#2f80ed"
BUTTON_FG = "#ffffff"
INPUT_BG = "#ffffff"
FONT = ("Segoe UI", 10)
HEADER_FONT = ("Segoe UI", 14, "bold")
def setup_style():
    global style
    style = ttk.Style()
    try:
        style.theme_use("clam")
    except Exception:
        pass
    style.configure("App.TFrame", background=APP_BG)
    style.configure("Card.TFrame", background=SECTION_BG)
    style.configure("Header.TLabel", background=APP_BG, foreground=TEXT_COLOR, font=HEADER_FONT)
    style.configure("Card.TLabel", background=SECTION_BG, foreground=TEXT_COLOR, font=FONT)
    style.configure("TLabel", background=APP_BG, foreground=TEXT_COLOR, font=FONT)
    style.configure("TEntry", fieldbackground=INPUT_BG, background=INPUT_BG, foreground=TEXT_COLOR, padding=5)
    style.configure("TCombobox", fieldbackground=INPUT_BG, background=INPUT_BG, foreground=TEXT_COLOR, padding=5)
    style.configure("Accent.TButton", background=BUTTON_BG, foreground=BUTTON_FG, font=FONT, padding=6)
    style.map("Accent.TButton", background=[("pressed", "#245fa5"), ("active", "#3b8ce5")])
    style.configure("Primary.TButton", background="#3b88ff", foreground=BUTTON_FG, font=FONT, padding=6)
    style.map("Primary.TButton", background=[("pressed", "#2f6ed6"), ("active", "#4a9dff")])
    style.configure("Danger.TButton", background="#eb5757", foreground=BUTTON_FG, font=FONT, padding=6)
    style.configure("Success.TButton", background="#2dcb73", foreground=BUTTON_FG, font=FONT, padding=6)
    style.configure("Card.TLabel", background=SECTION_BG, foreground=TEXT_COLOR, font=FONT)
setup_style()
def save_config(host, port, user, password):
    global EMAIL_HOST, EMAIL_PORT, EMAIL_USER, EMAIL_PASS, EMAIL_FROM
    EMAIL_HOST = host
    EMAIL_PORT = port
    EMAIL_USER = user
    EMAIL_PASS = password
    EMAIL_FROM = user
    config = {
        "EMAIL_HOST": EMAIL_HOST,
        "EMAIL_PORT": EMAIL_PORT,
        "EMAIL_USER": EMAIL_USER,
        "EMAIL_PASS": EMAIL_PASS,
        "EMAIL_FROM": EMAIL_FROM,
    }
    try:
        with open(CONFIG_PATH, "w", encoding="utf-8") as f:
            json.dump(config, f, indent=2)
        logging.debug("Saved email configuration")
        return True
    except Exception as exc:
        logging.error(f"Could not save config: {exc}")
        return False
load_config()
os.makedirs(PROFILE_PIC_DIR, exist_ok=True)
def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn
def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    hash_bytes = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200000)
    return f"{salt}${hash_bytes.hex()}"
def verify_password(password: str, stored: str) -> bool:
    if not stored:
        return False
    if "$" not in stored:
        return secrets.compare_digest(password, stored)
    salt, hex_hash = stored.split("$", 1)
    new_hash = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 200000).hex()
    return secrets.compare_digest(new_hash, hex_hash)
def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS Users (username TEXT PRIMARY KEY, password TEXT NOT NULL, role TEXT NOT NULL, email TEXT, profile_pic TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS Students (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT, phone TEXT, dob TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS Courses (course_id TEXT PRIMARY KEY, course_name TEXT, credits INTEGER, teacher TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS Enrollments (student_id INTEGER, course_id TEXT, FOREIGN KEY(student_id) REFERENCES Students(id), FOREIGN KEY(course_id) REFERENCES Courses(course_id))")
    c.execute("CREATE TABLE IF NOT EXISTS Grades (student_id INTEGER, course_id TEXT, grade INTEGER, FOREIGN KEY(student_id) REFERENCES Students(id), FOREIGN KEY(course_id) REFERENCES Courses(course_id))")
    c.execute("CREATE TABLE IF NOT EXISTS Attendance (student_id INTEGER, status TEXT, FOREIGN KEY(student_id) REFERENCES Students(id))")
    c.execute("PRAGMA table_info(Users)")
    columns = [row[1] for row in c.fetchall()]
    if "email" not in columns:
        c.execute("ALTER TABLE Users ADD COLUMN email TEXT")
    if "profile_pic" not in columns:
        c.execute("ALTER TABLE Users ADD COLUMN profile_pic TEXT")
    c.execute("SELECT 1 FROM Users WHERE username='admin'")
    if not c.fetchone():
        admin_password = hash_password("admin")
        teacher_password = hash_password("teacher123")
        student_password = hash_password("student123")
        c.execute("INSERT INTO Users VALUES (?,?,?,?,?)", ('admin', admin_password, 'Admin', 'admin@example.com', ''))
        c.execute("INSERT INTO Users VALUES (?,?,?,?,?)", ('teacher', teacher_password, 'Teacher', 'teacher@example.com', ''))
        c.execute("INSERT INTO Users VALUES (?,?,?,?,?)", ('student', student_password, 'Student', 'student@example.com', ''))
    else:
        c.execute("UPDATE Users SET email='admin@example.com' WHERE username='admin' AND email IS NULL")
        c.execute("UPDATE Users SET email='teacher@example.com' WHERE username='teacher' AND email IS NULL")
        c.execute("UPDATE Users SET email='student@example.com' WHERE username='student' AND email IS NULL")
        c.execute("UPDATE Users SET profile_pic='' WHERE username IN ('admin','teacher','student') AND profile_pic IS NULL")
    conn.commit()
    conn.close()
    logging.debug("Database initialized")
def send_email(to_email, subject, body):
    try:
        context = ssl.create_default_context()
        with smtplib.SMTP_SSL(EMAIL_HOST, EMAIL_PORT, context=context) as server:
            server.login(EMAIL_USER, EMAIL_PASS)
            message = f"From: {EMAIL_FROM}\r\nTo: {to_email}\r\nSubject: {subject}\r\n\r\n{body}"
            server.sendmail(EMAIL_FROM, to_email, message)
        logging.debug(f"Sent email to {to_email}")
        return True
    except Exception as exc:
        logging.error(f"Email send failed: {exc}")
        return False
class RegisterWindow(tk.Toplevel):
    def __init__(self, parent, fixed_role=None):
        super().__init__(parent)
        self.title("Register")
        self.geometry("440x540")
        self.resizable(False, False)
        self.configure(bg=APP_BG)
        self.fixed_role = fixed_role
        card = ttk.Frame(self, style="Card.TFrame", padding=24)
        card.pack(fill="both", expand=True, padx=20, pady=20)
        ttk.Label(card, text="Create Your Account", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 20))
        ttk.Separator(card, orient="horizontal").grid(row=1, column=0, columnspan=2, sticky="ew", pady=(0, 18))
        ttk.Label(card, text="Username:", style="Card.TLabel").grid(row=2, column=0, sticky="e", padx=5, pady=8)
        self.username = ttk.Entry(card, style="TEntry", width=32)
        self.username.grid(row=2, column=1, padx=5, pady=8)
        ttk.Label(card, text="Email:", style="Card.TLabel").grid(row=3, column=0, sticky="e", padx=5, pady=8)
        self.email = ttk.Entry(card, style="TEntry", width=32)
        self.email.grid(row=3, column=1, padx=5, pady=8)
        ttk.Button(card, text="Send Code", style="Accent.TButton", command=self.send_verification_code).grid(row=4, column=0, columnspan=2, pady=8, sticky="ew")
        ttk.Label(card, text="Verification Code:", style="Card.TLabel").grid(row=5, column=0, sticky="e", padx=5, pady=8)
        self.verification_code = ttk.Entry(card, style="TEntry", width=32)
        self.verification_code.grid(row=5, column=1, padx=5, pady=8)
        ttk.Button(card, text="Verify Code", style="Success.TButton", command=self.verify_code).grid(row=6, column=0, columnspan=2, pady=8, sticky="ew")
        ttk.Label(card, text="Password:", style="Card.TLabel").grid(row=7, column=0, sticky="e", padx=5, pady=8)
        self.password = ttk.Entry(card, style="TEntry", show="*", width=32)
        self.password.grid(row=7, column=1, padx=5, pady=8)
        ttk.Label(card, text="Confirm Password:", style="Card.TLabel").grid(row=8, column=0, sticky="e", padx=5, pady=8)
        self.confirm_password = ttk.Entry(card, style="TEntry", show="*", width=32)
        self.confirm_password.grid(row=8, column=1, padx=5, pady=8)
        self.role = None
        if fixed_role:
            ttk.Label(card, text="Role:", style="Card.TLabel").grid(row=9, column=0, sticky="e", padx=5, pady=8)
            roles = [fixed_role]
            self.role = ttk.Combobox(card, values=roles, state="readonly", width=30)
            self.role.grid(row=9, column=1, padx=5, pady=8)
            self.role.current(0)
        self.profile_pic_path = ""
        self.email_verification_code = None
        self.email_verified = False
        self.last_verified_email = ""
        ttk.Button(card, text="Select Profile Picture", style="Accent.TButton", command=self.select_profile_picture).grid(row=10, column=0, columnspan=2, pady=10, sticky="ew")
        ttk.Button(card, text="Register", style="Accent.TButton", command=self.register).grid(row=11, column=0, columnspan=2, pady=8, sticky="ew")
    def register(self):
        user = self.username.get().strip()
        pwd = self.password.get()
        confirm = self.confirm_password.get()
        email = self.email.get().strip()
        role = self.role.get() if self.role else "Student"
        if not user or not pwd or not email:
            messagebox.showerror("Error", "All fields required")
            return
        if email != self.last_verified_email or not self.email_verified:
            messagebox.showerror("Error", "Please verify your email before registering")
            return
        if pwd != confirm:
            messagebox.showerror("Error", "Passwords do not match")
            return
        profile_pic = self.profile_pic_path or ""
        hashed_pwd = hash_password(pwd)
        conn = get_conn()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO Users VALUES (?,?,?,?,?)", (user, hashed_pwd, role, email, profile_pic))
            if role == "Student":
                c.execute("INSERT INTO Students (name, email, phone, dob) VALUES (?,?,?,?)", (user, email, "", ""))
            conn.commit()
            messagebox.showinfo("Success", "Account created successfully")
            logging.debug(f"Registered new user: {user} ({role})")
            self.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Username already exists")
            logging.debug(f"Registration failed, username exists: {user}")
        finally:
            conn.close()
    def select_profile_picture(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif"), ("All Files", "*.*")])
        if not file_path:
            return
        self.profile_pic_path = file_path
        messagebox.showinfo("Profile Picture", f"Selected profile picture: {os.path.basename(file_path)}")

    def send_verification_code(self):
        email = self.email.get().strip()
        if not email:
            messagebox.showerror("Error", "Enter your email before sending verification code")
            return
        self.email_verification_code = str(secrets.randbelow(900000) + 100000)
        self.last_verified_email = email
        self.email_verified = False
        subject = "Your verification code"
        body = f"Hello,\n\nYour registration verification code is: {self.email_verification_code}\n\nEnter this code in the registration form to verify your email.\n\nThank you."
        if send_email(email, subject, body):
            messagebox.showinfo("Verification Sent", "A verification code has been sent to your email.")
        else:
            messagebox.showerror("Error", "Could not send verification code. Check email settings.")
    def verify_code(self):
        code = self.verification_code.get().strip()
        email = self.email.get().strip()
        if not code:
            messagebox.showerror("Error", "Enter the verification code")
            return
        if email != self.last_verified_email:
            messagebox.showerror("Error", "Email has changed since the code was sent. Please resend verification code.")
            self.email_verified = False
            return
        if code == self.email_verification_code:
            self.email_verified = True
            messagebox.showinfo("Verified", "Email verified successfully.")
        else:
            messagebox.showerror("Error", "Incorrect verification code.")
class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Login")
        self.geometry("380x420")
        self.resizable(False, False)
        self.configure(bg=APP_BG)
        card = ttk.Frame(self, style="Card.TFrame", padding=24)
        card.pack(fill="both", expand=True, padx=20, pady=20)
        ttk.Label(card, text="Welcome Back", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 10))
        ttk.Label(card, text="Login to access the student system", style="Card.TLabel").grid(row=1, column=0, columnspan=2, pady=(0, 10))
        ttk.Label(card, text="Username:", style="Card.TLabel").grid(row=2, column=0, sticky="e", padx=5, pady=8)
        self.username = ttk.Entry(card, style="TEntry", width=30)
        self.username.grid(row=2, column=1, padx=5, pady=8)
        ttk.Label(card, text="Password:", style="Card.TLabel").grid(row=3, column=0, sticky="e", padx=5, pady=8)
        self.password = ttk.Entry(card, style="TEntry", show="*", width=30)
        self.password.grid(row=3, column=1, padx=5, pady=8)
        ttk.Button(card, text="Login", style="Accent.TButton", command=self.login).grid(row=4, column=0, columnspan=2, pady=12, sticky="ew")
        ttk.Button(card, text="Register", style="Primary.TButton", command=self.open_register).grid(row=5, column=0, columnspan=2, pady=6, sticky="ew")
        ttk.Button(card, text="Forgot Password", style="Success.TButton", command=self.open_forgot_password).grid(row=6, column=0, columnspan=2, pady=6, sticky="ew")
        ttk.Label(card, text="Configure email settings from Settings > Email Settings.", style="Card.TLabel").grid(row=7, column=0, columnspan=2, pady=(10, 0))
        card.columnconfigure(0, weight=1)
        card.columnconfigure(1, weight=1)
        self.create_menu()
        messagebox.showinfo("Admin Login", "Default admin username: admin / pwd : admin")
    def login(self):
        user = self.username.get().strip()
        pwd = self.password.get()
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT password, role FROM Users WHERE username=?", (user,))
        result = c.fetchone()
        conn.close()
        if result and verify_password(pwd, result[0]):
            role = result[1]
            logging.debug(f"User logged in: {user} ({role})")
            self.destroy()
            app = StudentManagementApp(user, role)
            app.mainloop()
        else:
            messagebox.showerror("Error", "Invalid credentials")
    def create_menu(self):
        menu = tk.Menu(self)
        settings_menu = tk.Menu(menu, tearoff=0)
        settings_menu.add_command(label="Email Settings", command=self.open_email_settings)
        menu.add_cascade(label="Settings", menu=settings_menu)
        self.config(menu=menu)
    def open_register(self):
        RegisterWindow(self)
    def open_forgot_password(self):
        ForgotPasswordWindow(self)
    def open_email_settings(self):
        EmailSettingsWindow(self)
class EmailSettingsWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Email Settings")
        self.geometry("380x320")
        self.configure(bg=APP_BG)
        card = ttk.Frame(self, style="Card.TFrame", padding=18)
        card.pack(fill="both", expand=True, padx=18, pady=18)
        ttk.Label(card, text="Email Settings", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 15))
        ttk.Label(card, text="SMTP Host:", style="Card.TLabel").grid(row=1, column=0, sticky="e", padx=5, pady=8)
        self.host_entry = ttk.Entry(card, style="TEntry", width=30)
        self.host_entry.grid(row=1, column=1, padx=5, pady=8)
        ttk.Label(card, text="SMTP Port:", style="Card.TLabel").grid(row=2, column=0, sticky="e", padx=5, pady=8)
        self.port_entry = ttk.Entry(card, style="TEntry", width=30)
        self.port_entry.grid(row=2, column=1, padx=5, pady=8)
        ttk.Label(card, text="Email User:", style="Card.TLabel").grid(row=3, column=0, sticky="e", padx=5, pady=8)
        self.user_entry = ttk.Entry(card, style="TEntry", width=30)
        self.user_entry.grid(row=3, column=1, padx=5, pady=8)
        ttk.Label(card, text="Email Password:", style="Card.TLabel").grid(row=4, column=0, sticky="e", padx=5, pady=8)
        self.pass_entry = ttk.Entry(card, style="TEntry", show="*", width=30)
        self.pass_entry.grid(row=4, column=1, padx=5, pady=8)
        ttk.Button(card, text="Save Settings", style="Accent.TButton", command=self.save_settings).grid(row=5, column=0, columnspan=2, pady=12, sticky="ew")
        self.load_settings()
    def load_settings(self):
        self.host_entry.delete(0, "end")
        self.host_entry.insert(0, EMAIL_HOST)
        self.port_entry.delete(0, "end")
        self.port_entry.insert(0, str(EMAIL_PORT))
        self.user_entry.delete(0, "end")
        self.user_entry.insert(0, EMAIL_USER)
        self.pass_entry.delete(0, "end")
        self.pass_entry.insert(0, EMAIL_PASS)
    def save_settings(self):
        host = self.host_entry.get().strip()
        try:
            port = int(self.port_entry.get().strip())
        except ValueError:
            messagebox.showerror("Error", "SMTP port must be a number")
            return
        user = self.user_entry.get().strip()
        password = self.pass_entry.get()
        if not host or not user or not password:
            messagebox.showerror("Error", "All fields are required")
            return
        if save_config(host, port, user, password):
            messagebox.showinfo("Success", "Email settings saved")
            self.destroy()
        else:
            messagebox.showerror("Error", "Unable to save email settings")
class ForgotPasswordWindow(tk.Toplevel):
    def __init__(self, parent):
        super().__init__(parent)
        self.title("Forgot Password")
        self.geometry("360x260")
        self.configure(bg=APP_BG)
        card = ttk.Frame(self, style="Card.TFrame", padding=18)
        card.pack(fill="both", expand=True, padx=16, pady=16)
        ttk.Label(card, text="Forgot Password", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 15))
        ttk.Label(card, text="Username:", style="Card.TLabel").grid(row=1, column=0, sticky="e", padx=5, pady=8)
        self.username = ttk.Entry(card, style="TEntry", width=28)
        self.username.grid(row=1, column=1, padx=5, pady=8)
        ttk.Label(card, text="Registered Email:", style="Card.TLabel").grid(row=2, column=0, sticky="e", padx=5, pady=8)
        self.email = ttk.Entry(card, style="TEntry", width=28)
        self.email.grid(row=2, column=1, padx=5, pady=8)
        ttk.Button(card, text="Send Reset Email", style="Accent.TButton", command=self.reset_password).grid(row=3, column=0, columnspan=2, pady=12, sticky="ew")
    def reset_password(self):
        username = self.username.get().strip()
        email = self.email.get().strip()
        if not username or not email:
            messagebox.showerror("Error", "Username and email are required")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT email FROM Users WHERE username=?", (username,))
        row = c.fetchone()
        if not row or not row[0] or row[0].lower() != email.lower():
            conn.close()
            messagebox.showerror("Error", "No user found with that username and email")
            return
        temp_password = secrets.token_urlsafe(8)
        hashed_temp = hash_password(temp_password)
        c.execute("UPDATE Users SET password=? WHERE username=?", (hashed_temp, username))
        conn.commit()
        conn.close()
        subject = "Password Reset for Student Management System"
        body = f"Hello {username},\n\nYour temporary password is: {temp_password}\nPlease log in and change your password immediately.\n\nRegards,\nAdmin"
        if send_email(email, subject, body):
            messagebox.showinfo("Success", "Temporary password sent to your email")
            self.destroy()
        else:
            messagebox.showerror("Error", "Could not send email. Check email settings.")
class ChangePasswordWindow(tk.Toplevel):
    def __init__(self, parent, username):
        super().__init__(parent)
        self.title("Change Password")
        self.geometry("360x300")
        self.configure(bg=APP_BG)
        self.username = username
        card = ttk.Frame(self, style="Card.TFrame", padding=18)
        card.pack(fill="both", expand=True, padx=16, pady=16)
        ttk.Label(card, text="Change Password", style="Header.TLabel").grid(row=0, column=0, columnspan=2, pady=(0, 15))
        ttk.Label(card, text="Current Password:", style="Card.TLabel").grid(row=1, column=0, sticky="e", padx=5, pady=8)
        self.current_password = ttk.Entry(card, style="TEntry", show="*", width=28)
        self.current_password.grid(row=1, column=1, padx=5, pady=8)
        ttk.Label(card, text="New Password:", style="Card.TLabel").grid(row=2, column=0, sticky="e", padx=5, pady=8)
        self.new_password = ttk.Entry(card, style="TEntry", show="*", width=28)
        self.new_password.grid(row=2, column=1, padx=5, pady=8)
        ttk.Label(card, text="Confirm New Password:", style="Card.TLabel").grid(row=3, column=0, sticky="e", padx=5, pady=8)
        self.confirm_password = ttk.Entry(card, style="TEntry", show="*", width=28)
        self.confirm_password.grid(row=3, column=1, padx=5, pady=8)
        ttk.Button(card, text="Change Password", style="Accent.TButton", command=self.change_password).grid(row=4, column=0, columnspan=2, pady=12, sticky="ew")
    def change_password(self):
        current = self.current_password.get()
        new = self.new_password.get()
        confirm = self.confirm_password.get()
        if not current or not new or not confirm:
            messagebox.showerror("Error", "All fields are required")
            return
        if new != confirm:
            messagebox.showerror("Error", "New passwords do not match")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT password FROM Users WHERE username=?", (self.username,))
        row = c.fetchone()
        if not row or not verify_password(current, row[0]):
            conn.close()
            messagebox.showerror("Error", "Current password is incorrect")
            return
        hashed_new = hash_password(new)
        c.execute("UPDATE Users SET password=? WHERE username=?", (hashed_new, self.username))
        conn.commit()
        conn.close()
        messagebox.showinfo("Success", "Password changed successfully")
        self.destroy()
class StudentManagementApp(tk.Tk):
    def __init__(self, user, role):
        super().__init__()
        self.title("Student Management System")
        self.geometry("1100x650")
        self.configure(bg=APP_BG)
        self.user = user
        self.role = role
        top_bar = tk.Frame(self, bg=ACCENT, height=56)
        top_bar.pack(fill="x")
        tk.Label(top_bar, text=f"Logged in as: {user} ({role})", bg=ACCENT, fg="white", font=("Segoe UI", 10)).pack(side="left", padx=15, pady=10)
        self.container = ttk.Frame(self, style="App.TFrame", padding=10)
        self.container.pack(fill="both", expand=True)
        self.frames = {}
        for F in (StudentsFrame, TeachersFrame, CoursesFrame, EnrollmentFrame, GradesFrame, AttendanceFrame, ProfileFrame, DashboardFrame):
            frame = F(self.container, self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")
        self.show_frame("DashboardFrame")
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        if self.role == "Admin":
            menubar.add_command(label="Students", command=lambda: self.show_frame("StudentsFrame"))
            menubar.add_command(label="Teachers", command=lambda: self.show_frame("TeachersFrame"))
            menubar.add_command(label="Courses", command=lambda: self.show_frame("CoursesFrame"))
            menubar.add_command(label="Enrollment", command=lambda: self.show_frame("EnrollmentFrame"))
            menubar.add_command(label="Grades", command=lambda: self.show_frame("GradesFrame"))
            menubar.add_command(label="Attendance", command=lambda: self.show_frame("AttendanceFrame"))
            menubar.add_command(label="Dashboard", command=lambda: self.show_frame("DashboardFrame"))
        elif self.role == "Teacher":
            menubar.add_command(label="Grades", command=lambda: self.show_frame("GradesFrame"))
            menubar.add_command(label="Attendance", command=lambda: self.show_frame("AttendanceFrame"))
            menubar.add_command(label="Dashboard", command=lambda: self.show_frame("DashboardFrame"))
        elif self.role == "Student":
            menubar.add_command(label="Dashboard", command=lambda: self.show_frame("DashboardFrame"))
        menubar.add_command(label="Profile", command=lambda: self.show_frame("ProfileFrame"))
    def show_frame(self, frame_name):
        frame = self.frames[frame_name]
        frame.tkraise()
    def logout(self):
        logging.debug(f"User logged out: {self.user}")
        self.destroy()
        root = LoginWindow()
        root.mainloop()
    def open_change_password(self):
        ChangePasswordWindow(self, self.user)
class StudentsFrame(ttk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent, style="App.TFrame")
        self.controller = controller
        ttk.Label(self, text="Student Management", style="Header.TLabel").pack(pady=12)
        search_frame = ttk.Frame(self, style="App.TFrame")
        search_frame.pack(fill="x", pady=8, padx=10)
        ttk.Label(search_frame, text="Search:", style="Card.TLabel").pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.load_students())
        search_entry = ttk.Entry(search_frame, textvariable=self.search_var, style="TEntry", width=32)
        search_entry.pack(side="left", padx=5)
        columns = ("ID", "Name", "Email", "Phone", "DOB")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=15)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        if controller.role == "Admin":
            form = ttk.Labelframe(self, text="Add / Edit Student", style="Card.TFrame", padding=12)
            form.pack(fill="x", padx=10, pady=10)
            self.entries = {}
            fields = ["Name", "Email", "Phone", "DOB"]
            for i, field in enumerate(fields):
                ttk.Label(form, text=field + ":", style="Card.TLabel").grid(row=i, column=0, sticky="e", padx=5, pady=6)
                e = ttk.Entry(form, style="TEntry", width=30)
                e.grid(row=i, column=1, padx=5, pady=6)
                self.entries[field] = e
            button_frame = ttk.Frame(form, style="App.TFrame")
            button_frame.grid(row=len(fields), column=0, columnspan=2, pady=10)
            ttk.Button(button_frame, text="Add Student", style="Success.TButton", command=self.add_student).pack(side="left", padx=5)
            ttk.Button(button_frame, text="Update Selected", style="Accent.TButton", command=self.update_student).pack(side="left", padx=5)
            ttk.Button(button_frame, text="Delete Selected", style="Danger.TButton", command=self.delete_student).pack(side="left", padx=5)
        else:
            ttk.Label(self, text="Only admin can add or delete students.", style="Card.TLabel", foreground="gray").pack(pady=10)
        self.load_students()
    def load_students(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        search_term = self.search_var.get().lower()
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT * FROM Students")
        for row in c.fetchall():
            vals = tuple(row)
            if not search_term or any(str(val).lower().find(search_term) != -1 for val in vals):
                self.tree.insert("", "end", values=vals)
        conn.close()
    def add_student(self):
        name = self.entries["Name"].get().strip()
        email = self.entries["Email"].get().strip()
        phone = self.entries["Phone"].get().strip()
        dob = self.entries["DOB"].get().strip()
        if not name or not email:
            messagebox.showerror("Validation Error", "Name and Email are required")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("INSERT INTO Students (name, email, phone, dob) VALUES (?,?,?,?)", (name, email, phone, dob))
        conn.commit()
        conn.close()
        self.clear_form()
        self.load_students()
        messagebox.showinfo("Success", "Student added successfully")
    def update_student(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select a student to update")
            return
        student_id = self.tree.item(selected[0], "values")[0]
        name = self.entries["Name"].get().strip()
        email = self.entries["Email"].get().strip()
        phone = self.entries["Phone"].get().strip()
        dob = self.entries["DOB"].get().strip()
        if not name or not email:
            messagebox.showerror("Validation Error", "Name and Email are required")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("UPDATE Students SET name=?, email=?, phone=?, dob=? WHERE id=?", (name, email, phone, dob, student_id))
        conn.commit()
        conn.close()
        self.clear_form()
        self.load_students()
        messagebox.showinfo("Success", "Student updated successfully")
    def delete_student(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select a student to delete")
            return
        student_id = self.tree.item(selected[0], "values")[0]
        if not messagebox.askyesno("Confirm", "Delete selected student?"):
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("DELETE FROM Students WHERE id=?", (student_id,))
        conn.commit()
        conn.close()
        self.clear_form()
        self.load_students()
    def clear_form(self):
        for entry in self.entries.values():
            entry.delete(0, "end")
class TeachersFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        tk.Label(self, text="Teacher Management", font=("Arial", 16, "bold")).pack(pady=10)
        search_frame = tk.Frame(self)
        search_frame.pack(pady=5)
        tk.Label(search_frame, text="Search:").pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.load_teachers())
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=5)
        columns = ("Username", "Role")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=15)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        button_frame = tk.Frame(self)
        button_frame.pack(pady=10)
        tk.Button(button_frame, text="Add Teacher", command=self.add_teacher, bg="#27ae60", fg="white").pack(side="left", padx=5)
        tk.Button(button_frame, text="Delete Selected", command=self.delete_teacher, bg="#e74c3c", fg="white").pack(side="left", padx=5)
        self.load_teachers()
    def load_teachers(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        search_term = self.search_var.get().lower()
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT username, role FROM Users WHERE role='Teacher'")
        for row in c.fetchall():
            vals = tuple(row)
            if not search_term or any(str(val).lower().find(search_term) != -1 for val in vals):
                self.tree.insert("", "end", values=vals)
        conn.close()
    def add_teacher(self):
        win = RegisterWindow(self, fixed_role="Teacher")
        self.wait_window(win)
        self.load_teachers()
    def delete_teacher(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select a teacher to delete")
            return
        username = self.tree.item(selected[0], "values")[0]
        if not messagebox.askyesno("Confirm", f"Delete teacher {username}?"):
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("DELETE FROM Users WHERE username=? AND role='Teacher'", (username,))
        conn.commit()
        conn.close()
        self.load_teachers()
        messagebox.showinfo("Success", "Teacher deleted successfully")
class CoursesFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        tk.Label(self, text="Course Management", font=("Arial", 16, "bold")).pack(pady=10)
        search_frame = tk.Frame(self)
        search_frame.pack(pady=5)
        tk.Label(search_frame, text="Search:").pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.load_courses())
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=5)
        columns = ("Course ID", "Course Name", "Credits", "Teacher")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=15)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=180)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        if controller.role == "Admin":
            form = tk.LabelFrame(self, text="Add/Edit Course", font=("Arial", 10, "bold"))
            form.pack(fill="x", padx=10, pady=5)
            self.entries = {}
            fields = ["Course ID", "Course Name", "Credits", "Teacher"]
            for i, field in enumerate(fields):
                tk.Label(form, text=field).grid(row=i, column=0, sticky="e", padx=5, pady=3)
                e = tk.Entry(form, width=25)
                e.grid(row=i, column=1, padx=5, pady=3)
                self.entries[field] = e
            button_frame = tk.Frame(form)
            button_frame.grid(row=len(fields), column=0, columnspan=2, pady=10)
            tk.Button(button_frame, text="Add Course", command=self.add_course, bg="#27ae60", fg="white").pack(side="left", padx=5)
            tk.Button(button_frame, text="Update Selected", command=self.update_course, bg="#f39c12", fg="white").pack(side="left", padx=5)
            tk.Button(button_frame, text="Delete Selected", command=self.delete_course, bg="#e74c3c", fg="white").pack(side="left", padx=5)
        else:
            tk.Label(self, text="Only admin can manage courses.", fg="gray").pack(pady=10)
        self.load_courses()
    def load_courses(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        search_term = self.search_var.get().lower()
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT * FROM Courses")
        for row in c.fetchall():
            vals = tuple(row)
            if not search_term or any(str(val).lower().find(search_term) != -1 for val in vals):
                self.tree.insert("", "end", values=vals)
        conn.close()

    def add_course(self):
        course_id = self.entries["Course ID"].get().strip()
        name = self.entries["Course Name"].get().strip()
        credits = self.entries["Credits"].get().strip()
        teacher = self.entries["Teacher"].get().strip()
        if not course_id or not name:
            messagebox.showerror("Validation Error", "Course ID and Name required")
            return
        try:
            credits_val = int(credits) if credits else 0
        except ValueError:
            messagebox.showerror("Validation Error", "Credits must be an integer")
            return
        conn = get_conn()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO Courses VALUES (?,?,?,?)", (course_id, name, credits_val, teacher))
            conn.commit()
            messagebox.showinfo("Success", "Course added")
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Course ID already exists")
        conn.close()
        self.load_courses()
    def update_course(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select a course to update")
            return
        course_id = self.tree.item(selected[0], "values")[0]
        name = self.entries["Course Name"].get().strip()
        credits = self.entries["Credits"].get().strip()
        teacher = self.entries["Teacher"].get().strip()
        try:
            credits_val = int(credits) if credits else 0
        except ValueError:
            messagebox.showerror("Validation Error", "Credits must be an integer")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("UPDATE Courses SET course_name=?, credits=?, teacher=? WHERE course_id=?", (name, credits_val, teacher, course_id))
        conn.commit()
        conn.close()
        self.load_courses()
        messagebox.showinfo("Success", "Course updated")
    def delete_course(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select a course to delete")
            return
        course_id = self.tree.item(selected[0], "values")[0]
        if not messagebox.askyesno("Confirm", f"Delete course {course_id}?"):
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("DELETE FROM Courses WHERE course_id=?", (course_id,))
        conn.commit()
        conn.close()
        self.load_courses()
        messagebox.showinfo("Success", "Course deleted")
class EnrollmentFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        tk.Label(self, text="Enrollment Management", font=("Arial", 16, "bold")).pack(pady=10)
        if controller.role == "Teacher":
            form = tk.Frame(self)
            form.pack(pady=5)
            tk.Label(form, text="Student ID").grid(row=0, column=0, padx=5, pady=3)
            self.student_id_entry = tk.Entry(form, width=20)
            self.student_id_entry.grid(row=0, column=1, padx=5, pady=3)
            tk.Label(form, text="Course ID").grid(row=1, column=0, padx=5, pady=3)
            self.course_id_entry = tk.Entry(form, width=20)
            self.course_id_entry.grid(row=1, column=1, padx=5, pady=3)
            btn_frame = tk.Frame(form)
            btn_frame.grid(row=2, column=0, columnspan=2, pady=8)
            tk.Button(btn_frame, text="Enroll", command=self.enroll, bg="#27ae60", fg="white").pack(side="left", padx=5)
            tk.Button(btn_frame, text="Unenroll", command=self.unenroll, bg="#e74c3c", fg="white").pack(side="left", padx=5)
        else:
            tk.Label(self, text="Only teachers can change enrollments.", fg="gray").pack(pady=10)
        columns = ("Student ID", "Course ID")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=10)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        self.load_enrollments()
    def load_enrollments(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT student_id, course_id FROM Enrollments")
        for row in c.fetchall():
            self.tree.insert("", "end", values=tuple(row))
        conn.close()
    def enroll(self):
        student_id = self.student_id_entry.get().strip()
        course_id = self.course_id_entry.get().strip()
        if not student_id or not course_id:
            messagebox.showerror("Validation Error", "Student ID and Course ID required")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("INSERT INTO Enrollments (student_id, course_id) VALUES (?,?)", (student_id, course_id))
        conn.commit()
        conn.close()
        self.load_enrollments()
        messagebox.showinfo("Success", "Enrollment created")
    def unenroll(self):
        selected = self.tree.selection()
        if not selected:
            messagebox.showerror("Error", "Select enrollment to remove")
            return
        vals = self.tree.item(selected[0], "values")
        conn = get_conn()
        c = conn.cursor()
        c.execute("DELETE FROM Enrollments WHERE student_id=? AND course_id=?", (vals[0], vals[1]))
        conn.commit()
        conn.close()
        self.load_enrollments()
        messagebox.showinfo("Success", "Enrollment removed")
class GradesFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        tk.Label(self, text="Grades Management", font=("Arial", 16, "bold")).pack(pady=10)
        columns = ("Student ID", "Course ID", "Grade")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=10)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        if controller.role == "Teacher":
            form = tk.Frame(self)
            form.pack(pady=5)
            tk.Label(form, text="Student ID").grid(row=0, column=0)
            self.sid = tk.Entry(form, width=15)
            self.sid.grid(row=0, column=1)
            tk.Label(form, text="Course ID").grid(row=1, column=0)
            self.cid = tk.Entry(form, width=15)
            self.cid.grid(row=1, column=1)
            tk.Label(form, text="Grade").grid(row=2, column=0)
            self.gval = tk.Entry(form, width=15)
            self.gval.grid(row=2, column=1)
            tk.Button(form, text="Add/Update", command=self.add_grade, bg="#27ae60", fg="white").grid(row=3, column=0, columnspan=2, pady=6)
        else:
            tk.Label(self, text="Only teachers can modify grades.", fg="gray").pack(pady=10)
        self.load_grades()
    def load_grades(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT student_id, course_id, grade FROM Grades")
        for row in c.fetchall():
            self.tree.insert("", "end", values=tuple(row))
        conn.close()
    def add_grade(self):
        student_id = self.sid.get().strip()
        course_id = self.cid.get().strip()
        grade = self.gval.get().strip()
        if not student_id or not course_id or not grade:
            messagebox.showerror("Validation Error", "All fields required")
            return
        try:
            grade_val = int(grade)
            if grade_val < 0 or grade_val > 100:
                raise ValueError
        except ValueError:
            messagebox.showerror("Validation Error", "Grade must be 0-100")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("INSERT OR REPLACE INTO Grades (student_id, course_id, grade) VALUES (?,?,?)", (student_id, course_id, grade_val))
        conn.commit()
        conn.close()
        self.load_grades()
        messagebox.showinfo("Success", "Grade recorded")
class AttendanceFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        tk.Label(self, text="Attendance Management", font=("Arial", 16, "bold")).pack(pady=10)
        columns = ("Student ID", "Status")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=10)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=200)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        if controller.role == "Teacher":
            form = tk.Frame(self)
            form.pack(pady=5)
            tk.Label(form, text="Student ID").grid(row=0, column=0)
            self.a_sid = tk.Entry(form, width=15)
            self.a_sid.grid(row=0, column=1)
            tk.Label(form, text="Status").grid(row=1, column=0)
            self.a_status = ttk.Combobox(form, values=["Present", "Absent", "Late"], state="readonly", width=12)
            self.a_status.grid(row=1, column=1)
            self.a_status.current(0)
            tk.Button(form, text="Record", command=self.add_attendance, bg="#27ae60", fg="white").grid(row=2, column=0, columnspan=2, pady=6)
        else:
            tk.Label(self, text="Only teachers can record attendance.", fg="gray").pack(pady=10)
        self.load_attendance()
    def load_attendance(self):
        for item in self.tree.get_children():
            self.tree.delete(item)
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT student_id, status FROM Attendance")
        for row in c.fetchall():
            self.tree.insert("", "end", values=tuple(row))
        conn.close()
    def add_attendance(self):
        student_id = self.a_sid.get().strip()
        status = self.a_status.get()
        if not student_id:
            messagebox.showerror("Validation Error", "Student ID required")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("INSERT INTO Attendance (student_id, status) VALUES (?,?)", (student_id, status))
        conn.commit()
        conn.close()
        self.load_attendance()
        messagebox.showinfo("Success", "Attendance recorded")
class ProfileFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        self.profile_image = None
        self.profile_pic_path = ""
        tk.Label(self, text="My Profile", font=("Arial", 16, "bold")).pack(pady=10)
        self.photo_label = tk.Label(self, text="No profile picture", relief="groove", width=20, height=10, compound="center")
        self.photo_label.pack(pady=10)
        tk.Button(self, text="Upload Profile Picture", command=self.select_profile_picture, bg="#3498db", fg="white").pack(pady=5)
        info_frame = tk.Frame(self)
        info_frame.pack(pady=10)
        tk.Label(info_frame, text="Username:").grid(row=0, column=0, sticky="e", padx=5, pady=3)
        self.username_label = tk.Label(info_frame, text="")
        self.username_label.grid(row=0, column=1, sticky="w", padx=5, pady=3)
        tk.Label(info_frame, text="Role:").grid(row=1, column=0, sticky="e", padx=5, pady=3)
        self.role_label = tk.Label(info_frame, text="")
        self.role_label.grid(row=1, column=1, sticky="w", padx=5, pady=3)
        tk.Label(info_frame, text="Email:").grid(row=2, column=0, sticky="e", padx=5, pady=3)
        self.email_entry = tk.Entry(info_frame, width=30)
        self.email_entry.grid(row=2, column=1, sticky="w", padx=5, pady=3)
        btn_frame = tk.Frame(self)
        btn_frame.pack(pady=10)
        tk.Button(btn_frame, text="Save Profile", command=self.save_profile, bg="#27ae60", fg="white", width=16).grid(row=0, column=0, padx=4)
        tk.Button(btn_frame, text="Change Password", command=self.open_change_password, bg="#f1c40f", fg="black", width=16).grid(row=0, column=1, padx=4)
        tk.Button(btn_frame, text="Logout", command=self.controller.logout, bg="#e74c3c", fg="white", width=16).grid(row=0, column=2, padx=4)
        self.load_profile()
    def load_profile(self):
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT username, role, email, profile_pic FROM Users WHERE username=?", (self.controller.user,))
        row = c.fetchone()
        conn.close()
        if not row:
            return
        self.username_label.config(text=row[0])
        self.role_label.config(text=row[1])
        self.email_entry.delete(0, "end")
        self.email_entry.insert(0, row[2] or "")
        self.profile_pic_path = row[3] or ""
        self.display_profile_image(self.profile_pic_path)
    def display_profile_image(self, path):
        if path and os.path.exists(path):
            try:
                if PIL_AVAILABLE:
                    image = Image.open(path)
                    image = image.resize((160, 160), Image.LANCZOS)
                    self.profile_image = ImageTk.PhotoImage(image)
                else:
                    self.profile_image = tk.PhotoImage(file=path)
                self.photo_label.config(image=self.profile_image, text="")
            except Exception:
                self.photo_label.config(image="", text="Profile picture\ncannot be displayed")
        else:
            self.photo_label.config(image="", text="No profile picture")
    def select_profile_picture(self):
        file_path = filedialog.askopenfilename(filetypes=[("Image Files", "*.png *.jpg *.jpeg *.gif"), ("All Files", "*.*")])
        if not file_path:
            return
        ext = os.path.splitext(file_path)[1].lower()
        dest_name = f"{self.controller.user}{ext}"
        dest_path = os.path.join(PROFILE_PIC_DIR, dest_name)
        try:
            shutil.copyfile(file_path, dest_path)
            self.profile_pic_path = dest_path
            self.display_profile_image(dest_path)
        except Exception as exc:
            messagebox.showerror("Error", f"Could not save profile picture: {exc}")
    def save_profile(self):
        email = self.email_entry.get().strip()
        if not email:
            messagebox.showerror("Error", "Email is required")
            return
        conn = get_conn()
        c = conn.cursor()
        c.execute("UPDATE Users SET email=?, profile_pic=? WHERE username=?", (email, self.profile_pic_path, self.controller.user))
        if self.controller.role == "Student":
            c.execute("UPDATE Students SET email=? WHERE name=?", (email, self.controller.user))
        conn.commit()
        conn.close()
        messagebox.showinfo("Success", "Profile updated successfully")
    def open_change_password(self):
        ChangePasswordWindow(self.controller, self.controller.user)
class DashboardFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        tk.Label(self, text="Dashboard", font=("Arial", 18)).pack(pady=10)
        tk.Label(self, text=f"Welcome, {controller.user} ({controller.role})!").pack(pady=5)
        tk.Label(self, text="Select a menu option to begin.").pack(pady=5)
if __name__ == "__main__":
    init_db()
    login = LoginWindow()
    login.mainloop()
