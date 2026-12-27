---
name: code-generator
description: Chooses how to produce many pieces of code that look alike - write them, use one shared piece that reads a table, or write a small program that generates them. Use when the same shape of screen, form, page, test or file is about to be written for the fourth time, when copies of the same code have drifted apart, or when the user asks for a code generator or for many similar files. Not for one-off code, for pieces that behave differently, or for starting a new project from a template.
---

# Many pieces that look alike

Written one by one, copies drift: a fault is fixed in one and stays in the others. A generator writes them all from one pattern
and one table, the way one letter and a guest list make 200 invitations. A fault in the letter is then in all 200, so the
letter is what gets corrected, never envelope 57.

## Pick the first that fits
1. **Two or three copies:** write them.
2. **Same shape, different data:** one shared screen or function that reads a table. There are no copies, so nothing can
   drift. This is the usual answer.
3. **Code that must match something outside**, such as the tables of a database or another company's service: the established
   generator for it. A new package is named to the user first.
4. **Separate files are really needed**, because the platform wants one file each or cannot read a table while running: your
   own small generator. Tell the user the reason in one line.

Pieces that differ in behaviour are not the same shape. Share the common part and write the rest. When the table starts
to need columns for exceptions, add no more: write those pieces by hand and leave them out of the table.

The order is engineering judgement. Do not promise the user a saving in cost or time: a small generator can cost more to get
right than the copies would. The number of lines produced says nothing about value; more lines are more to keep.

## Rules for your own generator
1. **One finished piece first.** Write it by hand, test it, and let the user try it on screen. Then make it the pattern.
2. **The user reads the table.** It is the part they can check. A missing or impossible value stops the generator with the row's name.
3. **Its output has its own folder**, holding nothing written by hand, and each file starts with "Generated from <table> by
   <generator>. Do not edit." where the format allows a comment.
4. **Correct the pattern or the table, never the output.** Commit all three together.
5. **Generated code calls a business rule; it never contains one.** Otherwise one rule gets 200 homes (see the back-end map).
6. **Same input, same output.** No dates, no random order.
7. **Say how many files it will write before it writes them.** Delete nothing outside its own folder.

## The test that keeps it true
Put it in the project's own tests, so that it runs with them:
- Generate into a temporary folder, never over the real one. Compare the list of files and their content with the committed
  ones, treating line endings as equal. Any difference fails: someone edited the output, or changed the table without generating.
- As many pieces as rows, and no name twice.
- One row with quotes, a very long text and letters of another alphabet.
- One check that does not come from the table, in the user's words, such as "the menu has 24 items and tea costs 15". A test
  generated from the same table repeats its mistakes.

The test runs the generator, which is code an agent wrote. The command guard does not look inside it, so read the generator in
the review like any other code: what it reads, where it writes, and that it does not call the network.
