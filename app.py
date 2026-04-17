import math
from flask import Flask, render_template, request, redirect, url_for, flash
from models import BOOKS_DB, MEMBERS_DB, TRANSACTIONS_DB, Book, Member, Transaction
from config import Config
from datetime import datetime, timedelta

app = Flask(__name__)
app.config.from_object(Config)

FINE_PER_DAY = 2   # rupees per day
LOAN_PERIOD = 14   # days

@app.context_processor
def inject_now():
    return {'now': datetime.utcnow()}

# ──────────────────────────────────────
# Pagination Helper Class
# ──────────────────────────────────────
class DummyPagination:
    def __init__(self, items, page, per_page):
        self.page = page
        self.per_page = per_page
        self.total = len(items)
        self.pages = math.ceil(self.total / per_page) if self.total > 0 else 1
        start = (page - 1) * per_page
        self.items = items[start:start + per_page]
        
        self.has_prev = page > 1
        self.has_next = page < self.pages
        self.prev_num = page - 1
        self.next_num = page + 1

    def iter_pages(self):
        return range(1, self.pages + 1)

# ──────────────────────────────────────
# Dashboard
# ──────────────────────────────────────
@app.route('/')
def dashboard():
    total_books = len(BOOKS_DB)
    total_members = len(MEMBERS_DB)
    books_issued = sum(1 for t in TRANSACTIONS_DB if t.status == 'issued')
    available = sum(b.available for b in BOOKS_DB)

    # recent 5 transactions
    recent = sorted(TRANSACTIONS_DB, key=lambda t: t.issue_date, reverse=True)[:5]

    return render_template('dashboard.html',
                           total_books=total_books,
                           total_members=total_members,
                           books_issued=books_issued,
                           available=available,
                           recent=recent)

# ──────────────────────────────────────
# Books
# ──────────────────────────────────────
@app.route('/books')
def books():
    page = request.args.get('page', 1, type=int)
    sorted_books = sorted(BOOKS_DB, key=lambda b: b.title.lower())
    paginated_books = DummyPagination(sorted_books, page, 10)
    return render_template('books.html', books=paginated_books)

@app.route('/books/add', methods=['GET', 'POST'])
def add_book():
    if request.method == 'POST':
        title = request.form['title'].strip()
        author = request.form['author'].strip()
        isbn = request.form.get('isbn', '').strip()
        publisher = request.form.get('publisher', '').strip()
        year = request.form.get('year')
        year = int(year) if year else None
        quantity = int(request.form.get('quantity', 1))
        category = request.form.get('category', '').strip()

        if not title or not author:
            flash('Title and Author are required.', 'danger')
            return redirect(url_for('add_book'))

        if isbn and any(b.isbn == isbn for b in BOOKS_DB):
            flash('A book with this ISBN already exists.', 'warning')
            return redirect(url_for('add_book'))

        book = Book(
            title=title, author=author, isbn=isbn or None,
            publisher=publisher or None, year=year,
            quantity=quantity, available=quantity,
            category=category or None
        )
        BOOKS_DB.append(book)
        flash(f'"{title}" added successfully!', 'success')
        return redirect(url_for('books'))

    return render_template('add_book.html')

@app.route('/books/edit/<int:id>', methods=['GET', 'POST'])
def edit_book(id):
    book = next((b for b in BOOKS_DB if b.id == id), None)
    if not book:
        flash('Book not found.', 'danger')
        return redirect(url_for('books'))

    if request.method == 'POST':
        book.title = request.form['title'].strip()
        book.author = request.form['author'].strip()
        book.isbn = request.form.get('isbn', '').strip() or None
        book.publisher = request.form.get('publisher', '').strip() or None
        
        year = request.form.get('year')
        book.year = int(year) if year else None
        
        new_qty = int(request.form.get('quantity', 1))
        book.category = request.form.get('category', '').strip() or None

        diff = new_qty - book.quantity
        book.quantity = new_qty
        book.available = max(0, book.available + diff)

        flash('Book updated.', 'success')
        return redirect(url_for('books'))

    return render_template('add_book.html', book=book, editing=True)

@app.route('/books/delete/<int:id>')
def delete_book(id):
    global TRANSACTIONS_DB
    book = next((b for b in BOOKS_DB if b.id == id), None)
    if not book:
        return redirect(url_for('books'))

    issued = sum(1 for t in TRANSACTIONS_DB if t.book_id == id and t.status == 'issued')
    if issued > 0:
        flash('Cannot delete — copies are currently issued.', 'danger')
        return redirect(url_for('books'))

    BOOKS_DB.remove(book)
    # Also clean up past transactions for this book
    TRANSACTIONS_DB = [t for t in TRANSACTIONS_DB if t.book_id != id]

    flash('Book deleted.', 'success')
    return redirect(url_for('books'))

# ──────────────────────────────────────
# Members
# ──────────────────────────────────────
@app.route('/members')
def members():
    page = request.args.get('page', 1, type=int)
    sorted_members = sorted(MEMBERS_DB, key=lambda m: m.name.lower())
    paginated_members = DummyPagination(sorted_members, page, 10)
    return render_template('members.html', members=paginated_members)

@app.route('/members/add', methods=['GET', 'POST'])
def add_member():
    if request.method == 'POST':
        name = request.form['name'].strip()
        email = request.form['email'].strip()
        phone = request.form.get('phone', '').strip()
        address = request.form.get('address', '').strip()
        member_type = request.form.get('member_type', 'general')

        if not name or not email:
            flash('Name and Email are required.', 'danger')
            return redirect(url_for('add_member'))

        if any(m.email == email for m in MEMBERS_DB):
            flash('A member with this email already exists.', 'warning')
            return redirect(url_for('add_member'))

        member = Member(
            name=name, email=email, phone=phone or None,
            address=address or None, member_type=member_type
        )
        MEMBERS_DB.append(member)
        flash(f'{name} registered successfully!', 'success')
        return redirect(url_for('members'))

    return render_template('add_member.html')

@app.route('/members/edit/<int:id>', methods=['GET', 'POST'])
def edit_member(id):
    member = next((m for m in MEMBERS_DB if m.id == id), None)
    if not member:
        return redirect(url_for('members'))

    if request.method == 'POST':
        member.name = request.form['name'].strip()
        member.email = request.form['email'].strip()
        member.phone = request.form.get('phone', '').strip() or None
        member.address = request.form.get('address', '').strip() or None
        member.member_type = request.form.get('member_type', 'general')

        flash('Member updated.', 'success')
        return redirect(url_for('members'))

    return render_template('add_member.html', member=member, editing=True)

@app.route('/members/delete/<int:id>')
def delete_member(id):
    global TRANSACTIONS_DB
    member = next((m for m in MEMBERS_DB if m.id == id), None)
    if not member:
        return redirect(url_for('members'))

    issued = sum(1 for t in TRANSACTIONS_DB if t.member_id == id and t.status == 'issued')
    if issued > 0:
        flash('Cannot delete — member has unreturned books.', 'danger')
        return redirect(url_for('members'))

    MEMBERS_DB.remove(member)
    TRANSACTIONS_DB = [t for t in TRANSACTIONS_DB if t.member_id != id]

    flash('Member removed.', 'success')
    return redirect(url_for('members'))

# ──────────────────────────────────────
# Issue & Return
# ──────────────────────────────────────
@app.route('/issue', methods=['GET', 'POST'])
def issue_book():
    if request.method == 'POST':
        book_id = request.form.get('book_id', type=int)
        member_id = request.form.get('member_id', type=int)

        book = next((b for b in BOOKS_DB if b.id == book_id), None)
        member = next((m for m in MEMBERS_DB if m.id == member_id), None)

        if not book or not member:
            flash('Invalid book or member.', 'danger')
            return redirect(url_for('issue_book'))

        if book.available < 1:
            flash('No copies available.', 'warning')
            return redirect(url_for('issue_book'))

        already = any(t.book_id == book_id and t.member_id == member_id and t.status == 'issued' for t in TRANSACTIONS_DB)
        if already:
            flash('This member already has a copy of this book.', 'warning')
            return redirect(url_for('issue_book'))

        txn = Transaction(
            book_id=book_id,
            member_id=member_id,
            issue_date=datetime.utcnow(),
            due_date=datetime.utcnow() + timedelta(days=LOAN_PERIOD)
        )
        book.available -= 1
        TRANSACTIONS_DB.append(txn)

        flash(f'"{book.title}" issued to {member.name}.', 'success')
        return redirect(url_for('transactions'))

    available_books = sorted((b for b in BOOKS_DB if b.available > 0), key=lambda b: b.title.lower())
    active_members = sorted((m for m in MEMBERS_DB if m.active), key=lambda m: m.name.lower())
    return render_template('issue_book.html', books=available_books, members=active_members)

@app.route('/return', methods=['GET', 'POST'])
def return_book():
    if request.method == 'POST':
        txn_id = request.form.get('transaction_id', type=int)
        txn = next((t for t in TRANSACTIONS_DB if t.id == txn_id), None)

        if not txn or txn.status == 'returned':
            flash('Invalid or already returned.', 'danger')
            return redirect(url_for('return_book'))

        txn.return_date = datetime.utcnow()
        txn.status = 'returned'

        if txn.return_date > txn.due_date:
            overdue_days = (txn.return_date - txn.due_date).days
            txn.fine = overdue_days * FINE_PER_DAY

        book = next((b for b in BOOKS_DB if b.id == txn.book_id), None)
        if book:
            book.available += 1

        if txn.fine > 0:
            days_late = (txn.return_date - txn.due_date).days
            flash(f'Book returned. Fine: ₹{txn.fine:.0f} ({days_late} days overdue)', 'warning')
        else:
            flash('Book returned successfully!', 'success')

        return redirect(url_for('transactions'))

    issued = sorted((t for t in TRANSACTIONS_DB if t.status == 'issued'), key=lambda t: t.due_date)
    return render_template('return_book.html', issued=issued)

# ──────────────────────────────────────
# Transactions
# ──────────────────────────────────────
@app.route('/transactions')
def transactions():
    page = request.args.get('page', 1, type=int)
    sorted_txns = sorted(TRANSACTIONS_DB, key=lambda t: t.issue_date, reverse=True)
    paginated_txns = DummyPagination(sorted_txns, page, 15)
    return render_template('transactions.html', transactions=paginated_txns)

# ──────────────────────────────────────
# Search
# ──────────────────────────────────────
@app.route('/search')
def search():
    q = request.args.get('q', '').strip().lower()
    results = []
    if q:
        for b in BOOKS_DB:
            if (q in b.title.lower() or 
                q in b.author.lower() or 
                (b.isbn and q in b.isbn.lower()) or 
                (b.category and q in b.category.lower())):
                results.append(b)
    return render_template('search.html', results=results, query=request.args.get('q', '').strip())

if __name__ == '__main__':
    app.run(debug=True, port=5000)
