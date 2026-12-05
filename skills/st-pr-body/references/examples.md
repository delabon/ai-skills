# Accepted PR bodies

Two bodies the team accepted as-is. Read them for density and tone: how much a Summary says, what earns a place under Key Facts, how Testing cites counts and commits, how the body admits what was not done.

## Example 1: new route, stacked on another PR

PR title: `ACC-648 Backend creates the customer portal's Rainforest payin config` (Flicent/backend_2.0#17312)

````markdown
## Summary

Adds `POST /v2.5/service/invoice/{id}/rainforest/payin-config`, which creates the Rainforest payin config for the customer portal's widget and stored-card payments ([ACC-648](https://linear.app/fieldpulse/issue/ACC-648)). The body of the web app's `RainforestController::getPayinConfig` moves close to verbatim into `InvoicePayinConfig::create()`, which both routes call. That body covers the ACH cap at the cash balance, card fee recovery's `merchant_billing` and metadata, Level 2/3, the payload checks and the call to Rainforest. The PR also deletes the apply dry run's `card_fee_split`, which nothing reads any more.

## Key Facts for Reviewers

- **Size:** production +341 -183 in 7 files · tests +688 -76 in 3 files (total +1,029 -259)
- **Stacked on #17076 (ACC-211); merge after it.** Until then GitHub's diff also shows that PR's commits; this PR's own range is `b6841241c5..3c93031387`. Portal half: Flicent/master_portal#4063.
- **The web app's route still behaves exactly as before.** `WebAppPayinConfigApiTest` compares its full Rainforest request body and raw response in eight cases. Seven passed before the move and pass unchanged after it; the eighth pins that a card config the client declined the fee for carries none.

## Changes

- Each refusal throws `PayinConfigRefused`, which carries the status the web app answered with, so the web app keeps its 200/400/404 answers. The service route answers refusals with 422 and a Rainforest failure with 502. The web app read a `currency` field and then overwrote it with `'USD'`; the service sets `'USD'` directly.
- The service route accepts only a customer origin. It finds the invoice the way `Apply` does: the acting customer's or a child customer's. Its docblock lists the statuses and the body.
- For the portal:
  - At a company with card fee recovery, an `ach` amount has the fee taken out before the cap, split as backend records a card charge of it: `CardFeeRecoveryQuote::setAmountSplit()` first, so a set amount's card price gives the set amount, then `CardFeeRecoveryAmount::splitCharged()`.
  - A card payment always carries the fee when the company recovers one, and `payment_source` is `customer_portal`.
  - Every call mints a new `{id}-invoice-{uuid}` key, because the widget asks again whenever the brand or type changes.
  - The moved paid-invoice and billing-contact checks now apply to the portal too.
- The dry run's `card_fee_split` had one reader, the portal's `rainforestBaseAmount()`, which the portal half deletes. Greps of `development` in both repos, webapp2 and the mobile app found no other reader.

## Testing

- `InvoiceRainforestPayinConfigApiTest` (19 cases, Rainforest faked) covers:
  - the card config's fee rate and metadata keys, and the `ach` fee removal and cap, with recovery on and off;
  - a bank transfer of a set amount's card price (103.98 at 4% for 99.99) drafted as the set amount, which dividing back would make 99.98;
  - a distinct key per call;
  - the 502, 422, 400 and 403 answers, and 404 for another customer's invoice (a parent may pay its child's).
- `InvoiceApplyApiTest` (180 tests) passes without its `card_fee_split` checks. `AchRemainderPaymentCardFeeRecoveryTest` passes 8/8 before and after the move.
- Sales module suite at `3c93031387`: 3,776 tests, no failures. php-cs-fixer is clean.
- A local full-stack differential (4 Rainforest cases, Rainforest faked) sends the same payin requests apart from the new key, the customer-rate metadata, the cap above the balance, a 1-cent split rounding, and a missing billing phone, now sent as `""` as the web app's route already sends it.
- Not done yet: the ticket's rehearsal on `shared_development` with Rainforest in test mode.

## Risks / Rollout

- None beyond the merge order above.
````

## Example 2: pure calculation route, deviations from the ticket

PR title: `ACC-649 Backend calculation route for master_portal's card fee recovery report figures` (Flicent/backend_2.0#17122)

````markdown
## Summary

Adds `POST /v2.5/service/calculate/cfr-report`, the stateless calculation master_portal's card fee recovery reports call for [ACC-649](https://linear.app/fieldpulse/issue/ACC-649/card-fee-recovery-report-figures-in-the-master-portal-come-from-a). From the stored values the reports read, it answers each invoice's bank-transfer (ACH) and card price, and each set of payments' amount after refunds. The formulas are the portal's (`BaseInvoice::calculateTotalCfrFeePaid()`, `BasePayment::netAmountAfterRefunds()` and the Invoice Payments screen's price columns), worked in exact `BigDecimal` and rounded half-up to the cent. The card price is the rounded ACH price plus backend's existing `CardFeeRecoveryAmount::surcharge()`, unchanged, which rounds the surcharge to the cent on its own.

## Key Facts for Reviewers

- **Size:** production +228 -5 in 4 files · tests +280 -0 in 2 files (total +508 -5)
- Reads and writes nothing. The reports span every company, so the route is mounted with `portalServiceApi:without-company`, outside the company-bound `/service` group: no company is bound and no actor is logged in.
- Every expected figure in `CfrReportFiguresTest` is worked by hand. The half-cent case (0.105) tells half-up from half-even.
- Pairs with master_portal https://github.com/Flicent/master_portal/pull/4005, which calls this route.

## Changes

- `CfrReportFigures` (new, pure). Card fee paid counts only for method `card`: fee less fee x refunds / amount, or the whole fee when there are no refunds or the amount is zero or less (the portal's `> 0` check). ACH price = `toMoney(total - card fees paid)`. Card price = ACH + `surcharge(ACH, percent / 100)`. Net amount = `toMoney` of each amount less its refunds, summed. Every value is read with `Money::cleanCurrency()`.
- `CfrReportCalculationController` (new, extends `Controller`): checks shape only, with one validator per entry, because a single wildcard validator over an export chunk of about 1000 entries took seconds. The docblock has the wire format. The route mounts `ConvertEmptyStringsToNull`, which `bootstrap/app.php` leaves out of the global stack, so an empty or blank string where a list belongs is refused with 422.
- `PortalServiceApiMiddleware`: comments only; the `WITHOUT_COMPANY` docblock covers calculations too.

Deviations from the ticket text:

- Number format isn't refused. Amounts must be strings or null, and they're read through `cleanCurrency()`, so null, empty and unreadable values count as 0, and a comma decimal such as `"130,00"` reads as 130.00.
- The card price is the rounded ACH price plus `surcharge()`, as the ticket specifies. The portal multiplied the unrounded ACH price by (1 + pct), so a zero or negative ACH price gives a card price equal to the ACH price.
- Unlike `CreateInternalAccountController`, the controller doesn't check the without-company marker: a route that lost its middleware would only expose a calculator that reads nothing. The API test's 401 pins the mount.

## Testing

- `CfrReportFiguresTest` (11 unit tests) covers partly refunded, non-card, zero-amount and negative-amount card payments, rounding only the final figure, a 3.3333% rate, a half cent, an ACH price of zero or less, null, empty and comma values, and a net amount with two refunds.
- `CfrReportCalculationApiTest` (14 tests): answers under the caller's keys, empty lists, 401 without the secret, 422 for eleven malformed shapes (null, empty and blank strings among them), and no `company-id` header needed.
- At `0be61c8e5f`: `CfrReportCalculationApiTest` (14 tests, 39 assertions), `CfrReportFiguresTest` (11) and the service-auth tests (60) pass; php-cs-fixer is clean on the changed files.
- At `de598cc31c`: those two, plus `PortalServiceApiMiddlewareTest`, `InternalAccountServiceEndpointTest` and `CardFeeRecoveryAmountTest`, pass (67 tests, 190 assertions). The one PHPUnit deprecation is the known `phpunit.xml` warning. php-cs-fixer is clean. The full suite was not run.

## Risks / Rollout

- No caller until master_portal #4005 ships with it.
- QA should expect cent-level differences, because exact half-up rounding replaces floating point.
- The `shared_development` copy is #17261. The route, controller and service depend only on `PortalServiceApiMiddleware::WITHOUT_COMPANY`, `CardFeeRecoveryAmount` and `Money`, which are identical there.
````

## What the two have in common

- The first sentence of Summary names the route or class and links the ticket.
- Key Facts starts with the measured size line, then only facts that change how to review: merge order, companion PRs, an unchanged-behaviour guarantee with the test that pins it, "reads and writes nothing".
- Changes bullets name `app/.../File.php::method()` (repo path) and give the reason, with sub-bullets for the rules inside one change.
- Deviations from the ticket text are listed, each with what the ticket said and why the PR differs.
- Testing cites test classes with counts, the commit a run happened at, the linter, and what was not run.
- Risks / Rollout says what a reviewer or QA should expect to differ, or "None beyond the merge order above."
