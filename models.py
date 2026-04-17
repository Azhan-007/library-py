from datetime import datetime

# Global In-Memory Stores
BOOKS_DB = []
MEMBERS_DB = []
TRANSACTIONS_DB = []

# ID Counters
_book_id_counter = 1
_member_id_counter = 1
_transaction_id_counter = 1

class Book:
    def __init__(self, title, author, isbn=None, publisher=None, year=None, quantity=1, available=1, category=None):
        global _book_id_counter
        self.id = _book_id_counter
        _book_id_counter += 1
        
        self.title = title
        self.author = author
        self.isbn = isbn
        self.publisher = publisher
        self.year = year
        self.quantity = quantity
        self.available = available
        self.category = category
        self.added_on = datetime.utcnow()

    @property
    def transactions(self):
        return [t for t in TRANSACTIONS_DB if t.book_id == self.id]

class Member:
    def __init__(self, name, email, phone=None, address=None, member_type='general', active=True):
        global _member_id_counter
        self.id = _member_id_counter
        _member_id_counter += 1
        
        self.name = name
        self.email = email
        self.phone = phone
        self.address = address
        self.member_type = member_type
        self.joined_on = datetime.utcnow()
        self.active = active

    @property
    def transactions(self):
        return [t for t in TRANSACTIONS_DB if t.member_id == self.id]


class Transaction:
    def __init__(self, book_id, member_id, issue_date=None, due_date=None, status='issued'):
        global _transaction_id_counter
        self.id = _transaction_id_counter
        _transaction_id_counter += 1
        
        self.book_id = book_id
        self.member_id = member_id
        self.issue_date = issue_date or datetime.utcnow()
        self.due_date = due_date
        self.return_date = None
        self.fine = 0.0
        self.status = status

    @property
    def book(self):
        return next((b for b in BOOKS_DB if b.id == self.book_id), None)
        
    @property
    def member(self):
        return next((m for m in MEMBERS_DB if m.id == self.member_id), None)
