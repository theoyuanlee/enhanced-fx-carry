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

---

## Onshore versus offshore currency markets (Stage 0 Revision 1, notebook 01)

**What it is.** For a freely convertible currency there is one market: anyone, resident or not, can buy, sell, borrow and lend it, so spot and forward prices are the same everywhere. Under capital controls the currency can trade in two separated markets:
- **Onshore:** inside the country, open to residents and to non-residents only within the rules. Onshore **deliverable forwards** exchange the two currencies at maturity and are priced off onshore interest rates.
- **Offshore NDFs:** non-deliverable forwards traded outside the country. They settle in USD against an **onshore fixing** (for example the BRL PTAX or the KRW market average rate). The payoff follows the onshore spot rate, but the forward price is set by offshore supply and demand, so the NDF-implied interest rate can be far from the onshore rate.
- **Offshore deliverable markets:** a separate, deliverable version of the currency traded offshore, such as **CNH** (offshore renminbi in Hong Kong) versus onshore **CNY**. CNH spot and CNH forwards belong to the same offshore market, so they are consistent with each other, even though CNH and CNY can trade at different prices.
- **Two-tier exchange rates:** two spot rates for the same currency, for example when a central bank restricts the onshore rate available to non-residents. Thailand in 2006-2008 had separate onshore and offshore baht prices in effect, because the 30% unremunerated reserve requirement and the limits on baht lending to non-residents blocked arbitrage.

**Why it matters here.** The carry signal $\log S - \log F$ is only meaningful if spot and forward come from the same market, or from markets linked by settlement (an NDF settles on the onshore fixing, so NDF forward with onshore spot is consistent). If an offshore forward is paired with an onshore spot from a separate market, the "carry" partly measures the onshore/offshore price gap rather than an interest-rate differential an investor can earn. That is why THB is excluded before its start date (decision D0.11) and why the CIP gap screen (D0.12) classifies episodes into inconsistent (A), segmented but consistent (B) and stress (C).

**How it is measured.** The forward-implied rate is compared with an **onshore** rate. THBFIX is computed from onshore USD/THB swaps, so (THB forward-implied rate) minus (THBFIX minus USD LIBOR) isolates the onshore/offshore separation. As a test of CIP this comparison would be circular, since both sides are FX-implied, but as a test of separation it is exactly the right one.

**Limitations.**
- Bloomberg tickers do not always say whether a quote is onshore or offshore (here: the THB spot ticker, KWO, IHO and the PHP family). A Bloomberg DES check would settle it.
- A gap can also come from credit or liquidity premia in the local rate, not only from market separation.

---

## Time-series CIP gap screen (Stage 0 Revision 1, notebook 01)

**What it is.** For each currency with a local short rate, the daily CIP gap is the forward-implied differential minus the observed differential (local rate minus USD LIBOR at the same tenor), in pp. The screen takes the median gap within each month ($\bar g_m$), subtracts the currency's own pre-evaluation median of these monthly gaps ($d_m = \bar g_m - \operatorname{median}(\bar g_m)$), and flags **episodes**: 3 or more consecutive months with $|d_m| > 1.5$ pp at 3M.

**Why it is used here.** Stage 0 reported one median gap per currency over 2007-2021. **A full-sample median can hide an episode**: a median ignores the largest half of the observations, so a gap of several pp lasting one or two years out of fourteen barely moves it. THB is the example: its 3M gap was several pp through 2007 and early 2008, yet its full-sample median absolute gap is only 0.48 pp. Looking month by month makes such episodes visible. Subtracting the currency's own median removes permanent offsets (an NDF discount, a local rate that is only a proxy), so the screen flags changes, not levels.

**Key assumptions.**
- The local rate is a fair proxy for the onshore money-market rate at that tenor. For some currencies it is a policy rate, a deposit rate or an FX-implied fixing; a gap can then reflect the proxy.
- The thresholds (1.5 pp, 3 months) are fixed in advance (D0.12) and are not tuned to the results.

**Limitations.**
- It is a data-quality and market-structure screen, not a test. It uses no returns.
- It needs a 3M local rate. Currencies with only a 1M rate (IDR, MXN) are reported for information only, and currencies without a local rate (SGD) are not screened.
- Classifying an episode (inconsistent, segmented, stress) is a judgment based on known events; it is a proposal for Theo, and the screen changes no universe by itself.

---

## Ex post data-quality exclusions (Stage 0 Revision 2, notebook 01)

**What it is.** Removing a currency for a stretch of months because its data in that stretch cannot represent a real trade, decided after the data have been looked at. Here: THB is excluded until 2009-07-31 because its offshore forward and its onshore spot and money-market rates came from separated markets (decision D0.11), and any approved class-A episode of the CIP gap screen is excluded in the same way (D0.12).

**Why it is acceptable when the criterion is data quality.**
- The criterion is a **data-quality measure**, the CIP gap between the forward-implied rate and the local money-market rate. It is never a return, a Sharpe ratio or anything else that measures how well a strategy did. An exclusion therefore cannot be chosen to make a strategy look better, at least not directly.
- The carry literature does the same. Lustig, Roussanov and Verdelhan (2011, *Review of Financial Studies*) drop currency-periods with large CIP deviations, for example Malaysia after the 1998 capital controls, because the forward rates there were not prices at which an investor could trade.
- The guiding principle of this project (decision log, D0.12) is that everything is judged from the standpoint of actual trading. A month in which spot and forward come from different markets is not a month in which the measured carry trade could have been executed.
- **Remaining risk:** class-A episodes tend to coincide with crises, which are also the months with the largest carry losses. Excluding them could flatter a strategy indirectly. That is why every stage that applies a class-A exclusion also reports a **diagnostic version without it** (D0.12). For THB this is the Stage 1 check that starts THB at 2008-05-30. It is not a tradable alternative; it only shows whether the exclusion drives the results.

**Why the rule for the evaluation period is fixed in advance.** If the thresholds were chosen after seeing evaluation-period data, they could be tuned, even unintentionally, to remove awkward months. D0.12 therefore fixes now, before Stage 7, the episode thresholds (1.5 pp for 3 months), the re-entry thresholds (1.0 pp for 3 months), the classes and the treatment. Only the currency's normal level is computed in Stage 7, because the switch from USD LIBOR to SOFR or OIS shifts it. Theo approves each evaluation-period episode's class before any evaluation-period return is computed.

**Transparency about the THB revision.** The THB rule was revised in Revision 2 **after seeing the gap data, not returns**. The original rule (Revision 1) gave 2008-05-30, at a brief convergence right after Thailand removed its reserve requirement. The gap then reopened for 11 months (2008-06 to 2009-04) with the same tickers and mechanism, so the same evidence standard was applied to both episodes, and THB now starts on 2009-07-31. The original result is kept as the diagnostic robustness check, so readers can see what the revision changes.

**Limitations.** The class assignment (A, B or C) is a judgment based on known policy events, and the thresholds are conventions, not estimates. A different threshold could move a start date by a few months.
