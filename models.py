from sqlalchemy import Column, String,Integer,ForeignKey,Float
from database import Base


class User_Model(Base):
    __tablename__ = "User_Model"
    firstname = Column(String(100), nullable=False)
    lastname = Column(String(100), nullable=False)
    email = Column(String, primary_key=True, nullable=False)
    password_hash = Column(String, nullable=False)
    role = Column(String, default="student")

class Student(Base):
    __tablename__="Students_Info"
    Name=Column(String(100),nullable=False)
    student_email=Column(String(100),
                         ForeignKey("User_Model.email"),
                         primary_key=True,
                         nullable=False)
    Attendence=Column(Float)
    Branch=Column(String(100),nullable=False)
    Year=Column(Integer)


