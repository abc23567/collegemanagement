from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from datetime import datetime

db = SQLAlchemy()

class User(db.Model, UserMixin):
    __tablename__ = 'users'
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), nullable=False)  # HOD, Faculty, Staff, Student, Parent
    
    # Relationships
    student_profile = db.relationship('Student', backref='user', uselist=False, cascade='all, delete-orphan')

class Student(db.Model):
    __tablename__ = 'students'
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    department = db.Column(db.String(50), nullable=False) # CSE, ECE, MECH, EEE, CIVIL
    year = db.Column(db.Integer, nullable=False) # 1, 2, 3, 4
    section = db.Column(db.String(10), nullable=False) # A, B, etc.
    
    marks = db.relationship('Mark', backref='student', cascade='all, delete-orphan')
    attendance = db.relationship('Attendance', backref='student', cascade='all, delete-orphan')
    compliances = db.relationship('Compliance', backref='student', cascade='all, delete-orphan')

class Allocation(db.Model):
    __tablename__ = 'allocations'
    id = db.Column(db.Integer, primary_key=True)
    staff_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    department = db.Column(db.String(50), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    section = db.Column(db.String(10), nullable=False)
    
    staff = db.relationship('User', backref='allocations')

class Notice(db.Model):
    __tablename__ = 'notices'
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    content = db.Column(db.Text, nullable=False)
    urgency = db.Column(db.String(20), nullable=False) # High, Medium, Normal
    sender_role = db.Column(db.String(20), nullable=False)
    sender_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    department = db.Column(db.String(50), nullable=True) # None = All
    year = db.Column(db.Integer, nullable=True) # None = All
    section = db.Column(db.String(10), nullable=True) # None = All
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
    
    sender = db.relationship('User', backref='sent_notices')
    compliances = db.relationship('Compliance', backref='notice', cascade='all, delete-orphan')

class Compliance(db.Model):
    __tablename__ = 'compliances'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    notice_id = db.Column(db.Integer, db.ForeignKey('notices.id'), nullable=False)
    status = db.Column(db.String(20), default='Unread') # Read, Unread
    timestamp = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

class Mark(db.Model):
    __tablename__ = 'marks'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    marks_obtained = db.Column(db.Float, nullable=False)
    total_marks = db.Column(db.Float, nullable=False, default=100.0)
    grade = db.Column(db.String(5), nullable=True)
    status = db.Column(db.String(20), default='Pending') # Pending, Approved, Published
    uploader_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    uploader = db.relationship('User', backref='uploaded_marks')

class Attendance(db.Model):
    __tablename__ = 'attendance'
    id = db.Column(db.Integer, primary_key=True)
    student_id = db.Column(db.Integer, db.ForeignKey('students.id'), nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(10), nullable=False) # Present, Absent
    uploader_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    
    uploader = db.relationship('User', backref='uploaded_attendance')

class Timetable(db.Model):
    __tablename__ = 'timetables'
    id = db.Column(db.Integer, primary_key=True)
    department = db.Column(db.String(50), nullable=False)
    year = db.Column(db.Integer, nullable=False)
    section = db.Column(db.String(10), nullable=False)
    day = db.Column(db.String(10), nullable=False) # Monday, Tuesday...
    period = db.Column(db.Integer, nullable=False)
    subject = db.Column(db.String(100), nullable=False)
    start_time = db.Column(db.Time, nullable=False)
    end_time = db.Column(db.Time, nullable=False)
    staff_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True)
    
    staff = db.relationship('User', backref='timetable_periods')
