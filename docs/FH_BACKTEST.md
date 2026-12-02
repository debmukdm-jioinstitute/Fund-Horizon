# FH Next Wave backtest

Point in time: each row uses only data known at the test date. Top 20 percent of each category by each score,
forward return measured against the median fund of the same category. Regular plan Growth, equity categories.

| Horizon | Method | Tests | Avg excess return (points per year) | Share beating median | Rank correlation |
|---|---|---|---|---|---|
| 12 months | Next Wave | 94 | +0.32 | 52% | +0.044 |
| 12 months | Traditional replica | 94 | +0.12 | 49% | +0.015 |
| 12 months | Last year return | 94 | +0.88 | 54% | +0.073 |
| 36 months | Next Wave | 66 | -0.30 | 47% | -0.026 |
| 36 months | Traditional replica | 66 | -0.24 | 45% | -0.016 |
| 36 months | Last year return | 66 | +0.33 | 49% | +0.088 |

## Every part and input on its own (top 20 percent by that signal only)
| Signal | Horizon | Tests | Avg excess | Standard error | Share beating median | Rank correlation |
|---|---|---|---|---|---|---|
| Next Wave | 12 months | 94 | +0.32 | 0.33 | 52% | +0.044 |
| Next Wave | 36 months | 66 | -0.30 | 0.20 | 47% | -0.026 |
| Traditional replica | 12 months | 94 | +0.12 | 0.38 | 49% | +0.015 |
| Traditional replica | 36 months | 66 | -0.24 | 0.22 | 45% | -0.016 |
| Last year return | 12 months | 94 | +0.88 | 0.46 | 54% | +0.073 |
| Last year return | 36 months | 66 | +0.33 | 0.23 | 49% | +0.088 |
| Next Wave part: momentum | 12 months | 94 | +0.85 | 0.40 | 57% | +0.076 |
| Next Wave part: momentum | 36 months | 66 | -0.07 | 0.20 | 47% | +0.015 |
| Next Wave part: acceleration | 12 months | 90 | +0.38 | 0.41 | 54% | +0.051 |
| Next Wave part: acceleration | 36 months | 66 | -0.09 | 0.21 | 47% | -0.011 |
| Next Wave part: consistency | 12 months | 94 | -0.12 | 0.32 | 47% | -0.008 |
| Next Wave part: consistency | 36 months | 66 | -0.23 | 0.21 | 46% | -0.037 |
| Next Wave part: risk skill | 12 months | 94 | +0.27 | 0.33 | 48% | -0.007 |
| Next Wave part: risk skill | 36 months | 66 | -0.66 | 0.18 | 39% | -0.060 |
| Input: 1 year return | 12 months | 94 | +0.88 | 0.46 | 54% | +0.073 |
| Input: 1 year return | 36 months | 66 | +0.33 | 0.23 | 49% | +0.088 |
| Input: 3 year return | 12 months | 94 | +0.14 | 0.33 | 51% | +0.041 |
| Input: 3 year return | 36 months | 66 | -0.57 | 0.19 | 43% | -0.054 |
| Input: rolling wins | 12 months | 94 | +0.06 | 0.41 | 49% | +0.024 |
| Input: rolling wins | 36 months | 66 | -0.63 | 0.24 | 44% | -0.065 |
| Input: calendar year wins | 12 months | 92 | -0.40 | 0.32 | 43% | -0.046 |
| Input: calendar year wins | 36 months | 66 | -0.17 | 0.25 | 46% | +0.003 |
| Input: 3 year alpha | 12 months | 94 | +0.40 | 0.33 | 53% | +0.051 |
| Input: 3 year alpha | 36 months | 66 | -0.56 | 0.19 | 42% | -0.047 |
| Input: 3 year Sortino | 12 months | 94 | +0.05 | 0.33 | 47% | +0.007 |
| Input: 3 year Sortino | 36 months | 66 | -0.51 | 0.18 | 42% | -0.047 |
| Input: 3 year drawdown | 12 months | 94 | -0.72 | 0.37 | 43% | -0.088 |
| Input: 3 year drawdown | 36 months | 66 | -0.61 | 0.22 | 39% | -0.086 |
| Traditional pillar: history | 12 months | 94 | -0.09 | 0.42 | 47% | +0.004 |
| Traditional pillar: history | 36 months | 66 | -0.39 | 0.29 | 43% | +0.038 |
| Traditional pillar: quartile | 12 months | 94 | +0.20 | 0.28 | 48% | -0.029 |
| Traditional pillar: quartile | 36 months | 66 | +0.43 | 0.21 | 58% | +0.005 |
| Traditional pillar: risk ratios | 12 months | 94 | +0.19 | 0.42 | 50% | +0.012 |
| Traditional pillar: risk ratios | 36 months | 66 | -0.25 | 0.23 | 45% | -0.000 |
| Traditional pillar: outperformance | 12 months | 94 | +0.39 | 0.40 | 53% | +0.020 |
| Traditional pillar: outperformance | 36 months | 66 | -0.20 | 0.22 | 44% | -0.016 |
| Traditional pillar: excess return | 12 months | 94 | -0.01 | 0.38 | 49% | +0.036 |
| Traditional pillar: excess return | 36 months | 66 | -0.43 | 0.23 | 45% | -0.020 |

## Train and test split (train: before 01-01-2022, test: after)
| Signal | Horizon | Train tests | Train excess | Test tests | Test excess | Test share beating median |
|---|---|---|---|---|---|---|
| Next Wave | 12 months | 42 | +0.25 | 52 | +0.38 | 55% |
| Next Wave | 36 months | 42 | -0.59 | 24 | +0.20 | 53% |
| Traditional replica | 12 months | 42 | -0.25 | 52 | +0.42 | 50% |
| Traditional replica | 36 months | 42 | -0.55 | 24 | +0.31 | 53% |
| Last year return | 12 months | 42 | +1.14 | 52 | +0.67 | 54% |
| Last year return | 36 months | 42 | +0.15 | 24 | +0.64 | 54% |
| Next Wave part: momentum | 12 months | 42 | +0.68 | 52 | +0.98 | 59% |
| Next Wave part: momentum | 36 months | 42 | -0.41 | 24 | +0.53 | 54% |
| Next Wave part: acceleration | 12 months | 42 | +0.25 | 48 | +0.50 | 56% |
| Next Wave part: acceleration | 36 months | 42 | -0.13 | 24 | -0.02 | 47% |
| Next Wave part: consistency | 12 months | 42 | -1.08 | 52 | +0.65 | 52% |
| Next Wave part: consistency | 36 months | 42 | -0.43 | 24 | +0.13 | 51% |
| Next Wave part: risk skill | 12 months | 42 | +0.33 | 52 | +0.22 | 49% |
| Next Wave part: risk skill | 36 months | 42 | -0.79 | 24 | -0.45 | 44% |
| Input: 1 year return | 12 months | 42 | +1.14 | 52 | +0.67 | 54% |
| Input: 1 year return | 36 months | 42 | +0.15 | 24 | +0.64 | 54% |
| Input: 3 year return | 12 months | 42 | -0.15 | 52 | +0.38 | 54% |
| Input: 3 year return | 36 months | 42 | -0.71 | 24 | -0.31 | 47% |
| Input: rolling wins | 12 months | 42 | -0.95 | 52 | +0.88 | 57% |
| Input: rolling wins | 36 months | 42 | -1.08 | 24 | +0.16 | 54% |
| Input: calendar year wins | 12 months | 42 | -0.52 | 50 | -0.31 | 43% |
| Input: calendar year wins | 36 months | 42 | -0.27 | 24 | +0.01 | 46% |
| Input: 3 year alpha | 12 months | 42 | +0.24 | 52 | +0.52 | 55% |
| Input: 3 year alpha | 36 months | 42 | -0.73 | 24 | -0.27 | 47% |
| Input: 3 year Sortino | 12 months | 42 | +0.43 | 52 | -0.26 | 45% |
| Input: 3 year Sortino | 36 months | 42 | -0.44 | 24 | -0.63 | 42% |
| Input: 3 year drawdown | 12 months | 42 | -1.13 | 52 | -0.40 | 47% |
| Input: 3 year drawdown | 36 months | 42 | -0.62 | 24 | -0.60 | 45% |
| Traditional pillar: history | 12 months | 42 | -0.93 | 52 | +0.59 | 52% |
| Traditional pillar: history | 36 months | 42 | -0.97 | 24 | +0.62 | 55% |
| Traditional pillar: quartile | 12 months | 42 | +0.12 | 52 | +0.26 | 48% |
| Traditional pillar: quartile | 36 months | 42 | +0.21 | 24 | +0.82 | 65% |
| Traditional pillar: risk ratios | 12 months | 42 | +0.47 | 52 | -0.05 | 49% |
| Traditional pillar: risk ratios | 36 months | 42 | -0.38 | 24 | -0.04 | 49% |
| Traditional pillar: outperformance | 12 months | 42 | +0.15 | 52 | +0.57 | 55% |
| Traditional pillar: outperformance | 36 months | 42 | -0.53 | 24 | +0.38 | 53% |
| Traditional pillar: excess return | 12 months | 42 | -0.18 | 52 | +0.13 | 50% |
| Traditional pillar: excess return | 36 months | 42 | -0.62 | 24 | -0.08 | 50% |

## Pick on train, judge on test (best 3 signals on train, excluding the combined scores)
- 12 months: Input: 1 year return: train +1.14, test +0.67 (52 tests)
- 12 months: Last year return: train +1.14, test +0.67 (52 tests)
- 12 months: Next Wave part: momentum: train +0.68, test +0.98 (52 tests)
- 36 months: Traditional pillar: quartile: train +0.21, test +0.82 (24 tests)
- 36 months: Input: 1 year return: train +0.15, test +0.64 (24 tests)
- 36 months: Last year return: train +0.15, test +0.64 (24 tests)

Test dates: every May and November, 30-11-2018 to 30-11-2025 (overlapping windows, so tests are not independent).
Funds dropped because they had no forward NAV: 0.0% on average (survivor bias is likely understated).

## By category (36 months where available, otherwise 12)
| Category | Method | Avg excess | Share beating median |
|---|---|---|---|
| large_cap | Next Wave | -0.46 | 50% |
| large_cap | Traditional replica | -0.14 | 47% |
| mid_cap | Next Wave | -0.99 | 41% |
| mid_cap | Traditional replica | -1.54 | 36% |
| small_cap | Next Wave | -1.41 | 33% |
| small_cap | Traditional replica | +0.02 | 43% |
| flexi_cap | Next Wave | +0.62 | 54% |
| flexi_cap | Traditional replica | +0.02 | 39% |
| value | Next Wave | +0.31 | 55% |
| value | Traditional replica | +0.63 | 55% |
| large_mid_cap | Next Wave | +0.13 | 48% |
| large_mid_cap | Traditional replica | -0.42 | 47% |
