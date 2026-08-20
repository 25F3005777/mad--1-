from flask import Flask,render_template , request, session, redirect, url_for, flash
from werkzeug.security import generate_password_hash, check_password_hash
from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
app=Flask(__name__)
app.config['SQLALCHEMY_DATABASE_URI']="sqlite:///user.db"
app.config['SECRET_KEY'] = 'your_secret_key_here'
db=SQLAlchemy(app)
class User(db.Model):
    sno = db.Column(db.Integer, primary_key=True)
    user_name = db.Column(db.String(180), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    dob = db.Column(db.String(50), nullable=True)  
    about = db.Column(db.Text, nullable=True) 
    role = db.Column(db.String(50), default='user') 
    status = db.Column(db.String(50), default='approved')
    datetime = db.Column(db.DateTime, default=datetime.utcnow)
class Trek(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    trek_name = db.Column(db.String(100), nullable=False)
    location = db.Column(db.String(100), nullable=False)
    difficulty = db.Column(db.String(50), nullable=False)
    duration = db.Column(db.String(50), nullable=False)
    price = db.Column(db.String(50), nullable=False)
    available_slots = db.Column(db.Integer, nullable=True)
    status = db.Column(db.String(20), default='Open', nullable=True)
class Booking(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.sno'), nullable=False)
    trek_id = db.Column(db.Integer, db.ForeignKey('trek.id'), nullable=False)
    status = db.Column(db.String(50), default='Confirmed', nullable=False)
    user = db.relationship('User', backref=db.backref('bookings', lazy=True))
    trek = db.relationship('Trek', backref=db.backref('bookings', lazy=True))
with app.app_context():
    db.create_all()
    admin_email = "admin@trekverse.com"
    existing_admin = User.query.filter_by(email=admin_email).first()
    if not existing_admin:
        hashed_password = generate_password_hash("@123admin")
        admin_user = User(
            user_name="SuperAdmin",
            email=admin_email,
            password=hashed_password,
            role="admin"
        )
        db.session.add(admin_user)
        db.session.commit() 
        print("Default admin user created successfully!")
#routes
@app.route("/")
def index():
    return render_template('index.html')
@app.route("/login", methods=['GET', 'POST'])
def login():
    if request.method == "POST":
        email = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password, password):
            if user.role == 'staff' and user.status != 'approved':
                session['user_sno'] = user.sno
                session['user_name'] = user.user_name
                session['role'] = user.role
                return redirect(url_for('staff_pending'))
            session['user_sno'] = user.sno
            session['user_name'] = user.user_name
            session['role'] = user.role
            flash('Login successful!', 'success')
            if user.role == 'admin':
                return redirect(url_for('admin_dashboard'))
            elif user.role == 'staff':
                return redirect(url_for('staff_dashboard'))
            else:
                return redirect(url_for('user_dashboard'))
        else:
            flash('User does not exist with this email or password.', 'danger')
            return redirect(url_for('login'))
    return render_template('login.html')
@app.route("/signup")
def signup():
    return render_template('signup.html')
@app.route("/signup/user", methods=['GET', 'POST'])
def user_signup():
    if request.method == "POST":
        user_name = request.form.get('user_name')
        email = request.form.get('email')
        dob = request.form.get('dob')
        phone = request.form.get('phone')
        password = request.form.get('password')
        hashed_password = generate_password_hash(password)
        new_user = User(
            user_name=user_name,
            email=email,
            dob=dob,
            phone=phone,
            password=hashed_password,
            role='user' 
        )
        db.session.add(new_user)
        db.session.commit()
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template("signup_user.html")
@app.route("/signup/guide", methods=['GET', 'POST'])
def guide_signup():
    if request.method == "POST":
        user_name = request.form.get('user_name')
        email = request.form.get('email')
        dob = request.form.get('dob')
        phone = request.form.get('phone')
        about = request.form.get('about')
        password = request.form.get('password')
        hashed_password = generate_password_hash(password)
        new_guide = User(
            user_name=user_name,
            email=email,
            dob=dob,
            phone=phone,
            about=about,
            password=hashed_password,
            role='staff',
            status='pending'
        )
        db.session.add(new_guide)
        db.session.commit()
        flash('Guide registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template("signup_guide.html")
@app.route('/admin/dashboard')
def admin_dashboard():
    total_trekkers = User.query.filter_by(role='user').count()
    total_staff = User.query.filter_by(role='staff').count()
    total_treks = Trek.query.count()
    total_bookings = Booking.query.count()
    return render_template(
        'admin_dashboard.html', 
        total_trekkers=total_trekkers, 
        total_staff=total_staff, 
        total_treks=total_treks, 
        total_bookings=total_bookings)
@app.route('/admin/users')
def admin_users():
    search_query = request.args.get('search', '').strip()
    if search_query:
        if search_query.isdigit():
            users = User.query.filter(User.role == 'user', (User.sno == int(search_query)) | (User.user_name.ilike(f'%{search_query}%'))).all()
        else:
            users = User.query.filter(User.role == 'user', User.user_name.ilike(f'%{search_query}%')).all()
    else:
        users = User.query.filter_by(role='user').all()
        
    return render_template('admin_users.html', users=users, search_query=search_query)
@app.route('/admin/user/delete/<int:sno>')
def delete_user(sno):    

    user = User.query.get_or_404(sno)
    # Booking.query.filter_by(user_id=user.sno).delete()
    db.session.delete(user)
    db.session.commit()
    flash('User removed successfully!', 'success')
    return redirect(url_for('admin_users'))
@app.route('/admin/staff')
def admin_staff():
    pending_staff = User.query.filter_by(role='staff', status='pending').all()
    approved_staff = User.query.filter_by(role='staff', status='approved').all()
    return render_template('admin_staff.html', pending_staff=pending_staff, approved_staff=approved_staff)
@app.route('/admin/staff/approve/<int:sno>')
def approve_staff(sno):
    staff_member = User.query.get_or_404(sno)
    staff_member.status = 'approved'
    db.session.commit()
    flash('Staff member approved successfully!', 'success')
    return redirect(url_for('admin_staff'))
@app.route('/admin/staff/delete/<int:sno>')
def delete_staff(sno):
    staff_member = User.query.get_or_404(sno)
    db.session.delete(staff_member)
    db.session.commit()
    flash('Staff member removed successfully!', 'success')
    return redirect(url_for('admin_staff'))
#admin treks bloock
@app.route('/admin/treks')
def admin_treks():
    treks = Trek.query.all()
    return render_template('admin_treks.html', treks=treks)
@app.route('/admin/trek/add', methods=['GET', 'POST'])
def add_trek():
    if request.method == 'POST':
        trek_name = request.form.get('trek_name')
        location = request.form.get('location')
        difficulty = request.form.get('difficulty')
        duration = request.form.get('duration')
        price = request.form.get('price')
        available_slots = request.form.get('available_slots')
        status = request.form.get('status', 'Open')
        new_trek = Trek(
            trek_name=trek_name, 
            location=location, 
            difficulty=difficulty, 
            duration=duration, 
            price=price,
            available_slots=available_slots,
            status=status
        )
        db.session.add(new_trek)
        db.session.commit()
        flash('Trek added successfully!', 'success')
        return redirect(url_for('admin_treks'))
    return render_template('add_trek.html')
@app.route('/admin/trek/edit/<int:id>', methods=['GET', 'POST'])
def edit_trek(id):
    trek = Trek.query.get_or_404(id)
    if request.method == 'POST':
        trek.trek_name = request.form.get('trek_name')
        trek.location = request.form.get('location')
        trek.difficulty = request.form.get('difficulty')
        trek.duration = request.form.get('duration')
        trek.price = request.form.get('price')
        trek.available_slots = request.form.get('available_slots')
        trek.status = request.form.get('status')
        db.session.commit()
        flash('Trek updated successfully!', 'success')
        return redirect(url_for('admin_treks'))
    return render_template('edit_trek.html', trek=trek)
@app.route('/admin/trek/delete/<int:id>', methods=['POST', 'GET'])
def delete_trek(id):
    trek = Trek.query.get_or_404(id)
    Booking.query.filter_by(trek_id=trek.id).delete()
    db.session.delete(trek)
    db.session.commit()
    flash('Trek deleted successfully!', 'success')
    return redirect(url_for('admin_treks'))
@app.route('/staff/pending')
def staff_pending():
    return render_template('staff_pending_approval.html')
@app.route('/staff/dashboard', methods=['GET', 'POST'])
def staff_dashboard():
    if 'user_sno' not in session or session.get('role')!= 'staff':
        flash('Please login as staff to access this page.', 'danger')
        return redirect(url_for('login')) 
    staff_user = User.query.get(session['user_sno'])
    if request.method == 'POST':
        trek_id = request.form.get('trek_id')
        trek = Trek.query.get_or_404(trek_id)
        trek.available_slots = request.form.get('available_slots')
        trek.status = request.form.get('status') 
        db.session.commit()
        flash('Trek details updated successfully!', 'success')
        return redirect(url_for('staff_dashboard'))
    treks = Trek.query.filter_by(guide_id=staff_user.sno).all() if hasattr(Trek, 'guide_id') else Trek.query.all()
    bookings = Booking.query.all() if 'Booking' in globals() else []
    return render_template('staff_dashboard.html', staff_user=staff_user, treks=treks, bookings=bookings)
@app.route('/user/dashboard', methods=['GET', 'POST'])
def user_dashboard():
    if 'user_sno' not in session or session.get('role') != 'user':
        flash('Please login as a trekker to access this page.', 'danger')
        return redirect(url_for('login'))
    user = User.query.get(session['user_sno'])
    if request.method == 'POST':
        trek_id = request.form.get('trek_id')
        trek = Trek.query.get_or_404(trek_id)
        if trek.available_slots is None or trek.available_slots <= 0:
            trek.status = 'Closed'
            db.session.commit()
            flash('Sorry, this trek is fully booked and now closed.', 'danger')
        elif trek.status != 'Open':
            flash('This trek is closed for bookings.', 'danger')
        else:
            existing_booking = Booking.query.filter_by(user_id=user.sno, trek_id=trek.id).first() if 'Booking' in globals() else None
            if existing_booking:
                flash('You have already booked this trek.', 'warning')
            else:
                new_booking = Booking(user_id=user.sno, trek_id=trek.id, status='Confirmed')
                trek.available_slots -= 1
                if trek.available_slots == 0:
                    trek.status = 'Closed'
                db.session.add(new_booking)
                db.session.commit()
                flash('Trek booked successfully!', 'success')
        return redirect(url_for('user_dashboard'))
    search_query = request.args.get('search', '')
    difficulty_filter = request.args.get('difficulty', '')
    query = Trek.query
    if search_query:
        query = query.filter((Trek.trek_name.ilike(f'%{search_query}%')) | (Trek.location.ilike(f'%{search_query}%')))
    if difficulty_filter and difficulty_filter != 'All' and difficulty_filter != 'All Difficulties':
        query = query.filter(Trek.difficulty == difficulty_filter)
    treks = query.all()
    return render_template('user_dashboard.html', user=user, treks=treks)
@app.route('/user/bookings')
def user_bookings():
    if 'user_sno' not in session or session.get('role') != 'user':
        flash('Please login as a trekker to access this page.', 'danger')
        return redirect(url_for('login'))
    user = User.query.get(session['user_sno'])
    bookings = Booking.query.filter_by(user_id=user.sno).all() if 'Booking' in globals() else []
    return render_template('user_bookings.html', user=user, bookings=bookings)
if __name__=="__main__":
    app.run(debug=True)