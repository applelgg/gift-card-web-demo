from typing import List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request
from pydantic import BaseModel, Field


app = FastAPI(title="Simple Student Management System")
templates = Jinja2Templates(directory="templates")
app.mount("/static", StaticFiles(directory="static"), name="static")


class StudentCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=50)
    age: int = Field(..., ge=1, le=120)
    grade: str = Field(..., min_length=1, max_length=20)
    email: Optional[str] = Field(default=None, max_length=100)


class Student(StudentCreate):
    id: int


students: List[Student] = []
next_id = 1


@app.get("/", response_class=HTMLResponse)
def index(request: Request):
    # Starlette >= 0.45: TemplateResponse(request, name, context)
    return templates.TemplateResponse(
        request, "index.html", {"request": request}
    )


@app.get("/api/students", response_model=List[Student])
def list_students():
    return students


@app.post("/api/students", response_model=Student)
def create_student(student: StudentCreate):
    global next_id
    new_student = Student(id=next_id, **student.model_dump())
    students.append(new_student)
    next_id += 1
    return new_student


@app.put("/api/students/{student_id}", response_model=Student)
def update_student(student_id: int, student: StudentCreate):
    for index, current_student in enumerate(students):
        if current_student.id == student_id:
            updated_student = Student(id=student_id, **student.model_dump())
            students[index] = updated_student
            return updated_student
    raise HTTPException(status_code=404, detail="Student not found")


@app.delete("/api/students/{student_id}")
def delete_student(student_id: int):
    for index, current_student in enumerate(students):
        if current_student.id == student_id:
            del students[index]
            return {"message": "Student deleted successfully"}
    raise HTTPException(status_code=404, detail="Student not found")
