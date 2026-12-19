# Methods notes

Plain-English notes on each method or concept, added the first time it is used in the project. Each entry covers what it is, why it is used here, its key assumptions, and its limitations.

---

## Forward points and outright forwards (Stage 0, notebook 01)

**What it is.** An FX forward fixes today the exchange rate for a future date. Dealers usually do not quote the forward price itself (the *outright*). They quote the difference from spot in **forward points**. The outright is

$$F = S + \frac{\text{points}}{\text{scale}},$$

where both $F$ and $S$ are in the pair's market quote direction, and *scale* is the pair's pip convention. For example, EURUSD points are in units of 0.0001 (scale 10000), USDJPY points in units of 0.01 (scale 100), and some NDFs such as USDKRW are quoted in units of the currency itself (scale 1).

**Why it is used here.** Carry is measured from the forward discount, $c_t = \log S_t - \log F_t$ (with $S$ and $F$ in USD per foreign), and monthly returns are $\log S_{t+1} - \log F_t$. Both need the outright forward. A wrong scale makes carry wrong by a factor of 10 or more.

**How the scale was set.** For each currency, each candidate scale {1, 10, 100, 1000, 10000} was tried. The scale whose implied annualized differential ($c_t \times 12/m$ for an $m$-month forward) best matched approximate policy-rate differentials at four pre-evaluation dates was chosen. It was then confirmed with covered interest parity, with consistency across tenors, and with stability over time.

**Assumptions and limitations.**
- The annualization $c_t \times 12/m$ ignores day counts and compounding. That is fine for checking orders of magnitude, but it is not exact.
- The scale is assumed constant over time. This was verified for 2007-2021 and must be rechecked on the evaluation period in Stage 7.

---

## Covered interest parity (CIP) and CIP deviations (Stage 0, notebook 01)

**What it is.** Without arbitrage frictions, a forward must price the interest-rate difference between the two currencies. Borrowing USD, converting to foreign currency, investing at the foreign rate and converting back at the forward rate should earn exactly the USD rate. In log terms:

$$\log S_t - \log F_t \approx (i^{\text{foreign}}_t - i^{\text{USD}}_t) \times \frac{m}{12}.$$

A **CIP deviation** (the *cross-currency basis*) is the gap between the forward-implied differential and the observed interest-rate differential.

**Why it is used here.** It gives an independent check of the forward-point scale. A scale error produces a gap of an order of magnitude; a genuine CIP deviation produces a gap of basis points to a few percentage points.

**Assumptions and limitations.**
- **Choice of USD rate.** USD LIBOR at the matching tenor is used as the USD rate. It is the unsecured interbank rate, comparable to the local IBORs. T-bills yield less because of their safety and liquidity premium, so using them would create a spurious gap.
- **Size of deviations.** Since 2008, CIP deviations of 10 to 50 bp are normal in G10 currencies, because banks face balance-sheet costs that limit arbitrage. In NDF markets (BRL, INR, KRW and others), offshore forwards cannot be arbitraged against onshore rates, so deviations of several hundred bp occur.
- **Rate cessation.** LIBOR stops in 2021-2024, so later CIP checks need OIS or SOFR-based rates.
- **Limited use.** Forwards remain the carry source because they are what is traded. CIP is used only as a check.

---

## Deliverable forwards versus non-deliverable forwards (NDFs) (Stage 0, notebook 01)

**What it is.**
- A **deliverable forward** settles by exchanging the two currencies at maturity.
- A **non-deliverable forward (NDF)** settles only the difference between the contracted forward rate and the fixing rate, paid in USD.

NDFs exist for currencies with capital controls or restrictions on offshore use (here BRL, CLP, COP, IDR, INR, KRW, PEN, PHP). They let offshore investors take currency exposure without holding the currency.

**Why it matters here.**
- **Returns.** The economic return of a long NDF position is the same formula as for a deliverable forward: $\log S_{t+1} - \log F_t$, where $S_{t+1}$ is the fixing.
- **Carry.** NDF-implied interest rates are **offshore** rates, and they can differ a lot from onshore money-market rates. For example, KRW NDF-implied yields fell about 12 pp below onshore rates in November 2008. The carry signal from an NDF is therefore the carry an offshore investor actually earns, not the onshore rate differential.

**Limitations.**
- NDF markets can dislocate in stress: wider spreads, gaps, and implied rates disconnected from policy rates.
- Ticker codes do not always reveal whether a quote is onshore or offshore. KWO and IHO in this dataset use non-standard prefixes.

---

## Quote inversion and the bid/ask swap (Stage 0, notebook 01)

**What it is.** Most pairs are quoted as foreign currency per USD (for example 86.74 JPY per USD). This project uses USD per foreign throughout, so these quotes are inverted. Inverting a two-sided quote **swaps bid and ask**. The bid for JPY in USD (what a dealer pays in USD for 1 JPY) corresponds to the dealer selling USD for JPY at the JPY-per-USD *ask*:

$$\text{bid}^{\$/\text{fc}} = \frac{1}{\text{ask}^{\text{fc}/\$}}, \qquad \text{ask}^{\$/\text{fc}} = \frac{1}{\text{bid}^{\text{fc}/\$}}, \qquad \text{mid}^{\$/\text{fc}} = \frac{1}{\text{mid}^{\text{fc}/\$}}.$$

Outright forward bid and ask are built in the original quote direction first (spot bid + points bid / scale, and spot ask + points ask / scale), and only then inverted.

**Why it is used here.** Transaction costs (Stage 2) depend on the correct bid and ask. Without the swap, bid would exceed ask for every inverted currency.

**Limitations.**
- The inverted mid, $1/\text{mid}$, is not exactly the average of the inverted bid and ask. The difference is negligible at these spread sizes.
- 0.05% of source quotes have bid > ask (crossed). Their bid and ask are set to missing and flagged.

---

## Risk reversals, butterflies, delta conventions and sign alignment (Stage 0, notebook 01)

**What they are.**
- **ATM vol:** implied volatility of an at-the-money option, in vol points (10.5 = 10.5% annualized).
- **25-delta risk reversal (RR):** implied vol of the 25-delta call minus the 25-delta put **on the base currency** of the quoted pair. A positive RR means calls on the base currency cost more than puts, so the market pays more to protect against base-currency appreciation.
- **25-delta butterfly (BF):** the average vol of the 25-delta call and put minus ATM vol. It measures the curvature of the smile, i.e. the price of tail protection in both directions.
- **10-delta versions:** the same quantities further out in the tails.

**Sign alignment.** This project wants one direction for every currency: higher = more expensive protection against **depreciation of the foreign currency against USD**.
- **XXXUSD pairs** (AUDUSD, EURUSD, GBPUSD, NZDUSD): the foreign currency is the base. Protection against its fall is a base put, which is expensive when RR is negative. So aligned RR = −RR.
- **USDXXX pairs** (all others): USD is the base. A USD call is a put on the foreign currency, which is expensive when RR is positive. So aligned RR = +RR.

The alignment was verified on risk-off episodes. In October 2008 and March 2020 the aligned RR rose for AUD, NZD and EM currencies and fell for JPY, whose risk-off move is an appreciation.

**Delta conventions (limitation).** The "25-delta" strike depends on the delta definition:
- spot delta or forward delta;
- premium-adjusted or not (premium-adjusted is used when the premium is paid in the base currency, for example USDJPY).

Bloomberg uses different defaults for different pairs and tenors, and the data do not record which one applies. This hardly matters for changes over time within a currency. It can shift levels slightly when currencies are compared with each other.

---

## Publication lags and look-ahead bias (Stage 0, notebook 01)

**What it is.** A value can only be used in a signal once it was publicly known. Low-frequency macro data are stamped with their **reference period** (for example, June CPI is stamped 2008-06-30), but they are released weeks later (June CPI was published in mid-July). Using the stamp date would let the signal see the future. This is **look-ahead bias**, and it inflates backtest performance.

**How it is handled here.**
- **CPI and M2** for month $m$ are first used at the month-end of $m+1$.
- **GDP** for a quarter is first used two month-ends after the quarter-end.
- **Fed funds effective and SOFR** for day $t$ are published on the morning of $t+1$, so they are stored lagged by one day.
- **`macro_monthly`** keeps a `_ref_period` column next to each lagged series, so the lag can be audited.
- **Month-end fallbacks** only step **backward** in time, so they cannot introduce look-ahead.

**Assumptions and limitations.**
- The lags are conservative fixed rules, not exact historical release dates.
- GDP is the latest vintage and includes later revisions that were not known in real time. A real-time GDP signal would need vintage data (for example ALFRED).
- Daily US market series are assumed to close at or before the 5 pm ET FX close, so same-day use is assumed safe. This is stated as an assumption.

---

## Stale-value screen (Stage 0, notebook 01)

**What it is.** A count of runs of $\ge 5$ consecutive identical closing values in a daily series.

**Why it is used here.** In a liquid market, prices change almost every day. Long runs of identical values mean the source stopped updating (a stale quote) or the market is pegged or managed. Stale prices understate volatility, delay signals and can create fake returns when the price finally updates.

**Limitations.**
- A run can be genuine: under a peg, a coarse quoting grid or a holiday cluster.
- The screen is a flag, not a correction. In Stage 0 nothing is modified based on it.
