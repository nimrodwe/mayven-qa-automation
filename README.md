# Mayven practice store – QA automation

Automated release checks for the Mayven practice store, built with **Playwright + pytest (Python)** in a Page Object Model.
The store (`site/practice-store.html`) is a single HTML file that the tests open directly, so nobody needs to host anything.

The automation plan – which 6 store rules are tested, why, in what order and when each runs – is in
[`docs/automation-plan.pdf`](docs/automation-plan.pdf) (Hebrew).

**Latest CI run:** [Allure report](https://nimrodwe.github.io/mayven-qa-automation/) ·
[all runs on GitHub Actions](https://github.com/nimrodwe/mayven-qa-automation/actions/workflows/tests.yml)

## Run it

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
playwright install chromium

pytest -m code_change  # what runs on every push / pull request
pytest                 # everything
pytest --headed --slowmo 800   # watch the browser, slowed down
```

Report (needs the [Allure CLI](https://allurereport.org/docs/install/)):

```powershell
allure serve allure-results
```

Run in Docker (no Python or browsers needed on the machine, only Docker):

```powershell
docker build -t mayven-qa .
docker run --rm -v "${PWD}/allure-results:/app/allure-results" mayven-qa            # everything
docker run --rm -v "${PWD}/allure-results:/app/allure-results" mayven-qa -m code_change   # what runs on every push / pull request
```

CI: [`.github/workflows/tests.yml`](.github/workflows/tests.yml) builds the same image and runs each test when the automation plan says,
by its pytest marker:

| When | Marker | Tests |
|------|--------|-------|
| Every push to `main` and every pull request | `code_change` | purchase, pickup, coupon, terms |
| Every day (04:00 UTC) | `daily` | split payments, customer details |
| Before a release – Actions → tests → Run workflow → `release` | `release` | purchase, pickup, split payments, coupon |
| Sale day or before a campaign – Run workflow → `sale_day` | `sale_day` | purchase, pickup, coupon |
| Anything else – Run workflow → `all` | – | every test |

A manual run can also take a store address (`base_url`), e.g. a staging site.
After every run on `main` the Allure report is published to
**[nimrodwe.github.io/mayven-qa-automation](https://nimrodwe.github.io/mayven-qa-automation/)** – it shows the latest run,
a trend of earlier runs, and a link back to the run on GitHub Actions (Overview → Executors).
The raw results (with screenshots and traces of failures) are also kept as the `allure-results` artifact of each run.
Pull requests run the tests but do not replace the published report.
The run is red while the store has the bugs listed below.

Run against a hosted environment instead of the local file:

```powershell
$env:BASE_URL = "https://staging.example.com/"; pytest
```

## What is tested

Tests run in priority order (set in `pytest.ini`): purchase and money first, then promotions, then form validation.
`pytest -m <marker>` runs one group from the table above.

| File | Test | Store rules | What it checks |
|------|------|-----------|----------------|
| `test_checkout.py` | `test_purchase` | 3, 6, 10, 17 | Buy end to end: the first product on sale and the first set (read from the shop page), and plain products at ₪198 / ₪199 (created on the admin page, either side of free shipping). The card price and shipping are what the cart, checkout and confirmation charge |
| `test_checkout.py` | `test_split_payment` | 10, 15 | 2 morning sets from the shop (₪398 by the card, over ₪300) paid in each option of the dropdown, 1 to 6 payments: 6 options are offered, the payments add up to the amount, and the checkout and confirmation charge 2 x the card price |
| `test_checkout.py` | `test_pickup` | 14 | Pickup from a pickup point at ₪198 (₪15) and ₪199 (free): the pickup price and total at checkout, and the amount paid on the confirmation page |
| `test_promotions.py` | `test_coupon` | 7 | The first plain product (serum ₪149) with the coupon typed as `WELCOME10` and as `welcome10` gets 10% off; the first product on sale and the first set (code typed `welcome10`) get no coupon discount. Checked in the cart and at checkout (all products read from the shop page) |
| `test_validation.py` | `test_no_terms` | 16 | A purchase with valid details but without accepting the terms is blocked, with a message next to the checkbox |
| `test_validation.py` | `test_invalid_details` | 12, 13 | Missing / invalid details show an error next to the field and block the order |

## Sample run

`pytest` on the local store, 1/2/2027 – **25 cases: 11 passed, 14 failed**, every failure a real store bug:

```text
tests/test_checkout.py::test_purchase[product on sale] FAILED
tests/test_checkout.py::test_purchase[product set] FAILED
tests/test_checkout.py::test_purchase[plain product at 198] FAILED
tests/test_checkout.py::test_purchase[plain product at 199] PASSED
tests/test_checkout.py::test_split_payment[2 sets, 1 payment] FAILED
  ... 2 to 6 payments: FAILED (the same set price bug)
tests/test_checkout.py::test_pickup[order of 198] PASSED
tests/test_checkout.py::test_pickup[order of 199] FAILED
tests/test_promotions.py::test_coupon[plain product, code typed WELCOME10] FAILED
tests/test_promotions.py::test_coupon[plain product, code typed welcome10] PASSED
tests/test_promotions.py::test_coupon[product on sale, code typed welcome10] FAILED
tests/test_promotions.py::test_coupon[set, code typed welcome10] FAILED
tests/test_validation.py::test_no_terms PASSED
tests/test_validation.py::test_invalid_details[...] 7 PASSED
tests/test_validation.py::test_invalid_details[phone has 9 digits, not 10] FAILED
==================== 14 failed, 11 passed in 29.78s ====================
```

Each failed check is one sentence – what is wrong, the amount shown, the right amount, and the rule:

```text
test_pickup[order of 199]
  Pickup price: ₪15 instead of ₪0 – pickup costs ₪15, and is free from ₪199
  Checkout total: ₪214 instead of ₪199 – it should be the price ₪199 + pickup ₪0
  Amount paid: ₪214 instead of ₪199 – it should be the price ₪199 + pickup ₪0
```

Allure report – the overview, and a failed test with its checks and steps
(every failed check is a red step with a screenshot of the page at that moment; every test also attaches its final screen, and a failed test its Playwright trace):

![Allure overview](docs/allure-overview.png)

![Failed test in Allure](docs/allure-failed-test.png)

## Bugs found

| Test | Expected | Actual |
|------|----------|--------|
| Happy flow (hair mask ₪96) | Checkout: ₪96 + ₪29 shipping = ₪125 (= cart) | Total ₪126 – checkout adds ₪29.90 shipping but shows ₪29 |
| Purchase at ₪198 (just below free shipping) | Cart and checkout ₪227 | Checkout and amount paid ₪228 – same ₪29.90 shipping bug; ₪199 is correct |
| Happy flow (morning set, card ₪199) | Cart ₪199 | Cart ₪208 – the same bug fails all 6 split payment cases: 2 sets charge ₪416 instead of ₪398 |
| Pickup at ₪199 (rule 14: free from ₪199) | Pickup free, total ₪199 | Pickup ₪15, total and amount paid ₪214 |
| Phone has 9 digits | Order blocked | Order accepted |
| Coupon typed as WELCOME10 (rule 7: any letter case) | 10% off the serum: ₪14.90 | Coupon rejected, no discount – the store accepts only lowercase `welcome10` |
| Coupon on the hair mask on sale (rule 7: no coupon on sale products) | No discount | ₪9.60 off (10% of ₪96) |
| Coupon on the morning set (rule 7: no coupon on sets) | No discount, ₪199 | ₪20.80 off (10% of the wrong ₪208 cart price), ₪187 charged |

## Project layout

```
site/practice-store.html   the store under test
Dockerfile                 Playwright image that runs the suite
.github/workflows/         GitHub Actions: build the image and run the suite
pages/                     one class per screen: locators + actions, no assertions
  base_page.py             shared helpers (reading ₪ prices)
  admin_page.py            practice admin: create a product with an exact price
  shop_page.py             product grid
  cart_drawer.py           cart: lines, coupon, totals
  checkout_page.py         checkout form, shipping, total
  thank_you_page.py        order confirmation
tests/                     one file per feature, assertions live here
  conftest.py              setup/teardown: reads data/test_data.json, runs each data-driven test once
                           per case, opens the store file, clean browser per test,
                           Allure screenshot at each failed check and after each test + Playwright trace on failure
  test_checkout.py         purchase flow (incl. the free-shipping boundary), payments, pickup
  test_promotions.py       WELCOME10 coupon purchase
  test_validation.py       purchase without accepting the terms, checkout form validation
data/test_data.json        every input: customer, products, test cases, store rule values
docs/                      the automation plan (PDF) and the Allure screenshots used in this README
pytest.ini                 run order, when-it-runs markers (code_change / daily / release / sale_day), Allure folder
```

## Design choices

- **No hard-coded data in tests:** every input lives in `data/test_data.json` – the customer, product names,
  the store rule values (₪29 shipping, free from ₪199, 10% coupon, 3 / 6 payments) and each test's cases.
  Expected amounts are worked out from those rule values. To add a case, add a row to the JSON; no code change.
- **Data-driven tests:** each list under `"test_cases"` in the JSON feeds `@pytest.mark.parametrize` on its test
  (`purchase`, `split_payment`, `pickup`, `coupon`, `bad_input`); the test runs once per row, named by its `"case"` text.
- **Clean start:** every test gets a new browser context, so the cart and localStorage are always empty.
- **Stable locators:** accessible roles, names, placeholders and element ids first; a short CSS class or data attribute
  only where the store offers nothing else (cart lines, the sale tag, the + button). All locators sit in each page's `__init__`,
  so a redesign is fixed in one place.
- **No sleeps:** Playwright's auto-waiting and `expect` retries only.
- **Soft checks:** every check in a test runs even after one fails ([pytest-check](https://pypi.org/project/pytest-check/)), so one run lists all the wrong numbers,
  each as one plain sentence with the rule it breaks. Gates (product in the shop, checkout open, order placed) are hard stops.
- **Readable reports:** page methods are Allure steps and every test title says what the test does, and the README table maps each test to its store rules.
