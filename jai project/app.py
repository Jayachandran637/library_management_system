import os
import sys

# Add the project directory to the Python path
project_dir = os.path.dirname(os.path.abspath(__file__))
if project_dir not in sys.path:
    sys.path.insert(0, project_dir)

# Dynamically import local modules
def import_local_module(module_name, file_path):
    import importlib.util
    spec = importlib.util.spec_from_file_location(module_name, file_path)
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module

# Import config and models
config = import_local_module('config', os.path.join(project_dir, 'config.py'))
models = import_local_module('models', os.path.join(project_dir, 'model.py'))

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify, session
from werkzeug.utils import secure_filename
from datetime import datetime, timedelta
from functools import wraps
import json

from config import Config
from models import db, User, Book, Borrow

app = Flask(__name__)
app.config.from_object(Config)

# Initialize database
db.init_app(app)

# Create upload folder if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Helper function for file upload validation
def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

# Decorators for authentication and admin access
def login_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        return f(*args, **kwargs)
    return decorated_function

def admin_required(f):
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'warning')
            return redirect(url_for('login'))
        
        user = User.query.get(session['user_id'])
        if not user or not user.is_admin():
            flash('You do not have permission to access this page.', 'danger')
            return redirect(url_for('dashboard'))
        return f(*args, **kwargs)
    return decorated_function

# Routes
@app.route('/')
def index():
    return render_template('index.html')

@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        password = request.form['password']
        
        # Check if user already exists
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered. Please login.', 'warning')
            return redirect(url_for('login'))
        
        # Create new user
        user = User(name=name, email=email)
        user.set_password(password)
        
        # First user becomes admin
        if User.query.count() == 0:
            user.role = 'admin'
        
        db.session.add(user)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('login'))
    
    return render_template('register.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.check_password(password):
            session['user_id'] = user.id
            session['user_name'] = user.name
            session['user_role'] = user.role
            
            flash(f'Welcome back, {user.name}!', 'success')
            
            if user.is_admin():
                return redirect(url_for('admin_dashboard'))
            return redirect(url_for('dashboard'))
        else:
            flash('Invalid email or password.', 'danger')
    
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash('You have been logged out.', 'info')
    return redirect(url_for('index'))

@app.route('/dashboard')
@login_required
def dashboard():
    user = User.query.get(session['user_id'])
    
    # Get user's borrowed books
    borrowed_books = Borrow.query.filter_by(
        user_id=user.id, 
        status='borrowed'
    ).all()
    
    # Get user's reading history
    history = Borrow.query.filter_by(
        user_id=user.id
    ).order_by(Borrow.issue_date.desc()).limit(10).all()
    
    # Get recommended books (random selection for demo)
    recommended_books = Book.query.filter(
        Book.available_quantity > 0
    ).order_by(db.func.random()).limit(6).all()
    
    return render_template(
        'dashboard.html',
        user=user,
        borrowed_books=borrowed_books,
        history=history,
        recommended_books=recommended_books,
        now=datetime.utcnow()
    )

@app.route('/books')
@login_required
def books():
    page = request.args.get('page', 1, type=int)
    category = request.args.get('category', 'all')
    search = request.args.get('search', '')
    
    query = Book.query
    
    if category != 'all':
        query = query.filter_by(category=category)
    
    if search:
        query = query.filter(
            db.or_(
                Book.title.ilike(f'%{search}%'),
                Book.author.ilike(f'%{search}%'),
                Book.isbn.ilike(f'%{search}%')
            )
        )
    
    books = query.paginate(page=page, per_page=12, error_out=False)
    
    # Get all categories for filter
    categories = db.session.query(Book.category).distinct().all()
    categories = [c[0] for c in categories]
    
    return render_template(
        'books.html',
        books=books,
        categories=categories,
        current_category=category,
        search=search
    )

@app.route('/book/<int:book_id>')
@login_required
def book_detail(book_id):
    book = Book.query.get_or_404(book_id)
    return render_template('book_detail.html', book=book)

@app.route('/borrow/<int:book_id>', methods=['POST'])
@login_required
def borrow_book(book_id):
    book = Book.query.get_or_404(book_id)
    user = User.query.get(session['user_id'])
    
    # Check if book is available
    if not book.is_available():
        flash('This book is currently not available.', 'warning')
        return redirect(url_for('books'))
    
    # Check if user already borrowed this book
    existing_borrow = Borrow.query.filter_by(
        user_id=user.id,
        book_id=book_id,
        status='borrowed'
    ).first()
    
    if existing_borrow:
        flash('You have already borrowed this book.', 'warning')
        return redirect(url_for('books'))
    
    # Create borrow record
    borrow = Borrow(
        user_id=user.id,
        book_id=book_id,
        due_date=datetime.utcnow() + timedelta(days=14)  # 14 days borrowing period
    )
    
    book.borrow_book()
    
    db.session.add(borrow)
    db.session.commit()
    
    flash(f'Successfully borrowed "{book.title}". Please return by {borrow.due_date.strftime("%Y-%m-%d")}.', 'success')
    return redirect(url_for('dashboard'))

@app.route('/return/<int:borrow_id>', methods=['POST'])
@login_required
def return_book(borrow_id):
    borrow = Borrow.query.get_or_404(borrow_id)
    
    # Verify that the user owns this borrow record
    if borrow.user_id != session['user_id']:
        flash('You cannot return a book you did not borrow.', 'danger')
        return redirect(url_for('dashboard'))
    
    if borrow.status == 'returned':
        flash('This book has already been returned.', 'info')
        return redirect(url_for('dashboard'))
    
    borrow.return_book()
    db.session.commit()
    
    flash(f'Successfully returned "{borrow.book.title}". Thank you!', 'success')
    return redirect(url_for('dashboard'))

@app.route('/borrow-history')
@login_required
def borrow_history():
    user = User.query.get(session['user_id'])
    borrows = Borrow.query.filter_by(user_id=user.id).order_by(Borrow.issue_date.desc()).all()
    return render_template('borrow_history.html', borrows=borrows, datetime=datetime)

# Admin Routes
@app.route('/admin/dashboard')
@admin_required
def admin_dashboard():
    # Statistics
    total_books = Book.query.count()
    total_users = User.query.count()
    active_borrows = Borrow.query.filter_by(status='borrowed').count()
    overdue_books = Borrow.query.filter_by(status='overdue').count()
    
    # Recent activities
    recent_borrows = Borrow.query.order_by(Borrow.issue_date.desc()).limit(10).all()
    
    # Chart data
    borrow_stats = db.session.query(
        db.func.strftime('%Y-%m', Borrow.issue_date).label('month'),
        db.func.count(Borrow.id).label('count')
    ).group_by('month').order_by('month').limit(6).all()
    
    chart_labels = [stat.month for stat in borrow_stats]
    chart_data = [stat.count for stat in borrow_stats]
    
    return render_template(
        'admin_dashboard.html',
        total_books=total_books,
        total_users=total_users,
        active_borrows=active_borrows,
        overdue_books=overdue_books,
        recent_borrows=recent_borrows,
        chart_labels=json.dumps(chart_labels),
        chart_data=json.dumps(chart_data)
    )

@app.route('/admin/books')
@admin_required
def admin_books():
    books = Book.query.all()
    return render_template('admin_books.html', books=books)

@app.route('/admin/book/add', methods=['GET', 'POST'])
@admin_required
def add_book():
    if request.method == 'POST':
        title = request.form['title']
        author = request.form['author']
        category = request.form['category']
        isbn = request.form['isbn']
        quantity = int(request.form['quantity'])
        description = request.form['description']
        publication_year = request.form.get('publication_year')
        
        # Handle file upload
        cover_image = 'default-book.jpg'
        if 'cover_image' in request.files:
            file = request.files['cover_image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                # Add timestamp to filename to avoid duplicates
                name, ext = os.path.splitext(filename)
                filename = f"{name}_{datetime.utcnow().timestamp()}{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                cover_image = filename
        
        book = Book(
            title=title,
            author=author,
            category=category,
            isbn=isbn,
            quantity=quantity,
            available_quantity=quantity,
            cover_image=cover_image,
            description=description,
            publication_year=publication_year if publication_year else None
        )
        
        db.session.add(book)
        db.session.commit()
        
        flash('Book added successfully!', 'success')
        return redirect(url_for('admin_books'))
    
    return render_template('add_book.html')

@app.route('/admin/book/edit/<int:book_id>', methods=['GET', 'POST'])
@admin_required
def edit_book(book_id):
    book = Book.query.get_or_404(book_id)
    
    if request.method == 'POST':
        book.title = request.form['title']
        book.author = request.form['author']
        book.category = request.form['category']
        book.isbn = request.form['isbn']
        new_quantity = int(request.form['quantity'])
        book.description = request.form['description']
        book.publication_year = request.form.get('publication_year')
        
        # Handle quantity change
        if new_quantity != book.quantity:
            diff = new_quantity - book.quantity
            book.quantity = new_quantity
            book.available_quantity += diff
            if book.available_quantity < 0:
                book.available_quantity = 0
        
        # Handle file upload
        if 'cover_image' in request.files:
            file = request.files['cover_image']
            if file and file.filename and allowed_file(file.filename):
                filename = secure_filename(file.filename)
                name, ext = os.path.splitext(filename)
                filename = f"{name}_{datetime.utcnow().timestamp()}{ext}"
                file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                book.cover_image = filename
        
        db.session.commit()
        flash('Book updated successfully!', 'success')
        return redirect(url_for('admin_books'))
    
    return render_template('edit_book.html', book=book)

@app.route('/admin/book/delete/<int:book_id>', methods=['POST'])
@admin_required
def delete_book(book_id):
    book = Book.query.get_or_404(book_id)
    
    # Check if book is currently borrowed
    active_borrows = Borrow.query.filter_by(book_id=book_id, status='borrowed').count()
    if active_borrows > 0:
        flash('Cannot delete book while it is borrowed.', 'danger')
        return redirect(url_for('admin_books'))
    
    db.session.delete(book)
    db.session.commit()
    
    flash('Book deleted successfully!', 'success')
    return redirect(url_for('admin_books'))

@app.route('/admin/users')
@admin_required
def admin_users():
    users = User.query.all()
    return render_template('admin_users.html', users=users)

@app.route('/admin/borrows')
@admin_required
def admin_borrows():
    borrows = Borrow.query.order_by(Borrow.issue_date.desc()).all()
    return render_template('admin_borrows.html', borrows=borrows, datetime=datetime)

# API endpoints for AJAX
@app.route('/api/search-books')
def api_search_books():
    query = request.args.get('q', '')
    if len(query) < 2:
        return jsonify([])
    
    books = Book.query.filter(
        db.or_(
            Book.title.ilike(f'%{query}%'),
            Book.author.ilike(f'%{query}%')
        )
    ).limit(10).all()
    
    results = [{
        'id': book.id,
        'title': book.title,
        'author': book.author,
        'cover': book.cover_image,
        'available': book.available_quantity
    } for book in books]
    
    return jsonify(results)

@app.route('/api/dark-mode-toggle', methods=['POST'])
def dark_mode_toggle():
    data = request.get_json()
    session['dark_mode'] = data.get('dark_mode', False)
    return jsonify({'success': True})

# Create database tables
with app.app_context():
    db.create_all()
    
    # Create sample data if database is empty
    if Book.query.count() == 0:
        sample_books = [
            Book(
                title='The Great Gatsby',
                author='F. Scott Fitzgerald',
                category='Fiction',
                isbn='9780743273565',
                quantity=5,
                available_quantity=5,
                description='A classic novel about the American Dream.',
                publication_year=1925
            ),
            Book(
                title='To Kill a Mockingbird',
                author='Harper Lee',
                category='Fiction',
                isbn='9780061120084',
                quantity=3,
                available_quantity=3,
                description='A powerful story of racial injustice.',
                publication_year=1960
            ),
            Book(
                title='1984',
                author='George Orwell',
                category='Science Fiction',
                isbn='9780451524935',
                quantity=4,
                available_quantity=4,
                description='A dystopian social science fiction novel.',
                publication_year=1949
            ),
            Book(
                title='The Hobbit',
                author='J.R.R. Tolkien',
                category='Fantasy',
                isbn='9780547928227',
                quantity=3,
                available_quantity=3,
                description='A fantasy novel and children\'s book.',
                publication_year=1937
            ),
            Book(
                title='Pride and Prejudice',
                author='Jane Austen',
                category='Romance',
                isbn='9780141439518',
                quantity=2,
                available_quantity=2,
                description='A romantic novel of manners.',
                publication_year=1813
            ),
            Book(
                title='The Catcher in the Rye',
                author='J.D. Salinger',
                category='Fiction',
                isbn='9780316769488',
                quantity=3,
                available_quantity=3,
                description='A story about teenage alienation.',
                publication_year=1951
            )
        ]
        
        for book in sample_books:
            db.session.add(book)
        
        db.session.commit()

if __name__ == '__main__':
    app.run(debug=True)