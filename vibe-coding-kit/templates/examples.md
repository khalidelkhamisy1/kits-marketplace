# Before and after

## A vague request
**Before:** "Add export." The agent builds a page with formats, filters and a scheduler.
**After:** "Three readings: a CSV button for the current list (small), a background job for everything (medium), an API for
other systems (large). Which one?" The user picks the button.

## A fix with no fault
**Before:** "Fix the invoices page." The agent rewrites it.
**After:** "Fault: an invoice with no customer shows an empty page; it should show 'no customer'." A test shows it, then
four lines change.

## A security line
**Before:** `Security: make it secure`
**After:**
```
**Security:** a signed-in user is refused another user's invoice, for reading, changing and deleting
**Security test:** user B asks for user A's invoice id and gets a refusal; user A's invoice is unchanged
**Owner check:** sign in with the second test account, open the first account's invoice link, expect "not found"
```

## Good patterns too early
**Before:** one discount rule arrives as an interface, a factory and a settings file.
**After:** one function. The second rule, when it comes, decides the shape.

## Too simple
**Before:** the server's owner check is removed "because the button is hidden anyway".
**After:** it stays. Hidden buttons stop nobody; the check is part of the request.

## Reporting
**Before:** "All tests pass and the app is secure."
**After:** "`npm test`: 42 passed. Scan gate: secrets clean, code clean, known holes DID NOT RUN (scanner missing). Not ready."
