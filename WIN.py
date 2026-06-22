import tkinter as tk
from tkinter import messagebox
from tkinter import ttk
# Use a single Tk root via StudentManagementApp

class StudentManagementApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Student Management System")
        self.geometry("800x500")
        self.container = tk.Frame(self)
        self.container.pack(fill="both", expand=True)
        self.frames = {}
        for F in (StudentsFrame, CoursesFrame, GradesFrame):
            frame = F(self.container, self)
            self.frames[F.__name__] = frame
            frame.grid(row=0, column=0, sticky="nsew")
        self.show_frame("StudentsFrame")
        menubar = tk.Menu(self)
        self.config(menu=menubar)
        student_menu = tk.Menu(menubar, tearoff=0)
        student_menu.add_command(label="Manage Students", command=lambda: self.show_frame("StudentsFrame"))
        menubar.add_cascade(label="Students", menu=student_menu)
        course_menu = tk.Menu(menubar, tearoff=0)
        course_menu.add_command(label="Manage Courses", command=lambda: self.show_frame("CoursesFrame"))
        menubar.add_cascade(label="Courses", menu=course_menu)
        grades_menu = tk.Menu(menubar, tearoff=0)
        grades_menu.add_command(label="Manage Grades", command=lambda: self.show_frame("GradesFrame"))
        import tkinter as tk
        from tkinter import messagebox
        from tkinter import ttk

        fenetre = tk.Tk()


        class StudentManagementApp(tk.Tk):
            def __init__(self):
                super().__init__()
                self.title("Student Management System")
                self.geometry("800x500")
                self.container = tk.Frame(self)
                self.container.pack(fill="both", expand=True)
                self.frames = {}
                for F in (StudentsFrame, CoursesFrame, GradesFrame):
                    frame = F(self.container, self)
                    self.frames[F.__name__] = frame
                    frame.grid(row=0, column=0, sticky="nsew")
                self.show_frame("StudentsFrame")
                menubar = tk.Menu(self)
                self.config(menu=menubar)
                student_menu = tk.Menu(menubar, tearoff=0)
                student_menu.add_command(label="Manage Students", command=lambda: self.show_frame("StudentsFrame"))
                menubar.add_cascade(label="Students", menu=student_menu)
                course_menu = tk.Menu(menubar, tearoff=0)
                course_menu.add_command(label="Manage Courses", command=lambda: self.show_frame("CoursesFrame"))
                menubar.add_cascade(label="Courses", menu=course_menu)
                grades_menu = tk.Menu(menubar, tearoff=0)
                grades_menu.add_command(label="Manage Grades", command=lambda: self.show_frame("GradesFrame"))
                menubar.add_cascade(label="Grades", menu=grades_menu)

            def show_frame(self, frame_name):
                frame = self.frames[frame_name]
                frame.tkraise()


        class StudentsFrame(tk.Frame):
            def __init__(self, parent, controller):
                super().__init__(parent)
                columns = ("ID", "First Name", "Last Name", "Email", "Phone", "DOB")
                self.tree = ttk.Treeview(self, columns=columns, show="headings")
                for col in columns:
                    self.tree.heading(col, text=col)
                self.tree.pack(fill="both", expand=True)
                form = tk.Frame(self)
                form.pack(pady=10)
                tk.Label(form, text="First Name").grid(row=0, column=0)
                self.first_name = tk.Entry(form)
                self.first_name.grid(row=0, column=1)

                tk.Label(form, text="Last Name").grid(row=1, column=0)
                self.last_name = tk.Entry(form)
                self.last_name.grid(row=1, column=1)

                tk.Button(form, text="Add Student", command=self.add_student).grid(row=2, column=0, columnspan=2)

            def add_student(self):
                # Example: insert into Treeview (later connect to DB)
                self.tree.insert("", "end", values=("1", self.first_name.get(), self.last_name.get(), "email@example.com", "123456", "2000-01-01"))


        # Courses Frame
        class CoursesFrame(tk.Frame):
            def __init__(self, parent, controller):
                super().__init__(parent)

                columns = ("Course ID", "Course Name", "Credits", "Teacher")
                self.tree = ttk.Treeview(self, columns=columns, show="headings")
                for col in columns:
                    self.tree.heading(col, text=col)
                self.tree.pack(fill="both", expand=True)

                form = tk.Frame(self)
                form.pack(pady=10)
                tk.Label(form, text="Course Name").grid(row=0, column=0)
                self.course_name = tk.Entry(form)
                self.course_name.grid(row=0, column=1)

                tk.Button(form, text="Add Course", command=self.add_course).grid(row=1, column=0, columnspan=2)

            def add_course(self):
                self.tree.insert("", "end", values=("C1", self.course_name.get(), "3", "Teacher X"))


        # Grades Frame
        class GradesFrame(tk.Frame):
            def __init__(self, parent, controller):
                super().__init__(parent)

                columns = ("Student", "Course", "Grade")
                self.tree = ttk.Treeview(self, columns=columns, show="headings")
                for col in columns:
                    self.tree.heading(col, text=col)
                self.tree.pack(fill="both", expand=True)

                form = tk.Frame(self)
                form.pack(pady=10)
                tk.Label(form, text="Grade").grid(row=0, column=0)
                self.grade = tk.Entry(form)
                self.grade.grid(row=0, column=1)

                tk.Button(form, text="Add Grade", command=self.add_grade).grid(row=1, column=0, columnspan=2)

            def add_grade(self):
                self.tree.insert("", "end", values=("Ahmed", "Database", self.grade.get()))

        if __name__ == "__main__":
            app = StudentManagementApp()
            app.mainloop()