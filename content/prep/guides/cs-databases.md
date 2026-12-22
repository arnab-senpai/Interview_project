---
id: cs-databases
title: "Databases and SQL, with a small library"
track: cs
kind: chapter
format: lesson
minutes: 70
summary: "Tables and keys, the five SQL shapes that interviews use, missing values, normal forms, indexes and transactions. You write four queries, and they run against a real database in your browser."
sources:
  - { title: "PostgreSQL documentation, Tutorial: the SQL language", url: "https://www.postgresql.org/docs/current/tutorial-sql.html" }
  - { title: "SDE internship interview experience, early 2026: 15 multiple-choice questions on OS, DBMS and memory in the online assessment (a candidate's post)", url: "https://leetcode.com/discuss/post/7703521/title-sde-internship-interview-experienc-sbqj/" }
  - { title: "The library, its members and its loans are made up for this lesson" }
lastVerified: 2026-12-22
---

## Before you start

You need no SQL. If you know some, start with the exercises, and come back when one of them bites.

The exercises run on SQLite, a small real database, in your browser. The SQL here works in the same way in PostgreSQL and MySQL.

## The situation: the notebook

A housing society has a library in a cupboard. Every loan goes into a notebook, one line for each:

| Member | Flat | Book | Author | Taken | Returned |
| --- | --- | --- | --- | --- | --- |
| Asha | A-12 | Malgudi Days | R. K. Narayan | 2 Jan | 10 Jan |
| Asha | A-12 | The Guide | R. K. Narayan | 10 Jan | |
| Dev | B-03 | Malgudi Days | R. K. Narayan | 12 Jan | |

:::think
Asha moves to flat C-07. What has to change in the notebook? And what if somebody buys a book that nobody has borrowed yet: where do you write it down?
:::

Asha's flat stands in every one of her lines. If you forget one, the notebook says two different things. And a new book has no place at all, because each line is a loan.

## Tables and keys: write each fact once

So we split the notebook. One table for each **kind of thing**: members, books, loans.

```text
members              books
id  name   flat      id  title          author
1   Asha   A-12      1   Malgudi Days   R. K. Narayan
2   Dev    B-03      2   The Guide      R. K. Narayan

loans
id  member_id  book_id  taken       returned
1   1          1        2027-01-02  2027-01-10
2   1          2        2027-01-10
```

- A **primary key** names one row, and no two rows have the same one. Here it is `id`.
- A **foreign key** points to a row in another table. `loans.member_id` holds the `id` of a member. The database can refuse a loan for a member who does not exist.

Asha's flat now stands in exactly one place. A new book gets a row in `books`, with or without loans.

This is the library that the exercises use. `ask` runs a query on it and gives you the rows.

```python
import sqlite3

LIBRARY = """
CREATE TABLE members (id INTEGER PRIMARY KEY, name TEXT NOT NULL, flat TEXT NOT NULL);
CREATE TABLE books (id INTEGER PRIMARY KEY, title TEXT NOT NULL, author TEXT NOT NULL);
CREATE TABLE loans (
    id INTEGER PRIMARY KEY,
    member_id INTEGER NOT NULL REFERENCES members(id),
    book_id INTEGER NOT NULL REFERENCES books(id),
    taken TEXT NOT NULL,
    returned TEXT              -- empty (NULL) while the book is out
);
INSERT INTO members VALUES (1, 'Asha', 'A-12'), (2, 'Dev', 'B-03'), (3, 'Isha', 'A-07'), (4, 'Kabir', 'B-11');
INSERT INTO books VALUES (1, 'Malgudi Days', 'R. K. Narayan'), (2, 'The Guide', 'R. K. Narayan'),
                         (3, 'Train to Pakistan', 'Khushwant Singh'), (4, 'Swami and Friends', 'R. K. Narayan');
INSERT INTO loans VALUES (1, 1, 1, '2027-01-02', '2027-01-10'), (2, 1, 2, '2027-01-10', NULL),
                         (3, 2, 1, '2027-01-12', NULL),         (4, 3, 3, '2027-01-05', '2027-01-20'),
                         (5, 1, 3, '2027-01-21', '2027-01-30');
"""

def ask(sql: str, more: str = "") -> list[tuple]:
    """Run a query on a fresh library. ``more`` can add rows first."""
    db = sqlite3.connect(":memory:")
    db.executescript(LIBRARY + more)
    return db.execute(sql).fetchall()

assert ask("SELECT name FROM members WHERE id = 1") == [("Asha",)]
```

## Shape 1: choose rows and columns

```sql
SELECT title, author
FROM books
WHERE author = 'R. K. Narayan'
ORDER BY title
LIMIT 2;
```

Read it as a sentence: **from** the books, keep the ones **where** the author is Narayan, show me title and author, sorted by title, and only the first two.

Without `ORDER BY` a database gives you the rows in any order it likes. If the order matters, ask for it.

## Shape 2: the empty box

A loan that is still open has no return date. That box is `NULL`, which means **unknown**. It is not 0, and not an empty text.

The trap: `returned = NULL` finds nothing. "Is this unknown value equal to that unknown value?" Nobody can say, so the answer is not true. You have to ask differently:

```python
assert ask("SELECT id FROM loans WHERE returned = NULL") == []
assert ask("SELECT id FROM loans WHERE returned IS NULL") == [(2,), (3,)]
```

:::exercise Books that are out
Write a query that returns the `id` and the `taken` date of every loan that is still open, the oldest loan first. Put the SQL between the quotes.
--- starter python
```python
query = """
SELECT id, taken
FROM loans
"""
```
--- examples
```python
def test_two_books_are_out():
    """Loans 2 and 3 are open, and loan 2 is older"""
    rows = ask(query)
    assert rows == [(2, "2027-01-10"), (3, "2027-01-12")], f"It returned {rows}"
```
--- tests
```python
def test_oldest_first():
    """A loan with a higher id and an earlier date comes first"""
    rows = ask(query, "INSERT INTO loans VALUES (6, 3, 4, '2026-12-01', NULL);")
    assert [r[0] for r in rows] == [6, 2, 3], f"It returned {rows}"

def test_everything_is_back():
    """Nothing is out, so there are no rows"""
    rows = ask(query, "UPDATE loans SET returned = '2027-02-01';")
    assert rows == [], f"It returned {rows}"
```
--- hint
You need a `WHERE` for the empty return date, and an `ORDER BY` for the order.
--- hint
`WHERE returned IS NULL`, and then `ORDER BY taken`.
--- answer
```python
query = """
SELECT id, taken
FROM loans
WHERE returned IS NULL
ORDER BY taken
"""
```
:::

## Shape 3: join, or put the notebook together again

The loans table says member 1 and book 2. A person wants names. A **join** puts rows side by side where the keys match:

```sql
SELECT members.name, books.title
FROM loans
JOIN members ON members.id = loans.member_id
JOIN books   ON books.id = loans.book_id
WHERE loans.returned IS NULL;
```

Imagine it row by row. Take loan 2. Its `member_id` is 1, so lay Asha's row next to it. Its `book_id` is 2, so lay The Guide next to that. Now you can pick columns from the long row.

:::think
Kabir has never borrowed anything. Is he in the result of `members JOIN loans`? Why, or why not?
:::

He is not. A plain join (its full name is **inner join**) keeps only pairs that match. For "all members, with their loans if they have any", use a **left join**. It keeps every row of the left table, and fills the right side with `NULL` when there is no match.

```python
everyone = ask("""
SELECT members.name, loans.id
FROM members
LEFT JOIN loans ON loans.member_id = members.id AND loans.returned IS NULL
ORDER BY members.id
""")
assert everyone == [("Asha", 2), ("Dev", 3), ("Isha", None), ("Kabir", None)]
```

That gives you a trick that interviews love: **to find what is missing, left join, and keep the rows where the right side is NULL.**

:::exercise Members who have never borrowed
Return the `name` of every member who has no loan at all, open or returned, sorted by name.
--- starter python
```python
query = """
SELECT members.name
FROM members
"""
```
--- examples
```python
def test_only_kabir():
    """Asha, Dev and Isha have loans"""
    rows = ask(query)
    assert rows == [("Kabir",)], f"It returned {rows}"
```
--- tests
```python
def test_a_new_member():
    """Bela joins today and comes before Kabir"""
    rows = ask(query, "INSERT INTO members VALUES (5, 'Bela', 'C-01');")
    assert rows == [("Bela",), ("Kabir",)], f"It returned {rows}"

def test_a_returned_loan_counts():
    """Kabir borrowed a book once and brought it back"""
    rows = ask(query, "INSERT INTO loans VALUES (6, 4, 4, '2027-01-01', '2027-01-02');")
    assert rows == [], f"It returned {rows}"
```
--- hint
Left join the loans to the members. What do the loan columns look like for Kabir?
--- hint
They are `NULL`. Keep exactly those rows: `WHERE loans.id IS NULL`.
--- answer
```python
query = """
SELECT members.name
FROM members
LEFT JOIN loans ON loans.member_id = members.id
WHERE loans.id IS NULL
ORDER BY members.name
"""
```
`WHERE NOT EXISTS (SELECT 1 FROM loans WHERE loans.member_id = members.id)` says the same thing, and many people find it easier to read.
:::

## Shape 4: groups

"How many loans has each member had?" Make a pile of loans for each member, and count each pile.

```sql
SELECT member_id, COUNT(*) AS loans
FROM loans
GROUP BY member_id;
```

One pile gives **one** row. So each column that you select must be the thing you grouped by, or something calculated over the pile: `COUNT`, `SUM`, `MIN`, `MAX` or `AVG`.

To keep only some piles, use `HAVING`. **`WHERE` filters rows before they go on a pile. `HAVING` filters the piles.**

| Order in which the database thinks | What happens |
| --- | --- |
| `FROM`, `JOIN` | put the rows together |
| `WHERE` | throw rows away |
| `GROUP BY` | make piles |
| `HAVING` | throw piles away |
| `SELECT` | choose and calculate columns |
| `ORDER BY`, `LIMIT` | sort, and cut |

This order explains a common surprise: `WHERE COUNT(*) > 1` is an error, because at that moment there are no piles yet.

:::exercise Popular books
Return the `title` and the number of loans for each book that was borrowed **at least twice**. The most borrowed comes first. When two are level, sort them by title.
--- starter python
```python
query = """
SELECT books.title, COUNT(*)
FROM books
JOIN loans ON loans.book_id = books.id
"""
```
--- examples
```python
def test_two_books_with_two_loans():
    """Malgudi Days and Train to Pakistan were borrowed twice each"""
    rows = ask(query)
    assert rows == [("Malgudi Days", 2), ("Train to Pakistan", 2)], f"It returned {rows}"
```
--- tests
```python
def test_the_most_borrowed_comes_first():
    """Train to Pakistan gets a third loan"""
    rows = ask(query, "INSERT INTO loans VALUES (6, 4, 3, '2027-02-01', NULL);")
    assert rows == [("Train to Pakistan", 3), ("Malgudi Days", 2)], f"It returned {rows}"

def test_two_copies_with_one_title():
    """Two different books share a title. Each has one loan, so neither is popular"""
    more = """INSERT INTO books VALUES (5, 'Poems', 'A'), (6, 'Poems', 'B');
              INSERT INTO loans VALUES (6, 1, 5, '2027-02-01', NULL), (7, 1, 6, '2027-02-01', NULL);"""
    rows = ask(query, more)
    assert "Poems" not in [r[0] for r in rows], f"It returned {rows}"
```
--- hint
Make one pile for each book. What makes a book unique: its title, or its id?
--- hint
`GROUP BY books.id`, then `HAVING COUNT(*) >= 2`, then `ORDER BY COUNT(*) DESC, books.title`.
--- answer
```python
query = """
SELECT books.title, COUNT(*)
FROM books
JOIN loans ON loans.book_id = books.id
GROUP BY books.id, books.title
HAVING COUNT(*) >= 2
ORDER BY COUNT(*) DESC, books.title
"""
```
Group by the key, not by a name. Two people or two books can share a name.
:::

## Shape 5: a question inside a question

"Who borrowed something most recently?" needs the newest date first, and then the rows with that date. A **subquery** in brackets answers the first part:

```python
latest = ask("""
SELECT members.name
FROM loans
JOIN members ON members.id = loans.member_id
WHERE loans.taken = (SELECT MAX(taken) FROM loans)
""")
assert latest == [("Asha",)]
```

The best known interview version is "the second highest salary". It is the highest among those that are **below** the highest.

:::exercise The second longest title
This is the second highest salary in disguise. Return the length of the second longest title. `LENGTH(title)` gives the length. Titles of the same length count once: with lengths 17, 17 and 12, the answer is 12.

Return one row with one number, or with `NULL` when there is no second length.
--- starter python
```python
query = """
SELECT MAX(LENGTH(title))
FROM books
"""
```
--- examples
```python
def test_the_library():
    """The lengths are 12, 9, 17 and 17, so the second longest is 12"""
    rows = ask(query)
    assert rows == [(12,)], f"It returned {rows}"
```
--- tests
```python
def test_a_longer_title_arrives():
    """A title with 27 letters moves 17 to second place"""
    rows = ask(query, "INSERT INTO books VALUES (5, 'The Vendor of Sweets, again', 'X');")
    assert rows == [(17,)], f"It returned {rows}"

def test_only_one_length():
    """Only one book is left, so there is no second length"""
    rows = ask(query, "DELETE FROM loans; DELETE FROM books WHERE id > 1;")
    assert rows == [(None,)], f"It returned {rows}"
```
--- hint
First find the longest. Then look for the longest among the titles that are shorter than that.
--- hint
Add `WHERE LENGTH(title) < (SELECT MAX(LENGTH(title)) FROM books)`.
--- answer
```python
query = """
SELECT MAX(LENGTH(title))
FROM books
WHERE LENGTH(title) < (SELECT MAX(LENGTH(title)) FROM books)
"""
```
`MAX` over no rows gives one row with `NULL`, which is exactly what the question wants. The version with `ORDER BY`, `LIMIT 1 OFFSET 1` returns no row at all in that case, and needs `DISTINCT` for the ties.
:::

## Normal forms, without the fear

You did this already when you split the notebook. The names are useful, because multiple-choice tests ask for them.

| Form | The rule in plain words | The notebook broke it when |
| --- | --- | --- |
| First (1NF) | One value in one box | a line said "Malgudi Days, The Guide" |
| Second (2NF) | No fact depends on only a **part** of the key | with the key (member, book), the author depended on the book alone |
| Third (3NF) | No fact depends on **another fact** that is not a key | the flat stood in each loan, and depended on the member |

A sentence to remember: each fact depends on **the key, the whole key, and nothing but the key**.

Sometimes people copy a fact on purpose, to save a join on a page that is read very often. That is **denormalising**. You pay for it with every change, because now there are two places to update.

## An index: the last pages of a book

Without help, `WHERE member_id = 3` reads the whole loans table, one row after the other: O(n), like looking for a parcel on an unsorted shelf. An **index** is a sorted copy of one column, with pointers to the rows. The database jumps to the right place in O(log n).

It is not free. Each insert and each update must also change the index, and it takes space. So you add one for the columns that you search and join by, and not for every column. A primary key has one already.

## Transactions: both, or neither

A member swaps two books: one is returned, and another is lent. If the power fails between these two changes, the notebook is wrong. A **transaction** ties them together: `BEGIN`, the two changes, `COMMIT`. If something goes wrong before that, `ROLLBACK` undoes it all.

The four promises have a name, **ACID**:

- **Atomic:** all of it or none of it.
- **Consistent:** the rules you declared, such as keys, still hold afterwards.
- **Isolated:** transactions that run at the same time do not see each other's half-finished work. How strict that is depends on a setting.
- **Durable:** once it says "committed", it survives a power cut.

:::qa
? What is the difference between DELETE, TRUNCATE and DROP?
`DELETE` removes the rows you choose, and it can have a `WHERE`. `TRUNCATE` empties the whole table quickly. `DROP` removes the table itself.
? What is the difference between UNION and UNION ALL?
Both put two results under each other. `UNION` also removes duplicates, which costs a sort or a hash. Use `UNION ALL` when there are none.
? When would I choose a NoSQL database?
When you always read by one key, the volume is very large, or the shape changes from record to record. You usually give up joins, and often some of the promises between records. "It is faster" is not a reason by itself.
? COUNT(*) or COUNT(column)?
`COUNT(*)` counts rows. `COUNT(returned)` counts only the rows where `returned` is not `NULL`. After a left join, that difference decides whether Kabir has 0 loans or 1.
? Can I use Python instead of SQL in the interview?
Only if they say so. Ask which database they have in mind, and mention it when you use something special to one of them.
:::

## Your toolbox

- One table for each kind of thing. A primary key names a row, and a foreign key points to one.
- `NULL` means unknown. Ask with `IS NULL`.
- Inner join: only the matches. Left join: everything on the left. Left join with `IS NULL`: what is missing.
- `WHERE` filters rows, `HAVING` filters groups. Group by the key.
- A subquery answers the first question first.
- An index makes reading fast and writing a little slower.
- A transaction is all or nothing.

## Interview notes

### The questions they ask

**Primary key, unique key or foreign key?** A primary key names the row, and is unique and never `NULL`. A unique key also forbids duplicates, and a table can have several. A foreign key points to a row in another table.

**Which joins are there?** Inner: only matches. Left: all rows of the left table, with `NULL` where nothing matches. Right: the mirror image. Full: both. Cross: every row with every row.

**WHERE or HAVING?** `WHERE` runs before the grouping and filters rows. `HAVING` runs after it and filters groups.

**What is normalisation, and when would you break it?** Storing each fact once, so that it cannot contradict itself. I would copy a fact when a very common read needs it and it changes rarely.

**What is an index, and why not one on every column?** A sorted structure, usually a B-tree, that finds rows in O(log n). Each one makes writes slower and takes space.

**What does ACID mean?** Atomic, consistent, isolated, durable. Give the example of moving money: take from one account and add to the other, both or neither.

**How would you find duplicates?** `GROUP BY` the columns that should be unique, and `HAVING COUNT(*) > 1`.

**The second highest salary?** The maximum of those below the maximum. Say what should happen when there is none, and when two people share the top one.

### How to work on a SQL question

1. Ask what one row of the result stands for: a member, a loan, or a day?
2. Say which tables you need and which keys connect them.
3. Ask about ties, about missing values, and about the order.
4. Write `FROM` and `JOIN` first, then `WHERE`, then `GROUP BY`, and `SELECT` last. That is how the database thinks, too.
5. Test it in your head with a member who has no loans.
