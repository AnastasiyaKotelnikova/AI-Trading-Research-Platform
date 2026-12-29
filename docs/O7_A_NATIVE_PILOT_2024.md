# O7-A | Limited Alpaca pilot for 2024

Windows acceptance recorded 2026-12-29 at b0a8d1f734942c73325f0b4c503203409684c962. This supersedes the
earlier paused pilot status, including historical Desk text.

## Scope and outcome

The owner authorized four symbols, isolated evidence, USD 0 and up to
20 requests. Two GETs captured 2024 bars and corporate actions. A single
approved January 2025 SPY cash dividend GET brought the total to 3/20.
That exception is consumed. Preserve both captures without another request.

Each of AAPL, MSFT, NVDA and SPY had 252 daily bars. The original replay
passed integrity checks and retained REVIEW_REQUIRED. SPY had three 2024
ex-dates plus a 2023-12-15 dividend paid 2024-01-31. The supplemental
review excluded that carry-in from the 2024 calculation and included
the 2024-12-20 dividend paid 2025-01-31. Only the SPY diagnostic series
changed. The resulting sample has four cash dividends per symbol and
one NVDA 10-for-1 split. The SPY boundary check passed.

## Local evidence

Original capture SHA256 `ce4b4390a52976db5f98f0e125e2245d167ceeb7f977eace312478bab326e97b`

Combined capture SHA256 `07b4fda5226897b8ede7e0e5cc8789800e6131bc9415499386e6076c418eaba5`

These digests cover capture components. The recorder checks selected
receipt fields separately. Credentials, prices and response bodies stay
outside Git. The Windows run supplies the integration result.

## Remaining work

Review action completeness, adjustment provenance and point-in-time
availability. Independent timing, listing and sector evidence, independence
and data contracts remain open. The pilot cannot fill the Option B gaps.
Preserve the O6 freeze, holdouts and model_v33. V1 remains quarantined.
O11 remains blocked. No ranking, training, promotion, observation,
scheduling or trading. No strategy performance claim.
