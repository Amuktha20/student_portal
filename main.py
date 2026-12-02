from fastapi import FastAPI,Request,Form,Depends
from fastapi.templating import Jinja2Templates
from pydantic import BaseModel
from sqlalchemy.orm import  Session
from database import engine,Base,get_db
from fastapi.responses import RedirectResponse,HTMLResponse
from models import User_Model,Student
from starlette.middleware.sessions import SessionMiddleware
from security import hash_password,verify_password
from fastapi.staticfiles import StaticFiles



app=FastAPI()
app.mount("/static", StaticFiles(directory="static"), name="static")
app.add_middleware(
    SessionMiddleware,
    secret_key="muktha",
    max_age=300,
    same_site="lax",
    https_only=False
)
templates=Jinja2Templates(directory="templates")


@app.get("/")
def home(request:Request):
    return templates.TemplateResponse(
        request=request,
        name="home.html"
    )




@app.get("/register")
def register_page(request: Request):
    return templates.TemplateResponse(
        request=request,
        name="registration.html"
    )


@app.post("/register")
def register(
    request: Request,
    firstname: str = Form(...),
    lastname: str = Form(...),
    email: str = Form(...),
    password: str = Form(...),
    role: str = Form(...),
    db: Session = Depends(get_db)
):

    existing_user = db.query(User_Model).filter(
        User_Model.email == email
    ).first()
    if existing_user:
        return templates.TemplateResponse(
            request=request,
            name="registration.html",
            context={
                "error": "Email already registered"
            }
        )
    hashed_password = hash_password(password)

    new_user = User_Model(
        firstname=firstname,
        lastname=lastname,
        email=email,
        password_hash=hashed_password,
        role=role
    )

    db.add(new_user)
    db.commit()
    db.refresh(new_user)

    return RedirectResponse(
        url="/login",
        status_code=303
    )


@app.get("/login")
def login(request:Request):
    return templates.TemplateResponse(
        request=request,
        name="login.html"
    )

@app.post("/login")
def login(
    email: str = Form(...),
    password: str = Form(...),
    request: Request = None,
    db: Session = Depends(get_db)
):

    # Find user using email
    user = db.query(User_Model).filter(
        User_Model.email == email
    ).first()

    # Check email
    if user is None:
        return {"error": "Invalid email or password"}

    # Check password
    if not verify_password(password, user.password_hash):
        return {"error": "Invalid email or password"}

    # Store email in session
    request.session["email"] = user.email

    # If admin
    if user.role == "admin":
        return RedirectResponse(
            url="/admin",
            status_code=303
        )

    # If student
    return RedirectResponse(
        url="/student/dashboard",
        status_code=303
    )




@app.get("/student/dashboard")
def student_dashboard(
    request: Request,
    db: Session = Depends(get_db)
):

    # Get logged-in student's email
    student_email = request.session.get("email")

    if not student_email:
        return RedirectResponse("/login", status_code=303)

    # Find student academic information
    student = db.query(Student).filter(
        Student.student_email == student_email
    ).first()

    if not student:
        return HTMLResponse(
            "Student information not added by admin yet",
            status_code=404
        )

    return templates.TemplateResponse(
        request=request,
        name="student_dashboard.html",
        context={
            "student": student
        }
    )



# =====================================================
# ADMIN DASHBOARD
# =====================================================

@app.get("/admin", response_class=HTMLResponse)
def admin_dashboard(
    request: Request,
    db: Session = Depends(get_db)
):

    # Get email from session
    email = request.session.get("email")

    # Check login
    if email is None:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    # Find user using email
    user = db.query(User_Model).filter(
        User_Model.email == email
    ).first()

    # User not found
    if user is None:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    # Check admin
    if user.role != "admin":
        return HTMLResponse(
            "Access Denied",
            status_code=403
        )

    # Get all students
    students = db.query(User_Model).filter(
        User_Model.role == "student"
    ).all()

    # Send data to admin.html
    return templates.TemplateResponse(
        request=request,
        name="admin.html",
        context={
            "user": user,
            "students": students
        }
    )

# =====================================================
# ADD STUDENT - SHOW FORM
# =====================================================

@app.get("/admin/students/add", response_class=HTMLResponse)
def add_student_page(
    request: Request,
    db: Session = Depends(get_db)
):

    # Get admin email from session
    email = request.session.get("email")

    # Check login
    if email is None:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    # Find user
    user = db.query(User_Model).filter(
        User_Model.email == email
    ).first()

    # User not found
    if user is None:
        return RedirectResponse(
            url="/login",
            status_code=303
        )

    # Only admin allowed
    if user.role != "admin":
        return HTMLResponse(
            "Access Denied",
            status_code=403
        )

    return templates.TemplateResponse(
        request=request,
        name="add_student.html",
        context={}
    )
# =====================================================
# ADD STUDENT - SAVE
# =====================================================

@app.post("/admin/students/add")
def add_student(
    request: Request,

    # Only Students_Info fields
    Name: str = Form(...),
    student_email: str = Form(...),
    Attendence: float = Form(...),
    Branch: str = Form(...),
    Year: int = Form(...),

    db: Session = Depends(get_db)
):

    # Check admin session
    admin_email = request.session.get("email")

    if admin_email is None:
        return RedirectResponse("/login", status_code=303)

    admin = db.query(User_Model).filter(
        User_Model.email == admin_email
    ).first()

    if admin is None or admin.role != "admin":
        return HTMLResponse("Access Denied", status_code=403)

    # Check whether user exists
    user = db.query(User_Model).filter(
        User_Model.email == student_email,
        User_Model.role == "student"
    ).first()

    if user is None:
        return HTMLResponse(
            "Student account does not exist",
            status_code=404
        )

    # Check whether student information already exists
    existing_student = db.query(Student).filter(
        Student.student_email == student_email
    ).first()

    if existing_student:
        return HTMLResponse(
            "Student information already exists",
            status_code=400
        )

    try:
        # Insert ONLY into Students_Info
        new_student = Student(
            Name=Name,
            student_email=student_email,
            Attendence=Attendence,
            Branch=Branch,
            Year=Year
        )

        db.add(new_student)
        db.commit()

    except Exception as e:
        db.rollback()
        print("DATABASE ERROR:", e)

        return HTMLResponse(
            "Error creating student information",
            status_code=500
        )

    return RedirectResponse("/admin", status_code=303)

# =====================================================
# DELETE STUDENT
# =====================================================

@app.post("/admin/students/{student_email}/delete")
def delete_student(
    student_email: str,
    request: Request,
    db: Session = Depends(get_db)
):

    # Get admin email from session
    admin_email = request.session.get("email")

    if admin_email is None:
        return RedirectResponse(
            "/login",
            status_code=303
        )

    # Find admin
    admin = db.query(User_Model).filter(
        User_Model.email == admin_email
    ).first()

    if admin is None:
        return RedirectResponse(
            "/login",
            status_code=303
        )

    # Check admin role
    if admin.role != "admin":
        return HTMLResponse(
            "Access Denied",
            status_code=403
        )

    # Find student using email
    student = db.query(User_Model).filter(
        User_Model.email == student_email,
        User_Model.role == "student"
    ).first()

    if student is None:
        return HTMLResponse(
            "Student not found",
            status_code=404
        )

    # Delete
    db.delete(student)
    db.commit()

    return RedirectResponse(
        "/admin",
        status_code=303
    )





