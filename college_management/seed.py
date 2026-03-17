from app import create_app
from models import db, User, Student
from werkzeug.security import generate_password_hash

app = create_app()

with app.app_context():
    db.create_all()
    
    if not User.query.filter_by(username='hod1').first():
        hod = User(username='hod1', password_hash=generate_password_hash('password'), role='HOD')
        db.session.add(hod)
        
    if not User.query.filter_by(username='faculty1').first():
        faculty = User(username='faculty1', password_hash=generate_password_hash('password'), role='Faculty')
        db.session.add(faculty)

    if not User.query.filter_by(username='staff1').first():
        staff = User(username='staff1', password_hash=generate_password_hash('password'), role='Staff')
        db.session.add(staff)
        
    if not User.query.filter_by(username='student1').first():
        student_user = User(username='student1', password_hash=generate_password_hash('password'), role='Student')
        db.session.add(student_user)
        db.session.commit()
        
        student_profile = Student(user_id=student_user.id, department='CSE', year=2, section='A')
        db.session.add(student_profile)
        
    if not User.query.filter_by(username='parent1').first():
        parent = User(username='parent1', password_hash=generate_password_hash('password'), role='Parent')
        db.session.add(parent)
        
    db.session.commit()
    print("Database seeded successfully with initial users.")
