# Database rules

## Check the connection first
The other rules depend on it. Make one function that opens the connection, and test it.

| Engine | What silently does not work |
|---|---|
| SQLite | Foreign keys are off until `PRAGMA foreign_keys = ON`, on every connection, outside a transaction |
| SQLite | A number column accepts text unless the table is `STRICT` (3.37 or later); `VARCHAR(20)` limits nothing |
| SQLite | `INSERT OR REPLACE` deletes the old row first, and its children may go with it |
| MySQL | `CHECK` is accepted and ignored before 8.0.16; MyISAM tables ignore foreign keys and transactions |
| MySQL | `REFERENCES` written next to the column is accepted and ignored (seen on 8.4); write `FOREIGN KEY (...) REFERENCES ...` on its own line |
| MySQL | `Key` and `kEY` are the same value in a unique text column; give request keys a binary (`_bin`) collation |
| MySQL | Each table change is saved at once, so a change that stops halfway stays halfway |
| PostgreSQL | `timestamp` without time zone throws the offset away; use `timestamptz` |
| PostgreSQL, SQLite | A foreign key gets no index by itself |
| All three | `CHECK` passes on `NULL` (add `NOT NULL`), and a unique column accepts several `NULL`s |

Versions change: prove the ones you rely on with a test against the real engine.

## The tables
- **Money** is a whole number of the smallest unit, or an exact decimal type (not in SQLite). Never a floating number.
- **Moments** are stored in UTC and shown in local time. A birthday is a date, with no time. A future
  appointment is the exception: store its local time and the name of the time zone, because zone rules change.
- **Fixed lists** such as a status: a `CHECK` or a small table, with one place in the code that names the values.
- **History** (payments, invoices) is never removed because its parent was deleted. Refuse the delete, or mark the parent
  inactive.
- **Indexes** on what lists filter and join by. Every list has a limit and a fixed order.

## Writes
| Danger | Protection | Test, and how to see it fail |
|---|---|---|
| Half done | one transaction around all of it | make the last step fail; nothing may remain |
| Sent twice | a key stored with a unique constraint in the same transaction; on a repeat, return the first result. When both arrive at the same moment the constraint refuses the second: undo it, then return the first result, not an error. From your own form: made once, when the form opens. From outside (payment message, import): the sender's own event or row number, never a new one per delivery | send it twice, expect one row; send both at the same moment; also insert the duplicate directly and expect a refusal |
| Two at once, a counter | the write carries the condition, see below | two connections, both past the read before either writes. Give the wait a time limit, or a design that locks hangs the test |
| Two at once, a form | a `version` column in the `WHERE`; no row changed means "someone else changed this" | load twice, save twice; the second is refused |
| Charge or e-mail inside | save "pending" with its key, commit, make the call with that key, save the result. No answer is not a failure: ask the provider what happened, and retry only with the same key | cut the answer off after the call; the retry charges nothing |

```sql
UPDATE product SET stock = stock - :n WHERE id = :id AND stock >= :n;  -- no row changed: refuse
```

- A transaction alone does not stop two people overwriting each other. "Read, decide, write" is the mistake to look for.
- A function that is called inside a transaction does not commit. Its commit ends the whole transaction early, and what
  follows can stay half done.
- One-after-another tests pass with the broken version. Remove the protection once and watch the test fail; a test that
  never failed proves nothing.

## Changing tables that hold real data
Changes are numbered files in the repository. A file that already ran is never edited.

**One server, few rows, a pause is fine:** stop the app, back up, run the change on a copy, compare counts and totals, run
it for real, compare again, start. None of these is skipped.

**The app must keep running:**
1. Back up, and open one record from the restored copy.
2. Add the new column or table, optional. The old version keeps working.
3. Write to old and new. Copy old rows over in small batches that can be run again.
4. Compare, then read from the new.
5. List the rows that break the rule and ask the user what to do with them. Then add the strict constraint.
6. Remove the old in a later release.

Say the way back before starting. After something is removed or new data has come in, restoring the backup loses data; the
user must know that first. The backup tool of the database makes the copy, not a file copy of a running database.

SQLite often needs the table built again (create, copy, drop, rename): switch foreign keys off before the transaction, or
the drop can delete child rows. The drop also removes the table's indexes and triggers: write them down first and create
them again, unique ones included, and check views that use the table. Before the commit run `PRAGMA foreign_key_check`;
it raises no error, so any row it returns means roll back. Then switch foreign keys on again.
