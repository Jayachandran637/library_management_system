from flask_sqlalchemy import SQLAlchemy
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()

class User(db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(20), default='user')  # 'admin' or 'user'
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    borrows = db.relationship('Borrow', backref='user', lazy=True, cascade='all, delete-orphan')
    
    def set_password(self, password):
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        return check_password_hash(self.password_hash, password)
    
    def is_admin(self):
        return self.role == 'admin'

class Book(db.Model):
    __tablename__ = 'books'
    
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(200), nullable=False)
    author = db.Column(db.String(100), nullable=False)
    category = db.Column(db.String(50), nullable=False)
    isbn = db.Column(db.String(20), unique=True)
    quantity = db.Column(db.Integer, default=1)
    available_quantity = db.Column(db.Integer, default=1)
    cover_image = db.Column(db.String(200), default='default-book.jpg')
    description = db.Column(db.Text)
    publication_year = db.Column(db.Integer)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    
    borrows = db.relationship('Borrow', backref='book', lazy=True, cascade='all, delete-orphan')
    
    def is_available(self):
        return self.available_quantity > 0
    
    def borrow_book(self):
        if self.is_available():
            self.available_quantity -= 1
            return True
        return False
    
    def return_book(self):
        if self.available_quantity < self.quantity:
            self.available_quantity += 1
            return True
        return False

class Borrow(db.Model):
    __tablename__ = 'borrows'
    
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False)
    book_id = db.Column(db.Integer, db.ForeignKey('books.id'), nullable=False)
    issue_date = db.Column(db.DateTime, default=datetime.utcnow)
    due_date = db.Column(db.DateTime, nullable=False)
    return_date = db.Column(db.DateTime)
    status = db.Column(db.String(20), default='borrowed')  # 'borrowed', 'returned', 'overdue'
    
    def is_overdue(self):
        if self.status == 'borrowed' and datetime.utcnow() > self.due_date:
            self.status = 'overdue'
            return True
        return False
    
    def return_book(self):
        self.return_date = datetime.utcnow()
        self.status = 'returned'
        self.book.return_book()