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

## The carry trade portfolio: a cross-sectional sort (Stage 1, notebook 02)

**What it is.** At each month-end, every currency in the universe is ranked by its carry, the forward discount $c = \log S - \log F$. That is roughly its interest rate minus the USD rate. The portfolio buys forwards on the $k$ highest-carry currencies and sells forwards on the $k$ lowest, with equal weights $+1/k$ and $-1/k$, and holds them for one month.

**Why it is used here.** It is the standard construction in the FX literature (for example Lustig, Roussanov and Verdelhan 2011; Menkhoff, Sarno, Schmeling and Schrimpf 2012). It is the baseline that every later signal must beat.
- Long and short legs of equal size make the portfolio **dollar-neutral**: a general USD move affects both legs equally and cancels out.
- What remains is the return of high-yield against low-yield currencies.

**Key assumptions.**
- Uncovered interest parity fails: high-rate currencies do not depreciate enough to offset their interest advantage, at least on average.
- The usual explanation is compensation for crash risk. High-yield currencies tend to fall together in global risk-off episodes.

**Limitations.**
- The number of currencies per leg ($k$) is a design choice, so the results are reported over a grid of $k$.
- Equal weights ignore differences in volatility across currencies.
- In a mixed G10 and EM universe the sort becomes mostly "long EM, short low-yield G10", so the portfolio's risk is concentrated in that one trade.

## Log excess return of a forward and the value-date approximation (Stage 1, notebook 02)

**What it is.** Buying a 1M forward at $F_t$ (USD per foreign) and receiving the foreign currency a month later at spot $S_{t+1}$ earns the log excess return $r_{t+1} = \log S_{t+1} - \log F_t$.
- It splits into the spot change plus the carry: $(\log S_{t+1} - \log S_t) + (\log S_t - \log F_t)$.
- It is an *excess* return because a forward needs no cash up front, so no risk-free rate is subtracted.

**Why it is used here.** It is the standard return in the carry literature. It needs only month-end spot and forward prices, and it is exactly tradable up to the value-date issue below.

**The value-date approximation.**
- A 1M forward bought at month-end $t$ settles about one month plus two business days after $t$, on its value date.
- The return pairs it with the spot at the next month-end, which is not exactly the settlement date.
- The error is a few days of spot movement and carry. It is small relative to a month's return, and it is standard practice to ignore it (decision D1.4).

**Limitations.**
- Log returns are not exactly additive across currencies within a portfolio; the error is second order for monthly returns.
- The return is gross of bid-ask costs (Stage 2).

## Daily carry accrual (Stage 1, notebook 03)

**What it is.** A daily return for a forward held over a month: $r_d = \Delta\log S_d + c_t/N$.
- $\Delta\log S_d$ is the daily spot change.
- $c_t/N$ spreads the monthly carry evenly over the $N$ weekdays of the holding month.

The daily returns of a month add up exactly to the monthly return when the same prices are used at both ends.

**Why it is used here.** Volatility forecasts need daily data (63 days instead of 3 months). Spot moves dominate daily risk, and the carry adds only a small constant drift.

**Limitations.**
- It ignores the daily change in the forward's value from interest-rate moves. Daily mark-to-market of the held forward is the more exact alternative, left open for Stage 6.
- A holiday gets a zero spot return, and the move lands on the next day with data.

## Ex-ante portfolio volatility from a covariance matrix (Stage 1, notebook 03)

**What it is.** The volatility the current portfolio would have had over a recent window: $\hat\sigma_t = \sqrt{252\, w_t^\top \hat\Sigma_t w_t}$.
- $w_t$ are today's weights.
- $\hat\Sigma_t$ is the sample covariance matrix of daily currency returns over the last 63 trading days.

It equals the volatility of a "pseudo-portfolio" that held today's weights throughout that window.

**Why it is used here.** The strategy's own past returns come from older holdings. When the ranking changes, today's portfolio can be much more or less risky than last month's. The covariance approach uses the portfolio that is actually about to be held (decision D1.6).

**Key assumptions.** Recent volatility and correlations are a reasonable forecast of next month's, because volatility clusters.

**Limitations.**
- A 63-day window reacts slowly at the start of a crisis and stays high after it.
- A covariance estimate needs enough history, so a currency that has just entered gets no forecast (the short-history rule).
- Daily returns can be slightly autocorrelated, so $\sqrt{252}\times$ daily volatility need not equal monthly volatility. In this sample, daily-based volatility exceeds monthly volatility on discovery.

## EWMA covariance (Stage 1, notebook 03)

**What it is.** An exponentially weighted moving average estimate of the covariance matrix. A day $j$ days back gets weight proportional to $\lambda^j$; with $\lambda = 0.94$ (the RiskMetrics value for daily data), half the weight falls on the last 11 days.

**Why it is used here.** It is an exploration alternative to the equal-weight 63-day window (decision D1.6). It reacts faster to a volatility shock and forgets it faster.

**Limitations.**
- $\lambda$ is a convention, not an estimate.
- Faster reaction means a noisier scale and higher turnover.
- The pandas implementation subtracts an EWMA mean rather than assuming a zero mean; the difference is negligible for daily currency returns.

## Volatility targeting and the role of the cap (Stage 1, notebook 03)

**What it is.** The portfolio is scaled each month by $s_t = \min(\sigma^*/\hat\sigma_t, 2)$ so that its forecast volatility equals a target $\sigma^*$:
- the position is smaller when forecast volatility is high and larger when it is low;
- the cap of 2 limits leverage in very calm periods.

**Why it is used here.** It is the simplest risk-based exposure rule, and every signal-based scaling (hypothesis H5) must beat it. Moreira and Muir (2017) argue that it can raise the Sharpe ratio when volatility is predictable and expected returns do not rise one for one with it.

**The role of $\sigma^*$ and the cap.**
- Without the cap, $\sigma^*$ multiplies every month's position by the same constant. It changes the level of returns and volatility but not the Sharpe ratio. Notebook 03 checks this numerically.
- With the cap, a higher $\sigma^*$ makes the cap bind more often, and only then does $\sigma^*$ affect the Sharpe ratio.
- $\sigma^*$ is set to the unscaled baseline's discovery volatility (D1.6). That uses discovery data, but at this value the cap binds in at most 5 of 171 months, so it hardly matters.

**Limitations.**
- A trailing-volatility forecast cannot anticipate a crash that starts in a calm market. In such months it raises exposure just before the loss (for example March 2020).
- Rescaling all positions every month raises turnover, and therefore costs (Stage 2).
- Later work (for example Cederburg, O'Doherty, Wang and Yan 2020) finds that the gains of vol-managed portfolios are often not robust out of sample.

## The Sharpe ratio and its approximate standard error (Stage 1, notebook 02)

**What it is.** The annualized Sharpe ratio is $\sqrt{12}\,\bar r/\hat\sigma$ for monthly excess returns: the average return per unit of volatility. Its approximate standard error is $\sqrt{12}\sqrt{(1+\tfrac12 SR_m^2)/T}$, where $SR_m$ is the monthly Sharpe ratio and $T$ the number of months (Lo 2002, iid case).

**Why it is used here.**
- The Sharpe ratio is the main performance measure in the outline (Section 5.4).
- The standard error shows how precisely it is measured. With 137 months it is about 0.30, so differences of 0.1 between strategies are noise.

**Key assumptions.** Returns are independent and identically distributed.

**Limitations.**
- Autocorrelation, fat tails and skewness make the true uncertainty larger. That is why Stage 4 onward uses bootstrap and HAC-based tests.
- In Stage 1 the standard error is information only; no test is run.

## Maximum drawdown, additive (Stage 1, notebook 02)

**What it is.** The largest fall of the cumulative return from its previous peak. Here the cumulative return is the **sum** of monthly log returns (not compounded), and the running peak starts at 0. A maximum drawdown of 0.12 means the strategy lost 12 percentage points of notional from its best point before recovering.

**Why it is used here.** Investors experience losses as paths, not as single months. Drawdown captures the depth of a losing streak, which volatility does not.

**Limitations.**
- It depends on one path and one episode, so it is a noisy statistic.
- It grows with the sample length.
- The additive version slightly differs from a compounded drawdown for large losses.

## Expected shortfall versus value at risk (Stage 1, notebook 02)

**What it is.**
- The 95% **value at risk** (VaR) is the 5th percentile of the return distribution: a loss exceeded in 5% of months.
- The 95% **expected shortfall** (ES) is the average return in those worst 5% of months. Here it is the mean of the lowest $\lceil 0.05\,T\rceil$ monthly returns, reported as a negative number.

**Why ES is used here.** VaR says nothing about how bad the tail is once it is reached. ES averages the tail, so it reflects crash size, which is the main risk of carry.

**Limitations.** With 137 months the ES averages only 7 observations, and with 36 validation months only 2. It is therefore very noisy and dominated by single crash months.

## Skewness (Stage 1, notebook 02)

**What it is.** The third standardized moment of returns, using the bias-corrected sample estimator (pandas). A negative skew means large losses are more likely than equally large gains: the "picking up nickels in front of a steamroller" profile typical of carry.

**Why it is used here.** Negative skewness is one of the textbook features of carry (the Stage 1 gate). Whether a strategy improves the tail is one of the project's questions (H5, H6, H7).

**Limitations.** Sample skewness is extremely sensitive to one or two extreme months. One crash month can move it from near zero to strongly negative.

## Turnover (Stage 1, notebook 02)

**What it is.** The two-way turnover of a rebalancing is $\sum_i |w_{i,t} - w_{i,t-1}|$, the total size of the trades as a share of the notional of one leg.
- Swapping one currency in a leg of three is $1/3 + 1/3 = 2/3$.
- Annualized turnover is the monthly average times 12.
- For a vol-targeted portfolio the weights are $s_t w_t$, so a change in the scale alone also counts as turnover.

**Why it is used here.** Transaction costs (Stage 2) are proportional to turnover. A strategy with a higher gross Sharpe ratio but much higher turnover may be worse after costs.

**Limitations.** Stage 1 turnover ignores the forward roll. Every forward expires after a month and must be replaced, even if the weight is unchanged. Stage 2 adds that cost.

## The variance ratio and the Lo-MacKinlay statistic (Stage 2 housekeeping, notebook 03 Step 6b)

**What it is.** The variance ratio compares the variance of $q$-day returns with $q$ times the variance of one-day returns:
$$VR(q) = \frac{\operatorname{Var}(r_d + r_{d-1} + \dots + r_{d-q+1})}{q\,\operatorname{Var}(r_d)}.$$
- If daily returns are uncorrelated, variances add up over days and $VR(q) = 1$.
- $VR(q) < 1$ means that daily moves partly reverse within $q$ days (mean reversion). $VR(q) > 1$ means that they tend to continue (momentum).
- Equivalently, $VR(q) \approx 1 + 2\sum_{j=1}^{q-1}(1 - j/q)\,\rho(j)$, a weighted sum of the autocorrelations up to lag $q-1$. Many small autocorrelations of the same sign can therefore move the ratio a lot, even when each one is tiny.
- Lo and MacKinlay (1988) use overlapping $q$-day sums with a small-sample correction. Their **heteroskedasticity-robust statistic** $z^*(q)$ is approximately standard normal under the null of uncorrelated returns, even when volatility changes over time.

**Why it is used here.** Stage 1 found that $\sqrt{252}\times$ daily volatility overstates monthly volatility. $VR(21)$ measures exactly that gap on daily data, separately for single currencies and for the long-short portfolios, so the possible causes can be told apart. Stage 3 uses the result to decide whether daily realized volatility is a valid monthly risk target.

**Key assumptions.** The null is "uncorrelated returns", not "independent returns", so volatility clustering is allowed. The overlapping sums must stay within one contiguous sample.

**Limitations.**
- With a few hundred daily observations, $VR(21)$ is very noisy: about ±0.2 (one standard deviation) for two and a half years of data under iid returns, and more with fat tails.
- Overlapping sums make neighbouring observations dependent, which $z^*$ accounts for. Results across related series (for example four portfolios that share currencies) are not independent evidence.
- A ratio below 1 can come from genuine mean reversion, from bad prints that reverse the next day, or from asynchronous snapshots in a portfolio. The variance ratio alone does not say which.

## Asynchronous trading and lead-lag correlation (Stage 2 housekeeping, notebook 03 Step 6b)

**What it is.** Daily "closing" prices of different currencies may be recorded at different times of day: for example at the local close in Seoul for KRW, but at the New York close for EUR. A global move that happens after the earlier snapshot shows up in EUR's return on day $d$ and in KRW's return on day $d+1$.
- The **lead-lag cross-correlation** $\operatorname{corr}(r_{i,d},\, r_{j,d+\ell})$ detects this. If $j$ is recorded earlier than $i$, the correlation is positive at $\ell = +1$ and close to zero at $\ell = -1$. With synchronous closes, both are close to zero.
- **Effect on a long-short portfolio.** The same-day covariance between the legs is understated, so the daily variance of the long-short difference is overstated. Over a month the delayed part is caught up, so the monthly variance is not affected. The portfolio's variance ratio is therefore pushed below 1. Single currencies are not affected, because shifting one series by a day does not change its own variance.

**Why it is used here.** The data dictionary assumes that FX PX_LAST is the New York close. Step 6b found a lag +1 correlation with EUR of 0.11 to 0.31 for eight currencies (MYR, KRW, THB, IDR, INR, PHP, ILS, CLP) and near zero for G10 and the other EM currencies. So these eight appear to be recorded earlier in the day. This matters for any daily signal or daily risk estimate that combines currencies (Stages 3 and 6).

**Key assumptions.** The test assumes that true returns are not themselves predictable one day ahead across currencies, so that a lag +1 correlation reflects timing, not information flow.

**Limitations.** It shows that the snapshots differ, not the exact snapshot time. A standard fix for a daily covariance is to use two-day (or longer) returns, or to add the lag-1 cross-covariances (a Dimson-style adjustment), which captures the delayed part.

## Bid-ask spreads as transaction costs and the log half-spread (Stage 2, notebook 04)

**What it is.** A dealer quotes a bid (the price at which they buy) and an ask (the price at which they sell). An investor who buys pays the ask and one who sells receives the bid, so each trade costs about half the bid-ask spread relative to the mid. The **log half-spread** is
$$h = \tfrac12\left(\log X^{\text{ask}} - \log X^{\text{bid}}\right) \approx \frac{X^{\text{ask}} - X^{\text{bid}}}{X^{\text{ask}} + X^{\text{bid}}},$$
the relative half-spread. Because returns are log returns, the cost of a trade is subtracted directly from the log return: buying at the ask instead of the mid costs $h$.
- A log half-spread does not change when a quote is inverted with the bid/ask swap: $\log(1/b) - \log(1/a) = \log a - \log b$. So it is the same for USDJPY and JPYUSD.
- For an outright forward built as spot plus forward points, the forward spread contains the spot spread. The project splits it into a spot part $h^S$ and a points part $h^P = h^F - h^S$.

**Why it is used here.** The project has quoted Bloomberg bid and ask prices but no trade sizes or volumes. The quoted half-spread is the standard first-order measure of trading cost in the FX carry literature.

**Key assumptions.** Trades of standard size execute at the quoted bid or ask; there is no market impact; quotes on the trade day are representative.

**Limitations.**
- Bloomberg composite quotes (BGN) are indicative, not firm. Large institutions often trade inside them, while large trades pay more than the quoted spread. The cost multipliers (D2.3) cover this range.
- In logs, the points component can be slightly negative even when the raw points spread is positive, if the forward is far from spot. Stage 2 floors it at zero.

## Composite quotes and zero spreads (Stage 2, notebook 04)

**What it is.** A Bloomberg composite (BGN) quote combines the indicative quotes of several contributing dealers. If only one contributor is active, or a stale or filled price is used for both sides, the composite bid can equal the ask, a zero spread. A true zero spread is not expected in an OTC dealer market, because dealers earn the spread and widen it when liquidity is poor.

**Why it matters here.** A zero spread would make trading look free on that day. D2.4 therefore first tests whether zero-spread days look like artifacts. It flags five categories: local or US holidays, repeated quotes, stale runs, bid = ask = PX_LAST, and isolated single days. If at least 80% of a currency's zero-spread days fall in at least one category, its zero spreads are treated as missing quotes and replaced by a backward-looking typical spread.

**Key assumptions.** The five categories describe the usual ways a composite quote degenerates. A zero spread outside them could be real (for example a brief locked market).

**Limitations.**
- The categories are not equally informative. PX_LAST equals the mid on about 58% of ordinary spot days, so "bid = ask = PX_LAST" holds on many zero-spread days almost automatically. It is a weak discriminator, and it carries most of the verdicts in this data.
- Patterns outside the five categories are not recognised. One example is ILS forward points in 2007 to 2008: multi-day blocks with bid = ask moving daily and a different PX_LAST. This made the Stage 2 run stop for Theo's decision; Theo decided to treat these zero spreads as missing quotes as well.
- Historical holiday calendars are rebuilt from rules and may miss ad hoc holidays.

## The full-round-trip cost convention and why it is an upper bound (Stage 2, notebook 04)

**What it is.** Under D2.1 every position is treated as opened and closed every month: a long buys the 1M forward at the ask at month-end $t$ and sells the spot at the bid at $t+1$ (a short does the opposite). The monthly cost of a position is $|w|(h^F_t + h^S_{t+1})$, the forward half-spread on entry plus the spot half-spread on exit.

**Why it is used here.** Much of the academic carry literature uses this convention (decision D2.1), and it is simple and transparent. It needs no assumption about how positions are rolled, so it cannot understate costs by assuming clever execution.

**Key assumptions.** Each round trip pays the quoted spread on both legs; the month-end quote is representative of the execution price.

**Limitations.**
- It is an **upper bound** for a real investor. A position that is kept from one month to the next does not need to be sold in the spot market and bought again in the forward market: it can be rolled with an FX swap, which pays only the forward-point spread. In this data the spot spread is 87% to 99% of the D2.1 cost, so the bound is far above what a realistic roll costs (D2.2 costs 6% to 34% of D2.1).
- The cost depends on gross exposure, not on turnover. A strategy that never changes its positions pays as much as one that changes all of them.
- Month-end quotes are wider than average (notebook 04, Step 5), which raises the cost further.

**Note (D2.10).** From Stage 4 on, D2.1 is applied at **0.5x** the quoted half-spreads as the primary cost level, and D2.1 at 1x is kept as the upper bound. D2.2 at 1x is reported alongside every strategy, because D2.1 is turnover-blind: on its own it would understate the cost of strategies that trade often.

## FX swaps for rolling deliverable forwards, and NDF settlement at the fixing (Stage 2, notebook 04)

**What it is.**
- An **FX swap** combines a spot trade and a forward trade in opposite directions. To roll a maturing long forward, the investor sells the currency spot (delivering the maturing forward) and buys it forward one month again. The two spot legs offset, so the swap is quoted and traded as one instrument whose spread is the **forward-point spread** only, typically a fraction of a basis point in G10.
- A **non-deliverable forward (NDF)** never exchanges the foreign currency. At maturity it is cash-settled in USD against an onshore fixing rate (for example the PTAX rate for BRL). There is nothing to roll: the old NDF settles at the fixing, without a spread, and a new NDF must be opened at the full outright forward spread.

**Why it is used here.** D2.2 (the trading-realistic robustness model) charges continuing deliverable positions only the points half-spread $h^P$, reduced or closed parts the spot half-spread, new or increased parts the outright forward half-spread; NDF positions pay $|w|h^F$ every month.

**Key assumptions.** The quoted points spread is the cost of a 1M swap; the NDF fixing is available without a spread; month-end quotes are representative.

**Limitations.** Swap spreads widen in stress (2008, 2020), and the data contain a points spread for the outright forward but not a separate swap quote. NDF fixings can deviate from tradable rates in stress. D2.2 is a reference range, not the primary model.

## Backward-looking replacement of missing quotes (Stage 2, notebook 04)

**What it is.** When a bid or ask is missing, crossed, an impossible negative points spread, or a zero spread judged an artifact (D2.4), the day's half-spread is replaced by the median of the same currency's positive observed half-spreads over the 20 weekdays ending that day (including it), if at least 5 exist; otherwise 60 weekdays; otherwise 250. Spot and forward points are replaced separately, and the forward is rebuilt as their sum.

**Why it is used here.** A missing quote cannot be costed, and a zero spread would make trading look free. A recent typical spread of the same currency is the most neutral replacement. Using only past and current days means that a cost charged on day $t$ never depends on later quotes (checked in notebook 04 by deleting all later quotes).

**Key assumptions.** Spreads are persistent over a few weeks, so the recent median is a reasonable estimate. Zero spreads are treated as missing, which can only raise costs.

**Limitations.** In a sudden crisis the backward-looking median lags the true spread. Long gaps (ZAR 1M forward 2007-09 to 2008-06) fall back to the 250-day window. At the start of a series no window has 5 values; those days stay unresolved (none is a trade day here).

## Cost multipliers and the break-even cost (Stage 2, notebook 04)

**What it is.** Net returns are reported with the cost scaled by $m$ = 0.5, 1 and 2 (D2.3). The **break-even multiplier** $m^* = \overline{r^{\text{gross}}} / \overline{\text{cost}^{1\times}}$ is the multiple of the quoted cost at which the mean net return is exactly zero. It can also be expressed as a break-even round-trip cost per unit of gross notional per month, $\overline{r^{\text{gross}}} / \overline{\sum_i|w_{i,t}|}$, in basis points.

**Why it is used here.** Without trade sizes or volumes the true cost cannot be measured: institutions often trade inside the indicative quote (below 1x), and large trades add market impact (above 1x). Reporting the break-even shows how much cost a strategy can bear, without having to decide the true multiplier.

**Key assumptions.** Costs scale proportionally; the gross return does not depend on the cost level.

**Limitations.** $m^*$ uses means only, so it says nothing about risk; it is undefined when the gross mean is zero or negative ("n/a"). A strategy can have $m^* > 1$ and still a low net Sharpe ratio.

**Note (D2.10).** Since D2.10, 0.5x is the primary multiplier for D2.1, 1x is the upper bound and 2x the stress level. D2.2 at 1x is reported alongside, because D2.1 is turnover-blind. An improvement is claimed only if D2.1 at 0.5x and D2.2 at 1x agree in direction. A baseline is profitable at the primary level if $m^* > 0.5$.

## Quoted versus effective spreads and the 0.5x convention (Stage 3 housekeeping, decision D2.10)

**What it is.** The **quoted** spread is the difference between the ask and the bid a dealer shows. The **effective** spread is what traders actually pay, measured from executed prices against the mid. In FX, quoted spreads exceed effective spreads: dealers trade inside their indicative quotes with clients they know (Lyons 2001).

**How the literature handles it.**
- Menkhoff, Sarno, Schmeling and Schrimpf (2012, *Journal of Financial Economics*, "Currency momentum strategies") impose the full quoted spread in their main cost table, but state that it is too large relative to effective spreads.
- In later work on currency order flow, the same authors follow Goyal and Saretto (2009) and use 50% of the quoted spread as the effective spread. They note that even this seems conservative, citing Gilmore and Hayashi (2011), who find costs likely much lower than the 50% rule.

**Why it is used here.** D2.10 sets the primary level of the D2.1 cost model to 0.5x the quoted half-spreads, in line with this convention. 0.5x of **our** quotes is still conservative, for three reasons:
- the quotes are Bloomberg BGN composites taken at the New York close, which are indicative, not executable;
- all trades are costed at month-end quotes, and month-end spot spreads are 1.41x the all-day mean in G10 (notebook 04, Step 5);
- quoted spot spreads of the most liquid pairs widen at the 2016-09-21 composite break (D2.9), which inflates the measured cost after 2016.

**Key assumptions.** The ratio of effective to quoted spreads is roughly constant across currencies and over time, so a single multiplier is adequate.

**Limitations.**
- The ratio is not measured in this data: there are no executed prices or volumes. 0.5x is a convention, not an estimate.
- The ratio likely varies by currency (smaller discount in thin EM markets) and widens in stress, when effective costs approach or exceed the quote.
- D2.10 was decided after seeing the Stage 2 results (recorded in the decision log), so D2.1 at 1x stays in every report as the upper bound, and D2.2 at 1x is reported alongside.



## Realized volatility from daily returns, and the two-day estimator (Stage 3, notebook 05; revised in Stage 3b, decision D3.17)

**What it is.** The realized volatility of a month is the annualized root of the sum of squared daily returns over the $N$ days of the month, $RV=\sqrt{(252/N)\sum_d r_d^2}$, not demeaned (Andersen, Bollerslev, Diebold and Labys 2003 popularized the idea with intraday data; here the inputs are daily). The **downside semi-vol** uses only the days with $r_d<0$. The **two-day subsampled RV** sums the daily returns in two-day blocks, squares the block sums, and averages the two possible block offsets. Algebraically its variance part equals $\sum_d r_d^2+\sum_{d\ge2} r_d r_{d-1}$, i.e. the plain sum of squares plus the lag-1 cross terms, and it can never be negative because it is an average of sums of squares.

**Why it is used here.** RV turns next month's risk into an observable target that can be regressed on signals known at $t$ (D3.1). Under D3.17 (Stage 3b) **plain RV is the primary target** for single currencies and for the portfolios, and the portfolio HAR terms are plain RV too, which matches the D1.6 volatility forecast and the currency-level targets. Plain daily RV is the usual risk measure in the FX carry literature.

**The two-day estimator is now a robustness check.** Stage 3 made it primary for the long-short portfolios. The reason: several EM currencies are snapped before the New York close (Stage 2, notebook 03 Step 6b), so part of one day's move can show up in the next day's return. Within a two-day block such a lagged move falls in the same block, so asynchronous snapshots bias the estimate less than they bias the plain sum of squares (the Epps effect: correlations measured from non-synchronous prices are biased toward zero; Epps 1979). D3.17 reversed this choice after the Stage 3 results were seen, for three reasons:
- the ratio of two-day to plain variance is close to 1 in every portfolio (discovery: G10 0.978, EM 0.959, Combined 0.990, Options 0.975), so the asynchrony the estimator was meant to absorb is not visible in these monthly totals;
- its month-to-month persistence is lower than that of plain RV in all four portfolios over discovery (for example Combined 0.504 against 0.591), so it is the noisier measure;
- plain daily RV is the standard target, so results are easier to compare with other work.

The reversal weakens the Stage 3 risk evidence rather than strengthening it (23 in-sample survivors on the two-day target, none on plain RV; notebook 06, Step 4).

**Literature context.** French, Schwert and Stambaugh (1987) estimate monthly variance from daily returns as the sum of squared daily returns plus twice the sum of products of adjacent daily returns, a correction for first-order autocorrelation. The two-day estimator adds the adjacent cross products once, i.e. half of that correction, and unlike the French-Schwert-Stambaugh estimate it cannot be negative. Averaging an RV over several offsets of a coarser sampling grid is the subsampling idea of Zhang, Mykland and Aït-Sahalia (2005), developed there for intraday data with microstructure noise.

**Key assumptions.** Daily returns are the D1.5 returns after the bad-print rule (D3.2). Filled (holiday) days are excluded for single currencies; for portfolios, a filled currency contributes 0 that day. Single currencies are not affected by asynchronous snapshots between currencies, so they have always used plain RV.

**Limitations.** With about 21 days a month, RV is itself a noisy estimate of the true volatility; the two-day version uses half as many independent blocks and is noisier still in a single month (monthly ratios to plain RV range from 0.56 to 1.25 in notebook 05). Semi-vol uses roughly half the days and is noisier again.

## The bad-print rule as a data-validity rule (Stage 3, notebook 05, decision D3.2)

**What it is.** A daily spot return is a bad print if it is more than 8 times the trailing 63-weekday standard deviation and is almost fully reversed the next day ($|r_d+r_{d+1}|\le 0.10|r_d|$). The price of that day is then treated as missing and forward-filled: $r_d\to 0$ and $r_{d+1}\to r_d+r_{d+1}$.

**Why it is used here.** A single wrong price creates two huge daily returns of opposite sign. They cancel in the monthly return, but they inflate a realized-volatility target (squares do not cancel) and the HAR regressors that use the same days. The four known cases in PEN and PHP are 10 to 190 standard deviations.

**Key assumptions.** A genuine market move is not reversed almost exactly the next day; a crisis reversal is a few standard deviations relative to crisis volatility, far below the threshold.

**Limitations.** The rule uses day $d+1$, so it could never be applied in real time. That is acceptable because it is a data-validity rule, like the D0.12 CIP screen: it decides which prices are valid data, and it is never used as a trading rule. It cannot catch a bad print that persists for several days, or one that falls on a month-end source date (none does here; that would change a monthly return and stop the run).

## The HAR model and the current-weight pseudo-portfolio (Stage 3, notebooks 05 and 06, decision D3.3)

**What it is.** The heterogeneous autoregressive model (Corsi 2009) forecasts next month's log realized volatility with three past log RVs measured over different horizons: the last 5 weekdays (weekly), 21 weekdays (monthly) and 63 weekdays (quarterly), all ending at $t$:
$\log RV_{t+1}=a+\beta_w\log RV^w_t+\beta_m\log RV^m_t+\beta_q\log RV^q_t+e_{t+1}$.

**Why it is used here.** Volatility is persistent and its persistence mixes short and long horizons. HAR captures this with three regressors and ordinary least squares, and it is the standard benchmark for volatility forecasts. Every risk signal must add information beyond it (outline principle 5). For a portfolio, the HAR terms are computed for a **pseudo-portfolio**: the weights held from $t$ applied to the past daily returns, as in D1.6. What needs predicting is the risk of the portfolio about to be held, not that of the portfolio held last month.

**Key assumptions.** Log RV is roughly linear in the three lagged log RVs; the coefficients are stable over the estimation sample.

**Limitations.** The pseudo-portfolio's past returns were never earned (the portfolio was not held then). Monthly targets with daily regressors give few observations (about 113 to 137 months in discovery).

## Rolling z-scores, and why no extra lag is applied (Stage 3, notebook 05, decision D3.4)

**What it is.** Each macro feature and portfolio option aggregate $x_t$ is standardized by its own past: $z_t=(x_t-\bar x)/s$, with the mean $\bar x$ and standard deviation $s$ (ddof = 1) taken over the 60 months ending at and including $t$, and at least 24 months (12 in a robustness check).

**Why it is used here.** Levels such as VIX or the EMBI spread drift over the years; a rolling z-score says whether today's value is high relative to the recent past, and makes features comparable in units of their own variation. Using only months up to $t$ avoids the look-ahead a full-sample z-score would create.

**Why no extra lag.** Every input is known at the close of $t$: market series are closes on or before the FX close, and CPI and M2 already carry their publication lag (D0.9). Including $t$ in the window therefore uses no future information.

**Limitations.** The first z-score needs 24 months, so the tests start around 2009-01 and leave out the GFC (the 12-month version brings it back in). A z-score of a trending series partly measures the trend.

## Cross-sectional z-scores and ranks, clipping, and the invariance of the other coefficients (Stage 3, notebook 07, decision D3.6)

**What it is.** In the currency-level regressions every regressor is standardized each month, within class (G10 or EM): subtract the class mean of that month, divide by the class standard deviation (ddof = 1), and clip at $\pm3$. The robustness version replaces the value by its rank in the class, scaled to run from −1 to +1.

**Why it is used here.** Signals such as ATM vol or carry differ in level across months (all vols rise in a crisis) and between G10 and EM. Standardizing within month removes the common level, so the regression compares currencies with each other in the same month; standardizing within class stops EM currencies from always being "high". Clipping limits the pull of one extreme currency. Ranks go further: only the ordering matters.

**The invariance.** In an OLS with an intercept, replacing one regressor $x$ by $a+bx$ changes only that regressor's coefficient (divided by $b$) and the intercept; fitted values, residuals and every other coefficient are unchanged. Within one month and one class the z-score is such an affine map, so standardizing the controls (carry, HAR terms) cannot change the tested coefficient in the G10 and EM-options regressions. In the Pooled regression the map differs between classes (different standard deviations), so there the standardization is a modelling choice, not a harmless rescaling.

**Limitations.** With 9 G10 currencies the largest possible $|z|$ is $(n-1)/\sqrt n=2.67$, so clipping never binds in G10. The interaction (product of two z-scores) is not itself standardized.

## The variance risk premium (Stage 3, notebook 05, decision D3.5)

**What it is.** The variance risk premium (VRP) of a currency is its 1M at-the-money implied volatility minus its realized volatility over the last 21 weekdays (in vol points). Implied volatility is the market's price of future volatility; realized volatility is what actually happened recently.

**Why it is used here.** Implied volatility normally exceeds realized volatility, because option sellers demand compensation for bearing volatility risk (Bollerslev, Tauchen and Zhou 2009, for equities). Della Corte, Ramadorai and Sarno (2016) find that currency VRPs predict currency returns. VRP is one of the four pre-registered currency option signals.

**Key assumptions.** The trailing 21-day RV is a reasonable proxy for expected realized volatility.

**Limitations.** The textbook VRP compares implied volatility with the *future* realized volatility over the option's life, which is unknown at $t$; the trailing version used here is known at $t$ but mixes the premium with the change in volatility. Because the HAR monthly term is also a 21-day RV, VRP in the risk regressions overlaps with ATM and with the HAR control (notebook 07 reports the correlations).

## The average forward discount and the dollar carry factor (Stage 3, notebook 05, decision D3.4)

**What it is.** The average forward discount (AFD) at month-end $t$ is the average carry $c_{i,t}=\log S_{i,t}-\log F_{i,t}$ across the currencies of a universe, i.e. roughly the average foreign interest rate minus the US rate.

**Why it is used here.** Lustig, Roussanov and Verdelhan (2014) show that the AFD predicts the average excess return of foreign currencies against the dollar (the "dollar carry trade": long all foreign currencies when the AFD is positive, short them when it is negative). It is a natural candidate for timing a carry portfolio and is one of the core macro features (D3.4).

**Limitations.** It is a level that moves slowly with the US policy cycle, so its rolling z-score mostly tracks the Fed's cycle. The carry portfolios tested here are long-short and largely dollar-neutral, so the AFD's link to the dollar factor does not carry over directly.

## Portfolio option aggregates and coverage (Stage 3, notebook 05, decision D3.5)

**What it is.** For each held baseline portfolio and each option signal, two aggregates: the **spread** (mean signal over the long leg minus the mean over the short leg) and the **level** (mean over all held positions). Means are taken over the held currencies that have options. If either leg has options for fewer than half of its positions, the month is missing.

**Why it is used here.** The time-series tests (H2, H3) are at portfolio level, so currency option signals must be summarized for the portfolio that is about to be held. The spread asks whether the long leg is priced as riskier than the short leg; the level asks whether the whole book is in a high-volatility state.

**Limitations.** In EM and Combined many held currencies have no options (EM coverage is about 77% to 79% per leg), so the aggregate describes the covered part only; in Combined the uncovered part of the long leg is mostly high-carry EM currencies. The 50% rule removes 14 EM months.

## Newey-West standard errors and the lag rule (Stage 3, notebooks 06 and 07, decision D3.7)

**What it is.** Newey and West (1987) give a covariance estimator for regression coefficients that stays valid when the errors are serially correlated and heteroskedastic. It adds to the usual sum of squared scores the cross products of scores up to $L$ periods apart, with weights $1-l/(L+1)$ that fall linearly (the Bartlett kernel), which keeps the estimate positive. The lag is set by the rule $L=\lfloor 4(T/100)^{2/9}\rfloor$ (Newey and West 1994), e.g. 4 for $T$ = 137 and 3 for $T$ = 90.

**Why it is used here.** Monthly returns and especially log RV are autocorrelated, and features such as VIX are persistent, so ordinary standard errors would be too small. In Fama-MacBeth tests the same estimator is applied to the series of monthly coefficients.

**Key assumptions.** The autocorrelation dies out within a few months; $T$ is large enough for the asymptotics.

**Limitations.** With about 100 to 137 monthly observations and persistent regressors, Newey-West $t$-statistics still over-reject somewhat. A fixed rule avoids choosing the lag after seeing the results, but it is not optimal for every series. P-values use the standard normal (P3.10).

## Fama-MacBeth regressions (Stage 3, notebook 07)

**What it is.** Fama and MacBeth (1973): run one cross-sectional regression per month (here: next-month currency returns or log RV on signals known at $t$, across the currencies of a group), then average the monthly coefficients over time. The standard error of the average comes from the time series of monthly coefficients (here with Newey-West).

**Why it is used here.** It uses only cross-sectional variation within each month, which is exactly the H1 and H3-CS question: do currencies with a higher signal earn more, or become riskier, than other currencies in the same month? Correlation across currencies within a month (all currencies fall together in a crisis) is handled automatically, because each month gives one coefficient.

**Key assumptions.** The monthly coefficients are draws around a common mean; their serial correlation is captured by the Newey-West lag.

**Limitations.** With 9 to 21 currencies per month and up to 8 regressors, each monthly regression is noisy, and months with few currencies get the same weight as months with many. Estimated (rather than known) regressors are ignored. The method says nothing about whether a currency's signal predicts its own changes over time (see currency fixed effects below).

## Two-way clustering, the wild cluster bootstrap with few clusters, and currency fixed effects (Stage 3, notebook 07)

**Two-way clustering (Cameron, Gelbach and Miller 2011).** In a pooled panel regression the errors can be correlated across currencies in the same month and across months for the same currency. The two-way clustered covariance adds the one-way covariance clustered by currency and the one clustered by month, and subtracts the one clustered by their intersection (single observations), so nothing is counted twice. Each one-way part uses the factor $G/(G-1)\cdot(N-1)/(N-K)$.

**The wild cluster bootstrap with few clusters.** Cluster-robust standard errors rely on many clusters; with 9 to 21 currencies they are too small and $t$-tests over-reject (Cameron, Gelbach and Miller 2008). The restricted wild cluster bootstrap re-estimates the null model (tested coefficient set to zero), then builds many artificial samples by multiplying each currency's residuals by one random weight and adding them back, and compares the actual cluster $t$-statistic with the distribution of the artificial ones. With very few clusters the two-point (Rademacher) weights give only $2^G$ distinct samples; Webb's six-point weights ($\pm\sqrt{1/2},\pm1,\pm\sqrt{3/2}$, each with probability 1/6; Webb 2023) give many more. Here: 999 draws, seed 20261220.

**Currency fixed effects.** Adding one dummy per currency removes each currency's own average, so the coefficient uses only each currency's movement around its own mean. A signal can explain why some currencies are always riskier or always earn more (a persistent difference, e.g. TRY's permanently high carry and expensive crash protection) without saying anything about when a given currency will do better. If a result holds in Fama-MacBeth but not with currency fixed effects, it reflects such persistent differences, not timing.

**Limitations.** Month and currency dummies use up many degrees of freedom; with currency fixed effects and persistent signals, the within-currency variation can be small, so the test loses power. Two-way clustered variances can be negative in small samples (then reported as missing).

## Out-of-sample R², nested-model bias and the Clark-West test (Stage 3, notebook 06, decision D3.8)

**Out-of-sample $R^2$.** $R^2_{OOS}=1-\sum(y-\hat y_A)^2/\sum(y-\hat y_C)^2$ compares the squared forecast errors of the augmented model A (control + feature) with those of the control model C, both re-estimated each month on an expanding window of past data only (Campbell and Thompson 2008 popularized this measure for return forecasts). Positive means the feature improved the forecasts.

**Nested-model bias.** Model A contains model C plus one extra regressor. Even if the true coefficient is zero, A estimates it with noise, which adds noise to A's forecasts; so under the null A is expected to do slightly *worse* than C out of sample, and a plain comparison of mean squared errors is biased against the larger model.

**Clark-West test (Clark and West 2007).** It corrects for that bias by adding back the squared difference between the two forecasts: $f_{t+1}=(y-\hat y_C)^2-[(y-\hat y_A)^2-(\hat y_C-\hat y_A)^2]$. The mean of $f$ is regressed on a constant with a Newey-West standard error, and the test is one-sided (A better than C).

**Limitations.** The out-of-sample window is short (90 months, fewer for features that start late), so the test has low power. The expanding window treats every past month as equally relevant.

## QLIKE and the lognormal correction (Stage 3, notebook 06)

**What it is.** QLIKE is a loss function for variance forecasts: $L=RV^2/h-\log(RV^2/h)-1$, with $RV^2$ the realized variance and $h$ the forecast variance. It is zero for a perfect forecast and penalizes under-prediction of variance more than over-prediction. Patton (2011) shows that QLIKE and MSE (on variances) rank forecasts correctly even when the target is a noisy proxy such as RV.

**Lognormal correction.** The HAR model forecasts $\log RV$. Exponentiating the forecast gives the median, not the mean, of RV. If the log forecast error is roughly normal with variance $s^2$, the mean of $RV^2=\exp(2\log RV)$ is $\exp(2\hat y+2s^2)$. The forecast variance is therefore $h=\exp(2\hat y+2\hat s^2)$, with $\hat s^2$ the residual variance of the training window.

**Limitations.** Here QLIKE is descriptive only (no test). The correction assumes normal log errors; fat tails make it approximate.

## Benjamini-Hochberg, Holm, and BH under correlated tests (Stage 3, notebooks 06 and 07, decision D3.9)

**What it is.** When many hypotheses are tested, some small p-values appear by chance (5 in 100 at the 5% level). **Holm** (1979) controls the family-wise error rate, the probability of even one false rejection: sort the $m$ p-values, multiply the $k$-th smallest by $m-k+1$, and keep the running maximum. **Benjamini-Hochberg** (1995) controls the false discovery rate, the expected share of false rejections among the rejections: the $k$-th smallest p-value is multiplied by $m/k$ (with a running minimum from the top), giving a $q$-value. A test "survives" if $q\le0.05$.

**Why it is used here.** Stage 3 runs 148 tests per time-series family and 24 or 27 per cross-sectional family. BH is the primary correction (D3.9): it is less strict than Holm and suits a search for a few true signals among many. Holm is reported as the strict robustness check.

**BH under correlated tests.** BH is proven to control the false discovery rate for independent tests and for positively dependent ones (Benjamini and Yekutieli 2001). Many Stage 3 tests are positively correlated (the same feature across four overlapping portfolios; near-duplicate features such as the three JPM FX vol indices), which is the favourable case. But correlation also means that several survivors can be one signal counted several times, so the number of survivors overstates the number of independent findings; the notebooks check which survivors are highly correlated features.

**Limitations.** The corrections treat each family separately; nothing corrects across families or across stages. The family definitions were fixed before running (D3.9).

## The absolute return as a risk target (Stage 3b, notebooks 05 to 07, decision D3.19)

**What it is.** The absolute next-month return $|r_{t+1}|$ of a currency or a carry portfolio, in monthly log-return units. If the return has mean close to zero and is roughly normal with standard deviation $\sigma$, then $E|r| = \sigma\sqrt{2/\pi} \approx 0.80\,\sigma$, so the absolute return is a one-observation proxy for the month's volatility.

**Why it is used here.** RV is built from daily returns and can be distorted by stale quotes, holidays and asynchronous snapshots. The absolute return uses only the two month-end prices that also define the monthly return. It is a check that the H3 results are about the risk the investor actually experiences over the month, not about the daily data.

**Key assumptions.** The same regressors, controls, standard errors and families as the log RV target (`H3TS-ABS`, `H3CS-ABS`). It is not logged, because $|r|$ can be very close to zero.

**Limitations.** It is far noisier than RV: one draw instead of about 21 daily squares. The correlation of $|r_{t+1}|$ with $RV_{t+1}$ is 0.60 for single currencies and 0.43 to 0.65 for the portfolios (notebook 05), and the HAR control explains only 5% to 15% of it at the portfolio level. Tests on it therefore have low power, and a null result says little. Its distribution is skewed, so a few crash months have a large influence.

## The tail indicator and the linear probability model in Fama-MacBeth (Stage 3b, notebooks 05 to 07, decision D3.19)

**What it is.** $\text{Tail}_{t+1} = \mathbb 1\{r_{t+1} \le q^{10}\}$: 1 if next month's return is in the lower 10% of the series' own monthly returns, else 0. The primary threshold $q^{10}$ is fixed per series over its discovery months (for currencies, only months in which the currency is in the universe at $t$). The robustness threshold is computed in real time from the series' own returns realized up to $t$, with at least 24 months. For a currency the lower tail is a large depreciation against USD, the crash of a long position; for a portfolio it is the portfolio's own loss tail.

**Linear probability model (LPM).** At the currency level the indicator is regressed by OLS on the standardized signals, month by month, inside Fama-MacBeth. A slope is then a change in the probability of a tail month per cross-sectional sd of the signal. A month in which no currency has an event has all targets 0, so every slope is exactly 0; such months stay in the coefficient series, because dropping them would select months by their outcome.

**Why it is used here.** RV and the absolute return measure the size of moves in both directions. Carry investors care most about the downside of a long position. The tail indicator asks directly whether a signal at $t$ marks the currencies (or months) that crash next.

**Key assumptions.** The LPM is used instead of a logit or probit because it fits the Fama-MacBeth machinery unchanged (one OLS per month, the same standardization and Newey-West standard errors) and its slopes are directly in probability units. The fixed discovery threshold uses a full-discovery statistic, which is acceptable for an outcome definition (it is never used to form a signal at $t$); the expanding threshold is the real-time check.

**Limitations.** Events are rare by construction (about 10% of months). At the portfolio level there are only about 14 discovery events per portfolio, too few to test, so the portfolio tail is descriptive only (D3.19). LPM fitted values can fall outside $[0, 1]$ and its errors are heteroskedastic; this affects individual fitted probabilities, not the Fama-MacBeth mean slope and its time-series standard error. For a funding currency that is held short, the relevant tail would be the upper one, which this target does not measure.

## Contemporaneous exposure regressions versus predictive regressions (Stage 3b, notebook 06, decision D3.20)

**What it is.** A contemporaneous regression puts the portfolio return and the change of a market variable over the **same** month on the two sides: $r_{p,t} = a + \beta\,\Delta x_t + e_t$. A predictive regression (all Stage 3 tests) puts a variable known at $t$ on the right and an outcome over $(t, t+1]$ on the left.

**Why it is used here.** The predictive tests ask whether risk or return can be forecast. The contemporaneous regressions ask a different question: what is the carry portfolio exposed to within the month? A carry portfolio can lose heavily in months when VIX jumps (a large negative $\beta$) even if the level of VIX at the start of the month does not predict next month's return. Both facts are needed to read H2 and H3 correctly.

**Key assumptions.** Each $\Delta x_t$ is divided by its discovery standard deviation, so $\beta$ is the return per one-sd move. Newey-West standard errors with the D3.7 lag. The six variables (VIX, JPM global FX vol, EMBI spread, MSCI World and EM returns, DXY return) are measured from the same month-end values as the returns.

**Limitations.** These regressions are descriptive and cannot be traded on, because $\Delta x_t$ is not known when the position is opened at $t-1$. A large $\beta$ does not say which way causality runs. The six variables are strongly correlated, so the coefficients of the regression with all six together should not be read one by one.

## Rank and z-score carry slopes (Stage 3b, notebook 07, decision D3.21)

**What it is.** The classic carry slope is the Fama-MacBeth coefficient of next-month currency returns on raw carry. Two transformations of carry are used as diagnostics:
- the within-month rank, scaled to run from −1 (lowest carry) to +1 (highest): $2(\text{rank}-1)/(n-1)-1$;
- the within-month z-score, $(c_{i,t}-\bar c_t)/s_t$, clipped at ±3.

**Why it is used here.** In a raw-carry regression the currencies with extreme carry (for example TRY or BRL in EM) have the most influence on the slope. If they had poor returns, the raw slope can be near zero even when the ordering of carry predicts returns well, which is what a carry portfolio sort uses. The rank slope depends only on the ordering; the z-score slope reduces, through clipping, the influence of outliers. Removing each month's top-carry currency is a direct check of how much one extreme currency drives the raw slope.

**Key assumptions.** One class per universe (G10, EM or Combined); in Combined, G10 and EM currencies are ranked together, as in the Combined carry sort. Newey-West standard errors with the D3.7 lag, discovery months only; validation means are descriptive.

**Limitations.** The rank and z-score slopes have no "1 = carry earned one for one" reading; they are tested only against 0. The rank slope is the return per unit of rank score, so the expected gap between the highest- and lowest-carry currency is twice the slope. These rows are reference rows outside the families.


## Risk-adjusted carry ranking (Stage 4, notebook 08, decision D4.2: R1, R2)

**What it is.** Instead of ranking currencies on carry $c_{i,t}$, rank them on carry per unit of risk, $c_{i,t}/\hat\sigma_{i,t}$, and go long the top $k$ and short the bottom $k$ with equal weights, as in the baseline. R1 uses the currency's own realized vol over the 63 weekdays ending at $t$; R2 uses its 1M at-the-money implied vol.

**Why it is used here.** Two currencies with the same carry are not equally attractive if one is twice as volatile. Ranking on carry-to-risk tilts the selection towards currencies whose carry is large relative to their risk. R2 uses the forecast that Stage 3 found to predict currency risk best (H3-CS).

**Standard or project choice.** Pure carry ranking is the academic standard. Carry-to-risk ranking is common in practice; its exact form here (the ratio, the 63-day window, 1M ATM) is a project choice (D4.2).

**Key assumptions.** The risk estimate is known at $t$. The ratio is meaningful for both signs of carry: a negative carry divided by a small vol becomes a large negative score, so low-vol funding currencies are pushed into the short leg.

**Limitations.** The score can change the selection a lot when vols differ (e.g. JPY moves into the short leg because its vol is low). R2 needs options, so it runs on G10 and Options only (D4.8). The ranking still uses equal weights; it changes which currencies are held, not how much of each.

**Stage 4 evidence (D4.15).** In Combined, R1 lowered volatility (5.5% against 6.6%) and raised the net Sharpe ratio (0.27 against 0.18, not significant), but made skewness more negative (−0.75 against −0.39). At matched volatility its ES95 was slightly worse (−4.40% against −4.32%). Low realized volatility is not low crash risk: managed currencies can stay calm for long periods and then jump.

## Skew-penalized ranking (Stage 4, notebook 08, decision D4.2: R3)

**What it is.** The score is $z(c)_{i,t} - z(RR25)_{i,t}$: the cross-sectional z-score of carry minus the z-score of the sign-aligned 25-delta risk reversal (higher RR = more expensive protection against the foreign currency's depreciation), with equal weights and clipping at ±3, in one class.

**Why it is used here.** Brunnermeier, Nagel and Pedersen (2008) show that high-carry currencies have negative skewness and that risk reversals price this crash risk. Penalizing expensive downside protection should avoid the currencies most exposed to carry crashes. Stage 3 found no return information in RR (H1), but the outline listed this candidate in advance, so it is run as a pre-registered test of the null (outline principle 5).

**Standard or project choice.** The mechanism is from the literature; the equal-weight composite is a project choice (D4.2).

**Limitations.** The two z-scores are given equal weight without estimation. The penalty can put funding currencies (JPY, CHF) into the long leg, because protection against their depreciation is cheap; the portfolio then behaves less like a carry trade, which helps in crashes and costs carry in normal months.

## HAR-based vol targeting and the lognormal conversion (Stage 4, notebook 08, decisions D4.3, D4.7: S1)

**What it is.** Each month the HAR model of the portfolio's log realized volatility, $\log RV_{t+1} = \beta_0 + \beta_w \log RV^w_t + \beta_m \log RV^m_t + \beta_q \log RV^q_t + \varepsilon$, is re-estimated by OLS on all pairs realized by $t$ (expanding window, at least 60 pairs). The forecast of log RV is $f_t$, and the residual variance is $v_t$ = SSR/($n$ − 4). The volatility forecast is $\hat\sigma_t = \exp(f_t + v_t/2)$, and the scale is $s_t = \min(\sigma^*/\hat\sigma_t, 2)$, as in the D1.6 baseline.

**The lognormal conversion.** If $\log RV$ is normal with mean $f$ and variance $v$, then $E[RV] = \exp(f + v/2)$, not $\exp(f)$. Using $\exp(f)$ would forecast the median, which is below the mean, and the scale would be systematically too high. In notebook 08 the correction raises the forecast by about 5%.

**Why it is used here.** HAR is the standard volatility benchmark (Corsi 2009), and Stage 3 found that it beats the D1.6 63-day forecast out of sample in all four portfolios (D3.23). Vol targeting itself is standard (Moreira and Muir 2017; Barroso and Santa-Clara 2015).

**Key assumptions.** Only pairs realized by $t$ enter the fit, so the forecast uses no information after $t$. The pseudo-portfolio uses the current weights $w_t$ (D3.3).

**Limitations.** With 60 training months required, the first forecast is in 2012, so S1 has only 73 or 74 discovery months and misses the GFC and the 2011 euro crisis. Its comparisons with the baselines use those months only (D4.7).

## The fixed HAR-style combination (Stage 4, notebook 08, decision D4.3: S2)

**What it is.** $\hat\sigma_t = \exp\big(\tfrac13(\log RV^w_t + \log RV^m_t + \log RV^q_t)\big)$: the geometric mean of the weekly, monthly and quarterly realized vols, with equal weights and no estimation.

**Why it is used here.** It keeps the HAR idea (recent and longer-run volatility both matter) without the 60-month training window, so it can start in 2007 and cover the GFC (D4.7).

**Standard or project choice.** A project choice (D4.3).

**Limitations.** The weights are not fitted; HAR estimates usually give more weight to the monthly and quarterly terms. The weekly term makes the forecast, and the scale, jump from month to month. A geometric mean has no lognormal correction, so its level sits close to realized RV, not above it.

## ATM-based portfolio volatility (Stage 4, notebook 08, decision D4.3: S3)

**What it is.** $\hat\sigma_t = \sqrt{w_t^\top D_t R_t D_t w_t}$: the portfolio volatility implied by each held currency's 1M ATM implied vol (the diagonal matrix $D_t$, in decimals) and the 63-weekday sample correlation matrix $R_t$ of daily currency returns ending at $t$ (after the D3.2 bad-print rule, at least 42 observations).

**Why it is used here.** Implied volatility is a market forecast of future volatility (Jorion 1995), and Stage 3 found that ATM predicts currency-level risk beyond HAR (H3-CS). Implied correlations are not available, so historical correlations are used; this is a common approximation.

**Standard or project choice.** Combining implied vols with historical correlations is common practice; the window and the 1M tenor are project choices.

**Key assumptions.** Only daily rows dated $\le t$ enter $R_t$. Every held currency must have an ATM vol, so S3 runs on G10 and Options only (D4.8).

**Limitations.** ATM vol contains the variance risk premium, so it is above realized vol on average; this only lowers the average scale. Historical correlations react slowly when correlations jump in a crisis.

## Inverse-volatility weighting within legs (Stage 4, notebook 08, decision D4.4: W1, W2)

**What it is.** The baseline selects the currencies. Within each leg, weights are proportional to $1/\hat\sigma_{i,t}$ and normalized so that the leg's absolute weights sum to 1: $w_{i,t} = \operatorname{sign}(w^{base}_{i,t})\,(1/\hat\sigma_{i,t})/\sum_{j \in \text{leg}} 1/\hat\sigma_{j,t}$. W1 uses realized vol, W2 uses ATM implied vol. If a held currency has no forecast, its leg keeps equal weights that month.

**Why it is used here.** Equal weights let the most volatile currency dominate a leg's risk. Inverse-vol weights ("naive risk parity") spread the risk more evenly. W2 is the strategy form of the H3-CS result; W1 is its control (does ATM add anything over realized vol?).

**Standard or project choice.** Inverse-vol weighting is common practice. The $1/\sigma^2$ alternative is not used (D4.4).

**Limitations.** Correlations are ignored, so the leg's risk is not exactly equalized across currencies. Moving weight to low-vol currencies within the long leg usually moves it to lower-carry currencies too, which can lower the carry earned.

**Stage 4 evidence (D4.15).** In Options, W2 lowered volatility only slightly (6.9% against 7.4%), but made skewness much more negative (−0.82 against −0.32), and its ES95 at matched volatility was worse (−5.13% against −4.69%, $p$ = 0.03, not significant after BH). W1 behaved the same way. The weights concentrate on currencies whose low volatility hides jump risk: on 2015-12-31, W2 put 30% of the Options long leg in INR and 24% in CNH. Inverse-vol weighting equalizes volatility, not crash exposure.

## Macro-trigger overlays and false triggers (Stage 4, notebook 08, decision D4.5)

**What it is.** On the unscaled baseline, $s_t$ = 0.5 if a macro feature's 24-month rolling z-score at $t$ is beyond a threshold (1.0) in its stress direction, otherwise $s_t$ = 1. Features: VIX, JPM Global FX vol, the EMBI spread (high = stress), BFCI and the MSCI World drawdown (low = stress). A grid of thresholds {0.5, 1, 1.5, 2} × reduced scales {0, 0.5} is run on discovery only and reported in full.

**False triggers.** A trigger is "false" when it cuts exposure and the baseline's next-month return is positive. A trigger based on a level z-score at $t$ fires after stress has started; if carry tends to rebound after a shock, many triggered months are false and the overlay loses carry.

**Why it is used here.** Carry unwinds when risk appetite falls; reducing exposure when stress indicators are high is a common idea. The five features represent the idea groups seen in Stage 3. The grouping was informed by the Stage 3 two-day survivors; this is stated in each `mechanism_note` (D4.5).

**Standard or project choice.** No literature standard; the rule, threshold and scale are project choices. The grid exists because the single threshold is arbitrary.

**Limitations.** The 24-month z-score starts at 2008-12-31, so the triggers miss most of the GFC. A trigger cannot see crashes that start from calm conditions. The grid adds 140 variants, so its best cell must be judged against the whole distribution, not alone (outline 5.5).

## Matched-volatility comparison (Stage 4, notebook 08, decision D4.9)

**What it is.** For a variant and a baseline on their common months, $\lambda = \operatorname{sd}(r^{gross}_{baseline})/\operatorname{sd}(r^{gross}_{variant})$. The variant's gross return, cost and net return are all multiplied by $\lambda$, and its drawdown and ES95 are then compared with the baseline's. Both cost models are linear in the weights, so this equals trading the variant with positions scaled by $\lambda$.

**Why it is used here.** A variant with lower volatility has smaller drawdowns and a less negative ES95 automatically. Matching the volatility separates a real change in the shape of the return distribution from a mere change in its scale. The Sharpe ratio is not affected by $\lambda$.

**Standard or project choice.** Standard practice in the volatility-managed literature (Moreira and Muir 2017 choose the constant ex post to match unconditional volatility).

**Limitations.** $\lambda$ is chosen with hindsight over the comparison window, so matched numbers are a reporting device, not a trading rule. Cederburg, O'Doherty, Wang and Yan (2020) find that most of the advantage of volatility-managed portfolios disappears in real time. Native numbers are always reported next to the matched ones; in the stress-episode table, the discovery $\lambda$ is also used for the validation episode.

## The circular block bootstrap (Stage 4, notebook 08, decision D4.9)

**What it is.** A resampling method for time series. A bootstrap sample is built by joining $l = \lceil T/b \rceil$ blocks of $b$ consecutive months, each starting at a random month and wrapping around the end of the sample (Politis and Romano 1992). Keeping months together in blocks preserves short-run dependence such as volatility clustering. Here $b$ = 6 months and $B$ = 4,999 samples, seed 20261220. For a comparison of two series, the same months are drawn for both (paired), so their correlation is preserved. Every test with the same number of months uses the same index paths.

**Why it is used here.** Monthly carry returns are fat-tailed and volatility clusters, so formulas based on iid normal returns can be misleading. The bootstrap gives p-values and intervals for the Sharpe and ES differences without assuming normality.

**Key assumptions.** Dependence beyond about 6 months is weak. The p-values are centred: $p = (1 + \#\{|\text{stat}^* - \text{stat}| \ge |\text{stat}|\})/(B+1)$.

**Limitations.** With 73 to 137 months there are only 13 to 23 blocks per sample, so the bootstrap distribution is coarse. For a trigger variant that rarely fires, some samples contain no triggered month; then the variant equals the baseline in that sample. Such samples are counted as exceedances, which can only raise the p-value (conservative); their number is stored per test.

## The Ledoit-Wolf Sharpe difference test (Stage 4, notebook 08, decision D4.9)

**What it is.** A test of whether two Sharpe ratios measured on the same months differ (Ledoit and Wolf 2008). With $u_t = (r_{1t}, r_{2t}, r_{1t}^2, r_{2t}^2)$, the difference of monthly Sharpe ratios is a smooth function of the means of $u_t$, and its standard error follows from the delta method with a long-run (HAC) covariance of $u_t$. The p-value comes from a studentized circular block bootstrap: the bootstrap distribution of $(\Delta^* - \Delta)/\operatorname{se}^*$ is compared with $|\Delta|/\operatorname{se}$.

**Why it is used here.** The variants are highly correlated with their baselines. A test that ignores this correlation (for example comparing two separate confidence intervals) would have far too little power. The Ledoit-Wolf test uses the paired data and is robust to fat tails and serial dependence. It is the test named in outline 5.4.

**Standard or project choice.** Standard. One deviation, documented: the HAC covariance uses the Bartlett (Newey-West) kernel with the D3.7 lag instead of Ledoit and Wolf's prewhitened quadratic-spectral kernel, to keep one HAC method across the project.

**Limitations.** The standard errors of Sharpe differences are much smaller than those of single Sharpe ratios when the series are correlated (in notebook 08 the median is 0.079 annualized), but even so a difference of 0.1 is rarely significant with 73 to 137 months. In a simulation with 200 null pairs ($T$ = 137, correlation 0.8) the test rejected 4.5% at the 5% level, so it is correctly sized in this setting.

## The deflated Sharpe ratio (Stage 4, notebook 08, decision D4.11)

**What it is.** The probability that a strategy's true Sharpe ratio exceeds the best Sharpe ratio expected from $N$ unskilled trials (Bailey and López de Prado 2014). The benchmark is $SR_0 = \sqrt V\,[(1-\gamma)\Phi^{-1}(1-1/N) + \gamma\,\Phi^{-1}(1-1/(Ne))]$, where $V$ is the variance of the Sharpe ratios across the trials and $\gamma$ is the Euler-Mascheroni constant. The observed monthly Sharpe ratio is compared with $SR_0$ using a standard error that accounts for skewness and kurtosis, and the result is passed through the normal cdf.

**Why it is used here.** Every variant tried, including failed ones and every grid cell, raises the chance that the best one looks good by luck. The DSR makes this visible, with $N$ equal to the running total of `variant_log.csv` (242 after Stage 4).

**Key assumptions.** The trials are treated as independent draws in the $SR_0$ formula; $V$ is the cross-sectional variance of the 192 Stage 4 discovery Sharpe ratios.

**Limitations.** The trials are highly correlated (many variants differ from the baseline in only a few months), so $N$ overstates the effective number of trials and the DSR is conservative. It uses each variant's own months, so a variant that starts after a bad period (e.g. a trigger starting in 2009) gets a higher DSR for reasons unrelated to its rule. In this project it is information only; its formal use is at the Stage 7 freeze.

## Cross-sectional currency momentum (Stage 5, notebook 09, decisions D5.2 and D5.3)

**What it is.** Every month, currencies are ranked by their own recent excess returns. The strategy goes long the $k$ recent winners and short the $k$ recent losers, with equal weights $\pm 1/k$. The score at month-end $t$ is the average monthly excess return $r_{i,s} = \log S_{i,s} - \log F_{i,s-1}$ over the $f$ return months that end at $t$. MOM1 uses $f = 1$ (last month's return) and MOM12 uses $f = 12$. A return enters the score only if the currency was a Combined-universe member at that return's formation date, and at least $\lceil 2f/3 \rceil$ of the $f$ months must be usable.

**Why it is used here.** It answers Question A of Stage 5. If carry crashes cannot be predicted (Stage 4), can they be diversified? Momentum is the literature's standard complement to carry. Menkhoff, Sarno, Schmeling and Schrimpf (2012, JFE; MSSS) find momentum returns roughly uncorrelated with carry and less negatively skewed.

**Why FX does not skip a month.** Equity momentum skips the latest month because single stocks show short-term reversal (bid-ask bounce, liquidity effects). Asness, Moskowitz and Pedersen (2013) carry this convention across asset classes. MSSS sort FX on the lagged excess return without a skip, and their one-month strategy has the highest gross Sharpe ratio. Currency forwards are traded in a deep market with no comparable one-month reversal, so the FX standard (no skip) is used. The return dated $t$ is known at the close of $t$, so a score dated $t$ uses no future data.

**Key assumptions.** Using excess returns (spot change plus carry) means momentum partly contains carry. Notebook 09 measures that overlap directly instead of building a spot-only variant (D5.5).

**Limitations.** MOM1 turns over most of its positions every month (30 to 33 times a year here), so costs decide its net result. With 3 to 8 currencies per leg the portfolios are concentrated. Only two windows are pre-registered; no window grid is run (D5.1).

## Combining strategies by netting positions (Stage 5, notebook 09, decision D5.4)

**What it is.** The blend B1 holds $w^{B1}_{i,t} = \tfrac12 w^{\text{carry}}_{i,t} + \tfrac12 w^{\text{mom}}_{i,t}$. The two weight vectors are added currency by currency before trading. If carry is long a currency that momentum is short, the two positions partly or fully cancel, and only the net position is traded and charged costs.

**Why it is used here.** A real portfolio holding both strategies would trade the net position. Charging each sleeve separately would overstate costs. A fixed 50/50 split has no estimated parameter, so it tests diversification without fitting anything.

**Key assumptions.** Both cost models (D2.1, D2.2) are applied to the netted weights. Netting lowers gross exposure below 2 (1.40 to 1.52 on average here). Sharpe ratios do not depend on scale, and tail comparisons are made at matched volatility (D4.9).

**Limitations.** A lower gross exposure lowers volatility and costs mechanically. This is why the H6 tail claim uses matched volatility. The 50/50 split is not optimized; risk-parity weights were rejected in D5.4.

## Position overlap (Stage 5, notebook 09, decision D5.5)

**What it is.** For each formation month, three shares are computed over the momentum portfolio's $2k$ slots. (1) The share of momentum long slots that carry also holds long. (2) The same for short slots. (3) The share of momentum slots held in the opposite direction by carry. Each share is averaged over formation months. As a reference, under random selection a currency in the top $k$ of one ranking is in the top $k$ of the other with probability about $k/n$.

**Why it is used here.** Momentum is built from excess returns, which contain carry, so momentum could be carry in disguise. Return correlation alone does not tell whether the two strategies hold the same currencies. Overlap does.

**Limitations.** Overlap counts positions, not their size or their returns, and it depends on $k$ and on the universe size. It is descriptive and not tested.

## Conditional (crash-month) analysis and why it is descriptive (Stage 5, notebook 09, decision D5.5)

**What it is.** Strategy returns are averaged within two sets of months: carry crash months (the D3.19 lower-10% months of the gross unscaled carry baseline, fixed discovery threshold) and rebound months (above that series' discovery 90th percentile). Mean net returns, hit rates and correlations inside each set are compared with those in the remaining months.

**Why it is used here.** Diversification matters most when carry crashes. Momentum may instead lose in sharp rebounds after crises (Daniel and Moskowitz 2016, equity evidence). Looking at both sets shows where a blend gains and where it gives back.

**Why it is descriptive.** The month sets are selected on carry's own realized returns over the full discovery sample, so they are not known in real time and are not a trading rule. There are only about 14 crash months and 14 rebound months per universe in discovery, too few for reliable tests. The formal test of tail diversification is the H6-ES test (D5.6), which uses every month.

**Limitations.** Correlations within 14 months are very noisy, and one or two extreme months can dominate a mean.

## LASSO (Stage 5, notebook 10, decisions D5.7 and D5.8)

**What it is.** A linear regression with a penalty on the absolute size of the coefficients (Tibshirani 1996). With scikit-learn's scaling it minimizes $\frac{1}{2n}\lVert y - Xw\rVert^2 + \lambda\lVert w\rVert_1$. The absolute-value penalty sets many coefficients exactly to zero, so LASSO selects features and shrinks the others towards zero at the same time. The larger $\lambda$, the fewer features survive. Features are standardized first, so that the penalty treats them equally.

**Why it is used here.** It answers Question B of Stage 5. Stage 3 tested each feature alone; LASSO uses all 37 Stage 3 features at once. If they help in combination, LASSO should beat the control model out of sample.

**Key assumptions.** A linear relation between the features and the target. $\lambda$ is chosen by forward-chaining cross-validation inside each training window. The coordinate-descent algorithm updates one coefficient at a time with the soft-thresholding rule $w_j \leftarrow S(z_j, \lambda)/a_j$, where $S(z, \gamma) = \operatorname{sign}(z)\max(|z| - \gamma, 0)$. A hand-written version in `src/stats.py` is checked against scikit-learn.

**Limitations.** With highly correlated features (several volatility measures, for example) LASSO tends to pick one of them somewhat arbitrarily and may switch between windows. Its coefficients are biased towards zero. With 60 to 150 monthly observations and 38 to 40 penalized features, cross-validation is noisy.

## Elastic Net (Stage 5, notebook 10, decision D5.8)

**What it is.** A mix of the LASSO and ridge penalties (Zou and Hastie 2005): $\frac{1}{2n}\lVert y - Xw\rVert^2 + \lambda\,\alpha\lVert w\rVert_1 + \tfrac12\lambda(1-\alpha)\lVert w\rVert_2^2$, with $\alpha$ the l1_ratio. With $\alpha = 1$ it is LASSO; with $\alpha$ near 0 it is close to ridge regression, which shrinks but does not select. Here $\alpha \in \{0.1, 0.5, 0.9\}$ is chosen jointly with $\lambda$ by cross-validation (the `ElasticNetCV` convention).

**Why it is used here.** When features are correlated, the ridge part spreads weight over the group instead of picking one member. This makes the selection more stable. It is the standard companion to LASSO.

**Limitations.** One more tuning parameter to choose from a short sample. With a small $\alpha$ it keeps many small coefficients, so "selected" means less than under LASSO.

## Time-series cross-validation by forward chaining (Stage 5, notebook 10, decision D5.8)

**What it is.** The training rows of a window, in formation-date order, are split into 6 consecutive blocks. Fold $j$ ($j = 1, \dots, 5$) fits on blocks 1 to $j$ and computes the prediction error on block $j+1$. The penalty with the lowest mean validation MSE over the 5 folds is chosen, and the model is refitted on the whole training window. Standardization and the control adjustment are redone inside each fold. This is scikit-learn's `TimeSeriesSplit(n_splits=5)`.

**Why it is used here.** Ordinary $k$-fold cross-validation mixes past and future months and can leak information through serial dependence. Forward chaining always validates on months later than the training months, which mirrors real-time forecasting.

**Standard or project choice.** Forward chaining is the literal form of time-series cross-validation; blocked $k$-fold is the main alternative (Bergmeir, Hyndman and Koo 2018). Five folds and the 100-point $\lambda$ grid from $\lambda_{\max}$ to $10^{-3}\lambda_{\max}$ are common defaults.

**Limitations.** With 60 training months the first fold trains on only 10 months. Its errors are large for any model with many features, which pushes the choice towards a large $\lambda$ (closer to the control model). This bias is conservative for Question B.

## Unpenalized controls via Frisch-Waugh (Stage 5, notebook 10, decision D5.7)

**What it is.** The model is $y = Cb + Xg + e$, where $C$ holds a constant and the controls (HAR terms for risk, carry spread for returns) and $X$ the penalized features. Only $g$ is penalized. By the Frisch-Waugh-Lovell theorem, for any fixed $g$ the best $b$ is the OLS coefficient of $y - Xg$ on $C$. Substituting it back, the objective depends on $g$ only through the residuals $\tilde y = M_C y$ and $\tilde X = M_C X$, where $M_C = I - C(C^\top C)^{-1}C^\top$. So the penalized fit of $\tilde y$ on $\tilde X$ without an intercept gives $g$, and $b = (C^\top C)^{-1}C^\top(y - Xg)$.

**Why it is used here.** It makes LASSO equal to "the control model plus selected features". This is the Stage 3 question, and it nests the control model, as the Clark-West test requires. A large $\lambda$ returns exactly the control-model forecast (checked in notebook 10).

**Limitations.** The literature also penalizes every feature; this is a project choice (D5.7). The equivalence holds for the in-sample objective of each fit; the cross-validation folds redo the residualization within each fold, so it is applied consistently.

## The LASSO degrees-of-freedom approximation for $v_t$ (Stage 5, notebook 10, decision D5.10)

**What it is.** A log-volatility forecast $f_t$ becomes a volatility forecast $\exp(f_t + v_t/2)$ under a lognormal error (as for S1 in Stage 4). The residual variance is estimated as $v_t$ = training SSR / $(n - df)$. For LASSO, $df$ = 1 + number of controls + number of non-zero penalized coefficients. Zou, Hastie and Tibshirani (2007) show that the number of non-zero coefficients is an unbiased estimate of the LASSO's degrees of freedom.

**Why it is used here.** It is needed for QLIKE and for the conditional vol-targeting step (D5.10).

**Limitations.** For Elastic Net the count of non-zero coefficients overstates the degrees of freedom (the ridge part shrinks them), so $v_t$ is slightly too large. The difference is small with few selected features. In this project the conditional strategy step was not triggered, so $v_t$ enters only QLIKE.

## Real-time selection of the best single-feature benchmark (Stage 5, notebook 10, decision D5.9)

**What it is.** In each training window, each of the 37 Stage 3 features is added alone to the control model, and the "control plus one feature" OLS with the lowest mean validation MSE on the same 5 folds is chosen. It is then refitted on the whole window and used to forecast month $t+1$. The chosen feature can change from one month to the next.

**Why it is used here.** It is the fair benchmark for Question B. If LASSO beats the control model only because one feature is useful, the best single feature would do as well. Choosing it in real time avoids using Stage 3's out-of-sample results to pick the winner.

**Limitations.** The choice among 37 models from short folds is noisy. The comparison of LASSO with this benchmark is not a nested comparison, so its Clark-West statistic is reported for information only (family `none`).

## Selection frequency (Stage 5, notebook 10, decision D5.8)

**What it is.** For each penalized feature, the share of out-of-sample formation dates (2013-12-31 to 2021-05-31, 90 windows) in which LASSO or Elastic Net gives it a non-zero coefficient. It is reported by portfolio, target and model, together with the mean number of selected features and, for the best single-feature model, how often each feature is chosen.

**Why it is used here.** It shows which features the regularized models actually use, and whether they are the same features that led in Stage 3's one-at-a-time tests. A feature that is selected in most windows is a stable signal in-sample; a feature that appears and disappears is not.

**Limitations.** Selection is not significance: a feature can be selected with a tiny coefficient that does not improve forecasts. Among correlated features LASSO picks one somewhat arbitrarily, so the frequency of a group can be split between its members. The windows overlap heavily (expanding window), so the 90 windows are far from independent.

## Lagged reaction: why one-month momentum hedges persistent crashes (Stage 5b, notebook 09, Step 10b, decisions D5.12 and D5.15)

**What it is.** A reading of *when* one-month currency momentum (MOM1) offsets carry losses, based on a conditional-exposure table. The months $t+1$ are split by the sign of carry's return in the previous month, $c_t$. Within each group, the table gives the correlation of MOM1's return with carry's return in the same month. $c_t$ is known at the formation date $t$, so the split itself uses no future information.

**What it shows here.**
- MOM1 is long last month's winners and short last month's losers. After a good carry month, the winners are the high-yielding currencies, so MOM1 is long carry: the discovery correlation is +0.21 to +0.57. After a bad carry month, the winners are the funding currencies, so MOM1 is short carry for one month: −0.62 to −0.68.
- Its gains in carry crash months therefore come from crashes that persist into a second month (10, 6 and 8 of the 14 discovery crash months in G10, EM and Combined). It loses in crashes that start from a good month, and when carry rebounds after a bad month.

**Why it matters here.** The negative unconditional correlation of MOM1 with carry (Step 5) looks like diversification. It is in fact an average of two opposite exposures that switch with last month's carry return. MOM1 is a one-month timing rule on carry, the same lagged reaction as vol targeting (Stage 1) and the Stage 4 scaling and trigger rules. Each of these responds only after carry has already fallen, so each helps only when a crash lasts more than a month. This reading motivates the faster, intra-month reaction tested by H7 in Stage 6 (D5.12).

**Assumptions and limitations.**
- The split was chosen after seeing the Stage 5 results (ex post). It is descriptive: there is no test, and it cannot be confirmed on the same discovery and validation data.
- Each cell has 4 to 76 discovery months, and Table 2 has only 1 to 3 validation crash months per cell.
- The split uses net returns under D2.1 at 0.5x. A month with $c_t$ exactly zero would count as "down"; none occurs.

## Ex-post candidates and the held-out test (Stage 5b, notebook 09, Step 10c, decision D5.15)

**What it is.** A rule for ideas that come up *after* results have been seen. An example is REV12, the 12-month reversal ($w^{REV12} = -w^{MOM12}$), proposed because MOM12 lost in every universe.

**Why such a pattern cannot be confirmed on the data that suggested it.**
- Reversing a strategy that lost in discovery will, by construction, look good in discovery. The pattern was selected because of those numbers.
- Validation does not help either once its numbers have been looked at. Here the REV12 validation numbers were computed before REV12 was registered (D5.12).
- Any test on these data would therefore be biased towards finding an effect: the same problem as choosing the best cell of a grid (data snooping).
- The only clean test is on data that played no part in finding the idea: the evaluation period, 2021-07 to 2026-06, which is still unexamined (Stage 7).

**The D5.15 rule.** An ex-post idea may enter the Stage 7 secondary set only if three conditions hold:
1. its mechanism is written down before it is computed in a notebook;
2. its specification is frozen without tuning;
3. it is run on every universe of the original variant, not only the best one.

It is logged in `variant_log.csv` with `mechanism` = `ex-post`. REV12 also has `origin` = `grid`, because it was found by exploration rather than pre-registered. It gets metrics only: no test, family, verdict or claim before Stage 7.

**The Stage 7 secondary set.** These are candidates evaluated on the held-out period alongside the primary set. They are reported separately, so that an ex-post idea cannot be mixed with the pre-registered hypotheses. D5.15 records the expectation in advance. With about 60 evaluation months (Sharpe standard error about 0.45) and a net discovery Sharpe of 0.01 to 0.14, REV12 is unlikely to be distinguishable from zero. Its value is the process: an ex-post pattern tested on data not used to find it.

**Limitations.**
- The held-out test has low power over five years.
- Registering several ex-post ideas would bring back a multiple-testing problem within the secondary set.
- The rule limits, but cannot remove, the influence of having seen the results: for example, on which ideas are proposed at all.

## Stop-loss rules and the Kaminski and Lo (2014) result (Stage 6, notebook 11, Step 7, decision D6.5)

**What it is.** A stop-loss cuts a position once its loss since a reference point passes a threshold. Here (Rule C) the reference point is the last month-end $t$. The loss is the month-to-date return of the full-size carry baseline, $R_{t,d} = \sum_{\tau \in (t,d]} \sum_i w_{i,t}\, r_{i,\tau}$. The threshold is $-c\,\hat\sigma_t/\sqrt{12}$, i.e. $c$ forecast monthly standard deviations. Once it is crossed, exposure is halved for the rest of the month and restored at the next month-end.

**What theory says.** Kaminski and Lo (2014, "When do stop-loss rules stop losses?") show what a stop-loss does to expected return:
- if returns follow a random walk, it can only lower the expected return, because it cuts exposure without changing what the remaining exposure earns;
- it raises the expected return only if returns are positively autocorrelated (momentum), so that a loss today predicts further losses.

A stop-loss can still lower volatility and tail risk. That is the H7 question, which is asked at matched volatility.

**Why it is used here.** It is the standard intra-period rule in the literature, and the only one of the three Stage 6 rules that has no monthly counterpart already tested.

**Assumptions and limitations.**
- The prior recorded in advance (D6.1) is mildly against Rule C. The carry portfolios' daily-to-monthly variance ratios are below 1 (notebook 03, Step 6b), which is the mean-reversion direction, although not significant.
- The 0.5 reduction (not a full exit) is a project choice that makes Rules B and C comparable. Kaminski and Lo's result applies in the same direction, scaled by the size of the cut.
- With at most one cut a month and a re-entry only at the month-end, a cut just before a rebound costs the whole rebound.
- The threshold $c$ is a free parameter. Three values are reported together (grid, D6.5).

## Weekly EWMA vol targeting, and why estimator and frequency are separated (Stage 6, notebook 11, Step 5, decision D6.3)

**What it is.** Vol targeting scales a portfolio by $s = \min(\sigma^*/\hat\sigma, 2)$. Rule A re-estimates $\hat\sigma$ every Friday inside the holding month, instead of only at the month-end, for the weights chosen at $t$. Two estimators are used:
- the 63-day sample covariance of D1.6;
- the RiskMetrics EWMA covariance, $\hat\Sigma_d = \lambda \hat\Sigma_{d-1} + (1-\lambda) r_d r_d^\top$ with $\lambda = 0.94$. Its half-life is about 11 days, so it reacts to a volatility spike within days.

**Why two estimators and two frequencies (a 2×2 table).**
- Re-estimating a slow estimator more often changes little: a 63-day window moves by about 5 of 63 rows a week.
- A faster response can therefore come from the estimator, from the frequency, or from both.
- The 2×2 table (monthly or weekly × sample or EWMA) gives each effect separately: frequency for a given estimator, and estimator for a given frequency.

**Standard or not.** Vol targeting is standard (Moreira and Muir 2017, at monthly frequency). EWMA with $\lambda = 0.94$ is the RiskMetrics standard. Weekly re-estimation is common in practice (Harvey et al. 2018). The 2×2 design is this project's choice.

**Assumptions and limitations.**
- The month-end scale is the monthly rule's scale, so the weekly variant can only add trades inside the month.
- Each weekly change costs a spot (reduction) or forward (increase) half-spread on its execution day (D6.8). A noisy estimator therefore pays for trades that do not change risk much.
- At $\lambda = 0.94$ the EWMA forecast is noisier than the 63-day one, so the comparison is between responsiveness and noise.

## Implementation lag and the same-close diagnostic (Stage 6, notebook 11, Steps 4 and 8, decision D6.2)

**What it is.** A daily signal computed from the close of day $d$ cannot be traded at that same close: by the time the close is known, the market has moved on. The tradable convention (CLAUDE.md, D6.2) is therefore:
- trade at the close of the next weekday $d+1$;
- the new exposure first earns the return dated $d+2$;
- the return dated $d+1$ is still earned at the old exposure.

**The `-SC` diagnostic.** Each rule is also run with execution at the signal's own close (new exposure from $d+1$). It is not tradable:
- the stop-loss signal *is* the closing price;
- eight EM currencies are recorded hours before the New York close, so their day-$d$ price is stale by the time the New York close is known.

The difference between the tradable and the `-SC` version measures what one day of lag costs.

**Why it matters here.** H7 asks whether reacting faster helps. If even the same-close version does not help, the lag is not the explanation. If only the same-close version helps, a one-day delay is enough to destroy the effect, and the effect cannot be traded.

**Limitations.**
- The diagnostic removes only the one-day lag. It does not remove the delay built into each signal itself (a stop-loss fires only after a loss).
- It also assumes that the close-to-close daily return is earned in full, with no intraday path.
- Look-ahead and same-day execution of the tradable rules are excluded by construction (sanity check 4, the gate item).

## The intra-month cost extension of D2.1 and D2.2, and why D2.2 decides for H7 (Stage 6, notebook 11, Step 4, decision D6.8)

**What it is.** The Stage 2 cost models price only month-end trades. D6.8 extends both to trades inside the month:
- a reduction of $|\Delta w|$ pays the spot half-spread of its execution day, the same rule as a D1.7 early exit;
- an increase pays the 1M outright forward half-spread, as for a new forward;
- at the month-end, D2.1 closes only what is still held at $t+1$, at $h^S_{t+1}$;
- D2.2 rolls from the position actually held at the end of the month: `trading_realistic_costs_held` is the D2.2 function with an explicit previous position.

**Why D2.2 decides for H7.** Under D2.1 every position is closed at the month-end anyway. An intra-month reduction only moves part of that closing trade to an earlier day, so the D2.1 cost hardly changes (it changes by the difference between the two days' spot spreads). D2.2 is different: a position that could have been rolled cheaply through an FX swap at the month-end must be partly closed inside the month and reopened as a new forward at the next month-end. D2.2 therefore charges the extra turnover that D2.1 ignores. This is the turnover blindness of D2.1 that D2.10 anticipated.

**Standard or not.** No literature standard. It is a direct extension of D2.1, D2.2 and the D1.7 precedent (project choice).

**Limitations.**
- It assumes that a scale change is executed by trading the held 1M forward (reduction) or a new 1M forward (increase) at that day's composite quotes, without market impact.
- Partial reductions of NDFs are assumed to cost the spot half-spread, as for deliverable currencies.

## The extreme-quote screen on intra-month trade days (Stage 6, notebook 11, Step 4, decision D6.9)

**What it is.** Composite quotes occasionally show an isolated, absurd spread, for example a PHP forward half-spread of 11,649 bp on 2010-02-11. Month-end trades never fell on such a day (Stage 2). Intra-month trades happen on many more days, so one bad quote could dominate a variant's cost.

**The rule.** On an intra-month execution day $e$, an effective half-spread $h$ is replaced by the median $m$ of the positive values of the previous 63 weekdays (at least 20 of them) if both hold:
- $h > 10m$;
- the next weekday's value is back within $2m$.

**Why this rule.**
- Genuine crisis widening is about 2 to 4 times the median and lasts for days (Stage 2), so it is never replaced.
- An isolated spike that reverses the next day is a quote error.

The rule uses day $e+1$, so it is a data-validity rule, like the D3.2 bad-print rule, not a trading rule. Every hit is reported with its effect on costs, and month-end spreads are never screened, so the baselines are unchanged.

**Limitations.**
- The thresholds 10 and 2 are choices.
- A genuine one-day spread spike that reverses would be replaced as well. Such a spike would hardly be tradable at that quote anyway, so this matters little.

## Pre-registered hold-out evaluation (Stage 7, notebook 12; decisions D7.1 to D7.13, D0.12)

**What it is.** A test on data that played no part in choosing what is tested. The evaluation period (2021-07 to 2026-06, 60 months) was never loaded before Stage 7 (D0.2). Before any of it was read, the design was written down and committed: which series are tested (D7.3, D7.4), which claim each must meet and against which baselines, the families and the multiple-testing correction (D7.6), the costs, the stress episodes, and what counts as confirmed (D7.1 to D7.13). That commit is the **freeze**. Notebook 12 records its hash and date and checks that it is earlier than the first evaluation-period computation.

**Why it is used here.** By the end of Stage 6, 299 variants had been tried on 2007 to 2021, and every candidate was picked after seeing those results. A Sharpe ratio or a $p$ value computed on the same data cannot tell skill from selection; the deflated Sharpe ratio (Step 2 of notebook 12) shows how far below the selection hurdle the candidates are. Only new data that could not influence the choice give an honest test, and only if the test is run once, as specified, with every result reported.

**Two tiers.**
- **Primary** (D7.3): the few pre-registered candidates with a stated mechanism and some discovery support. Their family decides what Stage 7 confirms.
- **Secondary** (D7.4): ex-post candidates such as REV12 and weaker pre-registered ones. They are tested and reported, but labelled exploratory.

Separating the tiers keeps a large exploratory set from diluting the primary family's correction, and keeps an ex-post idea from being presented as confirmed.

**One run.** Notebook 13 runs the frozen specifications once. Nothing is re-tuned after the numbers are seen; a failure is a result.

**Why the data checks come first.** A data problem found after the returns are known invites a choice that depends on the results: drop a bad month if it hurts, keep it if it helps. D7.2 therefore orders the work:
1. run the LOCKED Stage 0 to 3 screens on the evaluation data (notebook 12);
2. Theo decides every flagged item and every CIP episode class;
3. only then compute returns (notebook 13).

The screens and thresholds are the pre-evaluation ones. D0.12 fixed in advance how a CIP episode is screened, classed and, if approved as class A, excluded, with the excluded version as the main result and a diagnostic version without the exclusion.

**Assumptions.**
- The evaluation data are of the same kind as before. The checks in notebook 12 test this for availability, quotes, scales, jumps, spreads, CIP gaps and options inputs.
- The frozen code reproduces the pre-evaluation results. Notebook 13's regression check tests this to $10^{-12}$ (D7.9).

**Limitations.**
- 60 months is a short sample. A true but small effect can easily fail to reach significance, so "not confirmed" is not "disproved"; D7.1 states which candidates have any real power.
- The evaluation period is one macro regime (post-2021 inflation and rate hikes). A result there may not carry over to other regimes.
- The data checks themselves involve judgment (the episode classes). That is why they are made by Theo, before the returns, and recorded in the decision log.

## Blind development before a single run (Stage 7b, notebook 13; P7.18, D7.11)

**What it is.** The evaluation code was written and debugged without seeing any evaluation result, then run once.
- **The switch.** Notebook 13 has one switch, `RUN_EVALUATION`. While it is `False`, every input is cut at 2021-06-30 right after loading, and every evaluation step is skipped. The panels are still loaded with `include_evaluation=True`, so the code path is the final one.
- **Development.** In that mode the regression checks must pass: every rebuilt series must equal the committed pre-evaluation results to $10^{-12}$. The evaluation steps were exercised on a stand-in window, the validation period, and that output was not saved.
- **The freeze.** The finished notebook was committed with the switch off (the pre-unblinding commit).
- **The run.** The switch was then turned on and the notebook run once, top to bottom. The notebook checks from git that the run differs from the frozen code only in the switch line.

**Why it is used here.** A pre-registered design (D7.1 to D7.13) fixes what is tested. It does not stop the analyst from fixing "bugs" selectively after seeing the results, for example by rerunning until a number looks better. Developing blind closes that gap: every choice in the code was made before any evaluation number existed, and the commit history proves the order.

**Bugs found after the run.**
- **The rule.** A bug found after the run is fixed in a separate commit and both versions are reported. The fix is not folded into the run.
- **The check.** It lists the post-run fixes explicitly and verifies that the code differs from the run commit only in those lines.
- **In this project, one bug.** The D7.1 reading text was built from test names instead of direction labels. It changed no verdict.

**Assumptions.**
- The regression checks cover every code path that matters, so that blind-mode correctness carries over to the evaluation months.
- Code paths that only the evaluation data exercise were tested on the stand-in window, for example the stress episodes (with stand-in dates) and the figures.

**Limitations.**
- Some failures can only appear on the new data, such as a missing value pattern that never occurred before 2021-07. Blind development cannot rule them out, which is why post-run fixes are allowed but must be documented.
- The procedure protects the single run, not the design. The design's own choices, such as which candidates to test, were made after seeing the pre-evaluation data. The freeze (D7.2) and the deflated Sharpe ratio (D7.7) address that.

**Standard or not.** Blind analysis is standard in experimental physics, and pre-registration with a single confirmatory run is standard in clinical trials. Its use here, with a switch and a git check, is a project choice.
