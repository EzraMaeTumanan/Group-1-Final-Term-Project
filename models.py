"""Library model: core logic runs in Python"""


class Book:
    def __init__(self, book_id, title, author, cover=None, category=""):
        self.book_id = book_id
        self.title = title
        self.author = author
        self.cover = cover  # filename of an uploaded image, or None
        self.category = category  # e.g. "Romance", "Drama"
        self.available = True
        self.borrowed_before = False  # True once the book has been borrowed

    @property
    def can_borrow(self):
        """A book can be borrowed only once: never borrowed before, and in the library now."""
        return self.available and not self.borrowed_before

    @property
    def status(self):
        if not self.available:
            return "Borrowed"
        return "Returned" if self.borrowed_before else "Available"

    @property
    def status_key(self):
        return {"Available": "ok", "Borrowed": "out", "Returned": "done"}[self.status]


class Library:
    def __init__(self):
        self.books = []

    def find(self, book_id):
        for book in self.books:
            if book.book_id == book_id:
                return book
        return None

    def add_book(self, book_id, title, author, cover=None, category=""):
        book_id, title, author = book_id.strip(), title.strip(), author.strip()
        if not book_id or not title or not author:
            raise ValueError("ID, title, and author are required.")
        if self.find(book_id):
            raise ValueError(f"Book ID {book_id} already exists.")
        self.books.append(Book(book_id, title, author, cover, category))

    def remove_book(self, book_id):
        """Delete a book. A borrowed book must be returned first."""
        book = self.find(book_id)
        if book is None:
            raise ValueError("Book not found.")
        if not book.available:
            raise ValueError(f"'{book.title}' is borrowed. Return it before deleting.")
        self.books.remove(book)
        return book

    def search(self, query):
        """Match the query against title, author, or category."""
        query = query.strip().lower()
        if not query:
            return list(self.books)
        return [b for b in self.books
                if query in b.title.lower()
                or query in b.author.lower()
                or query in b.category.lower()]

    def by_category(self, category):
        """Books in one category; an empty category means all books."""
        if not category:
            return list(self.books)
        return [b for b in self.books if b.category == category]

    def borrow_book(self, book_id):
        book = self.find(book_id)
        if book is None:
            raise ValueError("Book not found.")
        if not book.available:
            raise ValueError(f"'{book.title}' is already borrowed.")
        if book.borrowed_before:
            raise ValueError(f"'{book.title}' was already borrowed and returned. "
                             "It cannot be borrowed again.")
        book.available = False
        book.borrowed_before = True

    def return_book(self, book_id):
        book = self.find(book_id)
        if book is None:
            raise ValueError("Book not found.")
        if book.available:
            raise ValueError(f"'{book.title}' was not borrowed.")
        book.available = True

    def recommend(self):
        """Featured pick: the first book with a cover image, else the first book."""
        for book in self.books:
            if book.cover:
                return book
        return self.books[0] if self.books else None