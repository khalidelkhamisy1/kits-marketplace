<!-- TEMPLATE: save as {{BACKEND_MAP_PATH}}. Names in backticks must exist in the code; map_check.py looks for them.
Replace the example rows. Not built yet: write (planned) after the rule or action. No cell stays empty: "none, because ...". Who may do each action stays in the access matrix. -->
# Back-end map: {{PROJECT_NAME}}

## Records
| Record | What it is | Copies on purpose | When its parent is deleted |
|---|---|---|---|
| Order | one purchase by one customer | price at the time of sale | the customer cannot be deleted, only made inactive |

## Rules
Home = the one function or named constraint that decides. Test = the test that fails when the rule is broken.

| Rule | Home | Test |
|---|---|---|
| Stock never goes below zero | `take_stock` | `test_two_buyers_one_item` |
| A payment is recorded once | `payment_request_key_unique` | `test_payment_sent_twice` |

## Actions
Every action that changes data, with every way in.

| Action | Home | Ways in | Succeeds together | Sent twice | Two at once | Test |
|---|---|---|---|---|---|---|
| Place an order | `place_order` | screen, import script | order, lines, stock | same request key, same order | stock check inside the write | `test_order_all_or_nothing` |
