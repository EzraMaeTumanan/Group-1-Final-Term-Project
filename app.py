"""Flask routes and request handling for the Mini Library Borrowing System"""
import math
import os
import secrets
from flask import (Flask, render_template, request, redirect,
                   url_for, flash)
from models import Library

app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY') or secrets.token_hex(32)
app.config['MAX_CONTENT_LENGTH'] = 2 * 1024 * 1024  # 2 MB upload limit

UPLOAD_FOLDER = os.path.join(app.static_folder, 'uploads')
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif', 'webp'}
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

PER_PAGE_OPTIONS = [5, 10, 20]
DEFAULT_PER_PAGE = 5
FEATURED_COUNT = 10
MARQUEE_MIN = 7      # loop/scroll only when there are MORE than 6 books
CATEGORIES = ["Fiction", "Non-fiction", "Reference", "Science", "Technology",
              "Mathematics", "History", "Literature", "Biography", "Arts"]

# In-memory data: the books live in this object and reset every time the app starts.
library = Library()

SAMPLE_BOOKS = [
    ("B001", "The Science of Scaling", "Benjamin Hardy and Blake Ericks", "ba940dca178756d7.png"),
    ("B002", "Carl Sagan Cosmos", "Ann Druyan", "1c11d77e3a1236b9.jpg"),
    ("B003", "Geometry", "Ron Larson & Laurie Buswell", "1c4584d89d01ba33.jpg"),
    ("B004", "Moonlight Lilac", "CASSN'CASE", "e7c85429814132ad.jpg"),
    ("B005", "American History", "Billy Wellman", "5374a0878d7d65ca.jpg"),
    ("B006", "Philippine history", "Teodoro A. Agoncillo", "d11e5576454ae75f.jpg"),
    ("B007", "Technology", "Tom Jackson", "3388a4d467c79a09.jpg"),
    ("B008", "Master Python Fundamentlas", "Benjamin Bennit Alexander", "75aa44a6fe9e5aaf.jpg"),
    ("B014", "Call of the Sirens", "KB Benson", "call-of-the-sirens.jpg"),
]
SAMPLE_COVERS = {book[3] for book in SAMPLE_BOOKS}   # covers that ship with the project
SAMPLE_CATEGORIES = {                                # category of each sample book
    "B001": "Science",
    "B002": "Science",
    "B003": "Mathematics",
    "B004": "Fiction",
    "B005": "History",
    "B006": "History",
    "B007": "Technology",
    "B008": "Technology",
    "B014": "Fiction",
}
SAMPLE_BORROWED_BEFORE = {"B005"}   # books that were borrowed and returned before


def load_sample_books():
    """Reset the library to the sample books and delete uploaded covers."""
    for name in os.listdir(UPLOAD_FOLDER):
        if name not in SAMPLE_COVERS:
            path = os.path.join(UPLOAD_FOLDER, name)
            if os.path.isfile(path):
                os.remove(path)
    library.books.clear()
    for book_id, title, author, *cover in SAMPLE_BOOKS:
        library.add_book(book_id, title, author,
                         cover[0] if cover else None,
                         SAMPLE_CATEGORIES.get(book_id, ''))
        if book_id in SAMPLE_BORROWED_BEFORE:
            library.find(book_id).borrowed_before = True


def image_extension(filename):
    """Return the lowercase extension if it is an allowed image type, else None."""
    if '.' not in filename:
        return None
    ext = filename.rsplit('.', 1)[1].lower()
    return ext if ext in ALLOWED_EXTENSIONS else None


def page_window(page, pages):
    """Page numbers to show, with None where an ellipsis goes."""
    if pages <= 7:
        return list(range(1, pages + 1))
    nums = sorted(n for n in {1, pages, page - 1, page, page + 1} if 1 <= n <= pages)
    result = []
    for n in nums:
        if result and n - result[-1] > 1:
            result.append(None)
        result.append(n)
    return result


def list_redirect():
    """Go back to the same search, page, and page size after an action."""
    return redirect(url_for('index',
                            q=request.form.get('q', ''),
                            page=request.form.get('page', 1),
                            per_page=request.form.get('per_page', DEFAULT_PER_PAGE)))


# Data resets on start: always begin with the sample books.
load_sample_books()


@app.route('/')
def index():
    q = request.args.get('q', '').strip()
    per_page = request.args.get('per_page', DEFAULT_PER_PAGE, type=int)
    if per_page not in PER_PAGE_OPTIONS:
        per_page = DEFAULT_PER_PAGE

    results = library.search(q)
    found = len(results)
    pages = max(1, math.ceil(found / per_page))
    page = min(max(request.args.get('page', 1, type=int), 1), pages)
    start = (page - 1) * per_page
    books = results[start:start + per_page]

    # Book section (right side): one shelf per category that has books.
    sections = []
    for c in CATEGORIES:
        shelf = library.by_category(c)
        if shelf:
            sections.append((c, shelf))

    # Discover banner: the featured pick first, then the other books.
    pick = library.recommend()
    slides = ([pick] if pick else []) + [b for b in library.books if b is not pick]
    slides = slides[:FEATURED_COUNT]

    total = len(library.books)
    available = sum(1 for b in library.books if b.can_borrow)
    return render_template('index.html', books=books, q=q,
                           page=page, pages=pages, per_page=per_page,
                           per_page_options=PER_PAGE_OPTIONS,
                           page_numbers=page_window(page, pages),
                           found=found,
                           first=start + 1 if found else 0,
                           last=start + len(books),
                           scroll=any(k in request.args for k in ('q', 'page', 'per_page')),
                           sections=sections, marquee_min=MARQUEE_MIN,
                           all_books=library.books,
                           featured=slides,
                           total=total, available=available,
                           borrowed=sum(1 for b in library.books if not b.available),
                           pick=pick,
                           categories=CATEGORIES)


@app.route('/add', methods=['POST'])
def add():
    book_id = request.form.get('book_id', '').strip()
    category = request.form.get('category', '').strip()
    file = request.files.get('cover')
    has_file = file is not None and file.filename != ''
    try:
        if category not in CATEGORIES:
            raise ValueError('Please choose a category.')
        ext = None
        if has_file:
            ext = image_extension(file.filename)
            if ext is None:
                raise ValueError('Cover must be a PNG, JPG, GIF, or WEBP image.')
        library.add_book(book_id,
                         request.form.get('title', ''),
                         request.form.get('author', ''),
                         None, category)
        if has_file:
            filename = f"{secrets.token_hex(8)}.{ext}"
            file.save(os.path.join(UPLOAD_FOLDER, filename))
            library.find(book_id).cover = filename
        flash('Book added.', 'success')
    except ValueError as error:
        flash(str(error), 'danger')
    return redirect(url_for('index'))


@app.route('/borrow', methods=['POST'])
def borrow():
    try:
        library.borrow_book(request.form.get('book_id', ''))
        flash('Book borrowed.', 'success')
    except ValueError as error:
        flash(str(error), 'danger')
    return list_redirect()


@app.route('/return', methods=['POST'])
def return_book():
    try:
        library.return_book(request.form.get('book_id', ''))
        flash('Book returned.', 'success')
    except ValueError as error:
        flash(str(error), 'danger')
    return list_redirect()


@app.route('/delete', methods=['POST'])
def delete():
    try:
        book = library.remove_book(request.form.get('book_id', ''))
        # Remove the uploaded cover file too (keep the sample covers).
        if book.cover and book.cover not in SAMPLE_COVERS:
            path = os.path.join(UPLOAD_FOLDER, book.cover)
            if os.path.exists(path):
                os.remove(path)
        flash('Book deleted.', 'success')
    except ValueError as error:
        flash(str(error), 'danger')
    return list_redirect()


@app.route('/reset', methods=['POST'])
def reset():
    load_sample_books()
    flash('Library reset to the sample books.', 'success')
    return redirect(url_for('index'))


@app.errorhandler(413)
def file_too_large(error):
    flash('Image is too large (2 MB maximum).', 'danger')
    return redirect(url_for('index'))


if __name__ == '__main__':
    app.run(debug=True)  # Local development only. Stop with Ctrl+C.