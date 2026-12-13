"""Manual tests for the Library model. Run with:  python test_models.py"""
from models import Library

results = []


def check(label, condition):
    """Record a PASS/FAIL line for a case that should succeed."""
    results.append(condition)
    print(f"{'PASS' if condition else 'FAIL'} | {label}")


def expect_error(label, action):
    """Record a PASS/FAIL line for a case that must be blocked with a ValueError."""
    try:
        action()
    except ValueError as error:
        results.append(True)
        print(f"PASS | {label} -> blocked: {error}")
    else:
        results.append(False)
        print(f"FAIL | {label} -> NOT blocked (bug)")


lib = Library()

# 1. Typical: add a book (with a category)
lib.add_book("B1", "Python Basics", "Smith", None, "Technology")
check("1. Add a valid book", lib.find("B1") is not None
      and lib.find("B1").category == "Technology")

# 2. Typical: borrow an available book -> Borrowed
lib.borrow_book("B1")
check("2. Borrow an available book", lib.find("B1").status == "Borrowed")

# 3. Invalid: borrow the same book again while it is borrowed
expect_error("3. Borrow twice", lambda: lib.borrow_book("B1"))

# 4. Invalid: duplicate ID
expect_error("4. Duplicate ID", lambda: lib.add_book("B1", "Other", "Jones"))

# 5. Invalid: blank title
expect_error("5. Blank title", lambda: lib.add_book("B2", " ", "Jones"))

# 6. Invalid: unknown ID
expect_error("6. Unknown ID", lambda: lib.borrow_book("X9"))

# 7. Typical: return a borrowed book
lib.return_book("B1")
check("7. Return a borrowed book", lib.find("B1").available is True)

# 8. Boundary: returning a book that was not borrowed
expect_error("8. Return a book that is not borrowed", lambda: lib.return_book("B1"))

# 9. Rule: a returned book cannot be borrowed again
expect_error("9. Borrow again after return", lambda: lib.borrow_book("B1"))

# 10. Search by title, author, and category (not case sensitive)
check("10. Search 'smith' (author)", [b.title for b in lib.search("smith")] == ["Python Basics"])
check("11. Search 'TECHNOLOGY' (category)", len(lib.search("TECHNOLOGY")) == 1)
check("12. Search with no match", lib.search("zzz") == [])

# 13. Delete a book
lib.add_book("B3", "History 101", "Cruz", None, "History")
lib.remove_book("B3")
check("13. Delete a book", lib.find("B3") is None)

# 14. Invalid: delete an unknown book
expect_error("14. Delete unknown ID", lambda: lib.remove_book("X9"))

print(f"\n{sum(results)} of {len(results)} checks passed")