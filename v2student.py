import tkinter as tk
from tkinter import ttk, messagebox
import sqlite3
import logging

DEBUG = True
logging.basicConfig(level=logging.DEBUG if DEBUG else logging.INFO, format='[%(levelname)s] %(message)s')

DB_PATH = "sms.db"

def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()
    c.execute("CREATE TABLE IF NOT EXISTS Users (username TEXT PRIMARY KEY, password TEXT NOT NULL, role TEXT NOT NULL)")
    c.execute("CREATE TABLE IF NOT EXISTS Students (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, email TEXT, phone TEXT, dob TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS Courses (course_id TEXT PRIMARY KEY, course_name TEXT, credits INTEGER, teacher TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS Enrollments (student_id INTEGER, course_id TEXT, FOREIGN KEY(student_id) REFERENCES Students(id), FOREIGN KEY(course_id) REFERENCES Courses(course_id))")
    c.execute("CREATE TABLE IF NOT EXISTS Grades (student_id INTEGER, course_id TEXT, grade INTEGER, FOREIGN KEY(student_id) REFERENCES Students(id), FOREIGN KEY(course_id) REFERENCES Courses(course_id))")
    c.execute("CREATE TABLE IF NOT EXISTS Attendance (student_id INTEGER, status TEXT, FOREIGN KEY(student_id) REFERENCES Students(id))")
    c.execute("SELECT 1 FROM Users WHERE username='admin'")
    if not c.fetchone():
        c.execute("INSERT INTO Users VALUES ('admin','admin123','Admin')")
        c.execute("INSERT INTO Users VALUES ('teacher','teacher123','Teacher')")
        c.execute("INSERT INTO Users VALUES ('student','student123','Student')")
    conn.commit()
    conn.close()
    logging.debug("Database initialized")


class RegisterWindow(tk.Toplevel):
    def __init__(self, parent, fixed_role=None):
        super().__init__(parent)
        self.title("Register")
        self.geometry("300x250")
        self.fixed_role = fixed_role
        tk.Label(self, text="Username").pack(pady=5)
        self.username = tk.Entry(self)
        self.username.pack()
        tk.Label(self, text="Password").pack(pady=5)
        self.password = tk.Entry(self, show="*")
        self.password.pack()
        tk.Label(self, text="Confirm Password").pack(pady=5)
        self.confirm_password = tk.Entry(self, show="*")
        self.confirm_password.pack()
        tk.Label(self, text="Role").pack(pady=5)
        roles = [fixed_role] if fixed_role else ["Admin", "Teacher", "Student"]
        state = "readonly" if fixed_role else "normal"
        self.role = ttk.Combobox(self, values=roles, state=state)
        self.role.pack()
        if fixed_role:
            self.role.current(0)
        tk.Button(self, text="Register", command=self.register).pack(pady=10)

    def register(self):
        user = self.username.get().strip()
        pwd = self.password.get()
        confirm = self.confirm_password.get()
        role = self.role.get()
        if not user or not pwd or not role:
            messagebox.showerror("Error", "All fields required")
            return
        if pwd != confirm:
            messagebox.showerror("Error", "Passwords do not match")
            return
        conn = get_conn()
        c = conn.cursor()
        try:
            c.execute("INSERT INTO Users VALUES (?,?,?)", (user, pwd, role))
            if role == "Student":
                c.execute("INSERT INTO Students (name, email, phone, dob) VALUES (?,?,?,?)", (user, "", "", ""))
            conn.commit()
            messagebox.showinfo("Success", "Account created successfully")
            logging.debug(f"Registered new user: {user} ({role})")
            self.destroy()
        except sqlite3.IntegrityError:
            messagebox.showerror("Error", "Username already exists")
            logging.debug(f"Registration failed, username exists: {user}")
        finally:
            conn.close()


class LoginWindow(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Login")
        self.geometry("300x200")
        tk.Label(self, text="Username").pack(pady=5)
        self.username = tk.Entry(self)
        self.username.pack()
        tk.Label(self, text="Password").pack(pady=5)
        self.password = tk.Entry(self, show="*")
        self.password.pack()
        tk.Button(self, text="Login", command=self.login).pack(pady=10)
        tk.Button(self, text="Register", command=self.open_register).pack(pady=5)

    def login(self):
        user = self.username.get().strip()
        pwd = self.password.get()
        conn = get_conn()
        c = conn.cursor()
        c.execute("SELECT role FROM Users WHERE username=? AND password=?", (user, pwd))
        result = c.fetchone()
        conn.close()
        if result:
            role = result[0]
            logging.debug(f"User logged in: {user} ({role})")
            self.destroy()
            app = StudentManagementApp(user, role)
            app.mainloop()
        else:
            messagebox.showerror("Error", "Invalid credentials")

    def open_register(self):
        RegisterWindow(self)


class StudentManagementApp(tk.Tk):
    def __init__(self, user, role):
        super().__init__()
        self.title("Student Management System")
        self.geometry("1100x650")
        self.user = user
        self.role = role
        top_bar = tk.Frame(self, bg="#2c3e50", height=50)
        top_bar.pack(fill="x")
        tk.Label(top_bar, text=f"Logged in as: {user} ({role})", bg="#2c3e50", fg="white", font=("Arial", 10)).pack(side="left", padx=10, pady=5)
        tk.Button(top_bar, text="Logout", command=self.logout, bg="#e74c3c", fg="white").pack(side="right", padx=10, pady=5)
        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.frames = {}
        for F in (StudentsFrame, TeachersFrame, CoursesFrame, EnrollmentFrame, GradesFrame, AttendanceFrame, DashboardFrame):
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
            menubar.add_command(label="Grades", command=lambda: self.show_frame("GradesFrame"))
            menubar.add_command(label="Attendance", command=lambda: self.show_frame("AttendanceFrame"))
            menubar.add_command(label="Dashboard", command=lambda: self.show_frame("DashboardFrame"))

    def show_frame(self, frame_name):
        frame = self.frames[frame_name]
        frame.tkraise()

    def logout(self):
        logging.debug(f"User logged out: {self.user}")
        self.destroy()
        root = LoginWindow()
        root.mainloop()


class StudentsFrame(tk.Frame):
    def __init__(self, parent, controller):
        super().__init__(parent)
        self.controller = controller
        tk.Label(self, text="Student Management", font=("Arial", 16, "bold")).pack(pady=10)
        search_frame = tk.Frame(self)
        search_frame.pack(pady=5)
        tk.Label(search_frame, text="Search:").pack(side="left", padx=5)
        self.search_var = tk.StringVar()
        self.search_var.trace("w", lambda *args: self.load_students())
        search_entry = tk.Entry(search_frame, textvariable=self.search_var, width=30)
        search_entry.pack(side="left", padx=5)
        columns = ("ID", "Name", "Email", "Phone", "DOB")
        self.tree = ttk.Treeview(self, columns=columns, show="headings", height=15)
        for col in columns:
            self.tree.heading(col, text=col)
            self.tree.column(col, width=150)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        if controller.role == "Admin":
            form = tk.LabelFrame(self, text="Add/Edit Student", font=("Arial", 10, "bold"))
            form.pack(fill="x", padx=10, pady=5)
            self.entries = {}
            fields = ["Name", "Email", "Phone", "DOB"]
            for i, field in enumerate(fields):
                tk.Label(form, text=field).grid(row=i, column=0, sticky="e", padx=5, pady=3)
                e = tk.Entry(form, width=25)
                e.grid(row=i, column=1, padx=5, pady=3)
                self.entries[field] = e
            button_frame = tk.Frame(form)
            button_frame.grid(row=len(fields), column=0, columnspan=2, pady=10)
            tk.Button(button_frame, text="Add Student", command=self.add_student, bg="#27ae60", fg="white").pack(side="left", padx=5)
            tk.Button(button_frame, text="Update Selected", command=self.update_student, bg="#f39c12", fg="white").pack(side="left", padx=5)
            tk.Button(button_frame, text="Delete Selected", command=self.delete_student, bg="#e74c3c", fg="white").pack(side="left", padx=5)
        else:
            tk.Label(self, text="Only admin can add or delete students.", fg="gray").pack(pady=10)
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
        if controller.role == "Teacher" or controller.role == "Admin":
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
        if controller.role == "Teacher" or controller.role == "Admin":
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
