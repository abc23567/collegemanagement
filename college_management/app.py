import os
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_login import LoginManager, current_user, login_user, logout_user, login_required
from werkzeug.security import check_password_hash
from models import db, User

def create_app():
    app = Flask(__name__)
    app.config['SECRET_KEY'] = 'dev-secret-key-change-in-prod'
    basedir = os.path.abspath(os.path.dirname(__file__))
    app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'college.db')
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

    db.init_app(app)

    login_manager = LoginManager()
    login_manager.login_view = 'login'
    login_manager.init_app(app)

    @login_manager.user_loader
    def load_user(user_id):
        return User.query.get(int(user_id))

    @app.route('/')
    def index():
        if current_user.is_authenticated:
            if current_user.role == 'HOD':
                return redirect(url_for('hod_dashboard'))
            elif current_user.role == 'Faculty':
                return redirect(url_for('faculty_dashboard'))
            elif current_user.role == 'Staff':
                return redirect(url_for('staff_dashboard'))
            elif current_user.role == 'Student':
                return redirect(url_for('student_dashboard'))
            elif current_user.role == 'Parent':
                return redirect(url_for('parent_dashboard'))
        return redirect(url_for('login'))

    @app.route('/login', methods=['GET', 'POST'])
    def login():
        if current_user.is_authenticated:
            return redirect(url_for('index'))

        if request.method == 'POST':
            username = request.form.get('username')
            password = request.form.get('password')
            
            user = User.query.filter_by(username=username).first()
            if user and check_password_hash(user.password_hash, password):
                login_user(user)
                flash('Logged in successfully.', 'success')
                return redirect(url_for('index'))
            else:
                flash('Invalid username or password.', 'danger')
                
        return render_template('auth/login.html')

    @app.route('/logout')
    @login_required
    def logout():
        logout_user()
        flash('You have been logged out.', 'info')
        return redirect(url_for('login'))

    from functools import wraps
    from flask import abort

    def role_required(roles):
        def decorator(f):
            @wraps(f)
            def decorated_function(*args, **kwargs):
                if current_user.role not in roles:
                    abort(403)
                return f(*args, **kwargs)
            return decorated_function
        return decorator

    @app.route('/hod')
    @login_required
    @role_required(['HOD'])
    def hod_dashboard():
        from models import Mark, Compliance, Student
        from sqlalchemy import func
        
        dept_labels = ['CSE', 'ECE', 'MECH', 'EEE', 'CIVIL']
        marks_data = []
        for dept in dept_labels:
            res = db.session.query(func.avg(Mark.marks_obtained / Mark.total_marks * 100)).\
                join(Student).filter(Student.department == dept, Mark.status == 'Published').scalar()
            marks_data.append(round(res, 2) if res else 0)
            
        read_count = Compliance.query.filter_by(status='Read').count()
        unread_count = Compliance.query.filter_by(status='Unread').count()
        comp_data = [read_count, unread_count]
        if read_count == 0 and unread_count == 0:
            comp_data = [50, 50] 
            
        return render_template('dashboards/hod.html', marks_data=marks_data, dept_labels=dept_labels, comp_data=comp_data)

    @app.route('/hod/allocations', methods=['GET', 'POST'])
    @login_required
    @role_required(['HOD'])
    def hod_allocations():
        from models import Allocation
        if request.method == 'POST':
            staff_id = request.form.get('staff_id')
            subject = request.form.get('subject')
            department = request.form.get('department')
            year = request.form.get('year')
            section = request.form.get('section')
            
            allocation = Allocation(staff_id=staff_id, subject=subject, 
                                    department=department, year=year, section=section)
            db.session.add(allocation)
            db.session.commit()
            flash('Allocation created successfully.', 'success')
            return redirect(url_for('hod_allocations'))
            
        allocations = Allocation.query.all()
        staff_users = User.query.filter(User.role.in_(['Faculty', 'Staff'])).all()
        return render_template('dashboards/hod_allocations.html', allocations=allocations, staff_users=staff_users)

    @app.route('/hod/approvals', methods=['GET', 'POST'])
    @login_required
    @role_required(['HOD'])
    def hod_approvals():
        from models import Mark
        if request.method == 'POST':
            mark_id = request.form.get('mark_id')
            action = request.form.get('action')
            mark = Mark.query.get(mark_id)
            if mark:
                mark.status = 'Approved' if action == 'Approve' else 'Rejected'
                db.session.commit()
                flash(f'Mark {mark.status.lower()} successfully.', 'success')
            return redirect(url_for('hod_approvals'))
        
        pending_marks = Mark.query.filter_by(status='Pending').all()
        return render_template('dashboards/hod_approvals.html', marks=pending_marks)

    @app.route('/notices/create', methods=['GET', 'POST'])
    @login_required
    @role_required(['HOD', 'Faculty', 'Staff'])
    def create_notice():
        from models import Notice, Student, Compliance
        if request.method == 'POST':
            title = request.form.get('title')
            content = request.form.get('content')
            urgency = request.form.get('urgency')
            department = request.form.get('department') or None
            year = request.form.get('year') or None
            section = request.form.get('section') or None
            
            notice = Notice(title=title, content=content, urgency=urgency,
                            sender_role=current_user.role, sender_id=current_user.id,
                            department=department, year=year, section=section)
            db.session.add(notice)
            db.session.commit()
            
            # create compliance records for targeted students
            query = Student.query
            if department: query = query.filter_by(department=department)
            if year: query = query.filter_by(year=int(year))
            if section: query = query.filter_by(section=section)
            
            students = query.all()
            for st in students:
                comp = Compliance(student_id=st.id, notice_id=notice.id, status='Unread')
                db.session.add(comp)
            db.session.commit()
            
            flash('Notice published successfully.', 'success')
            return redirect(url_for('create_notice'))
            
        notices = Notice.query.filter_by(sender_id=current_user.id).order_by(Notice.timestamp.desc()).all()
        return render_template('notices/create.html', notices=notices)

    @app.route('/faculty')
    @login_required
    @role_required(['Faculty'])
    def faculty_dashboard():
        return render_template('dashboards/faculty.html')

    @app.route('/faculty/timetable', methods=['GET', 'POST'])
    @login_required
    @role_required(['Faculty', 'HOD'])
    def faculty_timetable():
        from models import Timetable, User
        if request.method == 'POST':
            dept = request.form.get('department')
            year = request.form.get('year')
            sec = request.form.get('section')
            day = request.form.get('day')
            period = request.form.get('period')
            subject = request.form.get('subject')
            
            from datetime import time
            start = time(hour=8+int(period), minute=0)
            end = time(hour=9+int(period), minute=0)
            
            tb = Timetable(department=dept, year=year, section=sec,
                           day=day, period=period, subject=subject, start_time=start, end_time=end, staff_id=current_user.id)
            db.session.add(tb)
            db.session.commit()
            flash('Timetable entry added.', 'success')
            return redirect(url_for('faculty_timetable'))
            
        timetables = Timetable.query.filter_by(staff_id=current_user.id).order_by(Timetable.day, Timetable.period).all()
        return render_template('dashboards/faculty_timetable.html', timetables=timetables)

    @app.route('/faculty/reports', methods=['GET'])
    @login_required
    @role_required(['Faculty', 'HOD'])
    def faculty_reports():
        from models import Mark, Attendance
        marks = Mark.query.filter_by(uploader_id=current_user.id).order_by(Mark.id.desc()).all()
        attendance = Attendance.query.filter_by(uploader_id=current_user.id).order_by(Attendance.date.desc()).all()
        return render_template('dashboards/faculty_reports.html', marks=marks, attendance=attendance)

    @app.route('/staff')
    @login_required
    @role_required(['Staff'])
    def staff_dashboard():
        return render_template('dashboards/staff.html')

    @app.route('/staff/marks', methods=['GET', 'POST'])
    @login_required
    @role_required(['Staff', 'Faculty'])
    def staff_marks():
        from models import Mark, Student
        if request.method == 'POST':
            student_id = request.form.get('student_id')
            subject = request.form.get('subject')
            marks_obtained = float(request.form.get('marks'))
            total_marks = float(request.form.get('total'))
            
            perc = (marks_obtained / total_marks) * 100
            if perc >= 90: grade = 'A'
            elif perc >= 80: grade = 'B'
            elif perc >= 70: grade = 'C'
            elif perc >= 60: grade = 'D'
            else: grade = 'F'
            
            student = Student.query.get(student_id)
            if student:
                mark = Mark(student_id=student.id, subject=subject, marks_obtained=marks_obtained,
                            total_marks=total_marks, grade=grade, uploader_id=current_user.id)
                db.session.add(mark)
                db.session.commit()
                flash('Marks uploaded successfully. Awaiting approval.', 'success')
            return redirect(url_for('staff_marks'))
            
        students = Student.query.all()
        return render_template('dashboards/staff_marks.html', students=students)

    @app.route('/staff/attendance', methods=['GET', 'POST'])
    @login_required
    @role_required(['Staff', 'Faculty'])
    def staff_attendance():
        from models import Attendance, Student
        from datetime import datetime
        if request.method == 'POST':
            student_id = request.form.get('student_id')
            subject = request.form.get('subject')
            date_str = request.form.get('date')
            status = request.form.get('status')
            
            student = Student.query.get(student_id)
            if student:
                date_val = datetime.strptime(date_str, '%Y-%m-%d').date()
                att = Attendance(student_id=student.id, subject=subject, date=date_val, status=status, uploader_id=current_user.id)
                db.session.add(att)
                db.session.commit()
                flash('Attendance marked successfully.', 'success')
            return redirect(url_for('staff_attendance'))
        
        students = Student.query.all()
        return render_template('dashboards/staff_attendance.html', students=students)

    @app.route('/student')
    @login_required
    @role_required(['Student'])
    def student_dashboard():
        from models import Student, Compliance, Mark, Attendance
        student = Student.query.filter_by(user_id=current_user.id).first()
        if not student:
            flash('Student profile not found.', 'danger')
            return redirect(url_for('login'))
            
        compliances = Compliance.query.filter_by(student_id=student.id).order_by(Compliance.timestamp.desc()).all()
        marks = Mark.query.filter_by(student_id=student.id, status='Published').all()
        attendance = Attendance.query.filter_by(student_id=student.id).all()
        
        return render_template('dashboards/student.html', student=student, compliances=compliances, marks=marks, attendance=attendance)

    @app.route('/notices/acknowledge/<int:compliance_id>', methods=['POST'])
    @login_required
    @role_required(['Student'])
    def acknowledge_notice(compliance_id):
        from models import Compliance
        comp = Compliance.query.get_or_404(compliance_id)
        if comp.student.user_id == current_user.id:
            comp.status = 'Read'
            db.session.commit()
            flash('Notice acknowledged.', 'success')
        return redirect(url_for('student_dashboard'))

    @app.route('/parent')
    @login_required
    @role_required(['Parent'])
    def parent_dashboard():
        from models import Student, Mark, Attendance, Notice
        child = Student.query.first() # naive association for demo
        marks = Mark.query.filter_by(student_id=child.id, status='Published').all() if child else []
        attendance = Attendance.query.filter_by(student_id=child.id).all() if child else []
        notices = Notice.query.order_by(Notice.timestamp.desc()).limit(5).all()
        return render_template('dashboards/parent.html', child=child, marks=marks, attendance=attendance, notices=notices)

    @app.route('/hod/reports')
    @login_required
    @role_required(['HOD'])
    def hod_reports():
        from models import Student
        students = Student.query.all()
        return render_template('dashboards/hod_reports.html', students=students)

    @app.route('/hod/reports/<int:student_id>')
    @login_required
    @role_required(['HOD', 'Parent', 'Faculty'])
    def hod_student_report(student_id):
        from models import Student, Mark, Attendance
        student = Student.query.get_or_404(student_id)
        marks = Mark.query.filter_by(student_id=student.id, status='Published').all()
        attendance = Attendance.query.filter_by(student_id=student.id).all()
        return render_template('dashboards/report_card.html', student=student, marks=marks, attendance=attendance)

    with app.app_context():
        db.create_all()

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(debug=True)
