from flask import Flask, render_template, request, redirect, url_for, flash
from models import db, User, URL
from flask_login import LoginManager, login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
import string
import random
import validators

app = Flask(__name__)

# App Config
app.config['SECRET_KEY'] = 'your_secret_key_here'
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///urls.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db.init_app(app)

# Flask-Login setup
login_manager = LoginManager()
login_manager.login_view = 'login'
login_manager.init_app(app)


@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Create database
with app.app_context():
    db.create_all()


# Function to generate unique short code
def generate_short_code(length=6):
    characters = string.ascii_letters + string.digits

    while True:
        short_code = ''.join(random.choice(characters) for _ in range(length))
        existing_url = URL.query.filter_by(short_code=short_code).first()

        if not existing_url:
            return short_code


# Home page
@app.route('/')
def home():
    return render_template('home.html')


# Signup page
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()

        # Username length validation
        if len(username) < 5 or len(username) > 9:
            flash("Username must be between 5 to 9 characters long", "danger")
            return redirect(url_for('signup'))

        # Check unique username
        existing_user = User.query.filter_by(username=username).first()
        if existing_user:
            flash("This username already exists...", "danger")
            return redirect(url_for('signup'))

        # Save new user
        hashed_password = generate_password_hash(password)
        new_user = User(username=username, password=hashed_password)

        db.session.add(new_user)
        db.session.commit()

        flash("Signup successful! Please login.", "success")
        return redirect(url_for('login'))

    return render_template('signup.html')


# Login page
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username').strip()
        password = request.form.get('password').strip()

        user = User.query.filter_by(username=username).first()

        if user and check_password_hash(user.password, password):
            login_user(user)
            flash("Login successful!", "success")
            return redirect(url_for('dashboard'))
        else:
            flash("Invalid username or password", "danger")

    return render_template('login.html')


# Logout
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash("Logged out successfully.", "info")
    return redirect(url_for('home'))


# Dashboard (URL shortener page after login)
@app.route('/dashboard', methods=['GET', 'POST'])
@login_required
def dashboard():
    short_url = None
    error = None
    user_urls = URL.query.filter_by(user_id=current_user.id).order_by(URL.id.desc()).all()

    if request.method == 'POST':
        original_url = request.form.get('url', '').strip()

        if not original_url:
            error = "Please enter a URL."
        else:
            if not original_url.startswith(('http://', 'https://')):
                original_url = 'https://' + original_url

            if not validators.url(original_url):
                error = "Please enter a valid URL."
            else:
                short_code = generate_short_code()
                new_url = URL(
                    original_url=original_url,
                    short_code=short_code,
                    user_id=current_user.id
                )

                db.session.add(new_url)
                db.session.commit()

                short_url = request.host_url + short_code

                # Refresh user URLs after adding new one
                user_urls = URL.query.filter_by(user_id=current_user.id).order_by(URL.id.desc()).all()

    return render_template('dashboard.html', short_url=short_url, error=error, urls=user_urls)


# Redirect short URL
@app.route('/<short_code>')
def redirect_url(short_code):
    url = URL.query.filter_by(short_code=short_code).first()

    if url:
        return redirect(url.original_url)

    return "URL not found", 404


# History page
@app.route('/history')
@login_required
def history():
    user_urls = URL.query.filter_by(user_id=current_user.id).order_by(URL.id.desc()).all()
    return render_template('history.html', urls=user_urls)


if __name__ == '__main__':
    app.run(debug=True)