# Holdout backtest of the Phase 8 model

Written by `validate_holdout.py` from the same run as `holdout.json`. The outcome is the Gini of disposable income. The simple guess is "no change" in A and B, and the mean of the other countries in C.

**No skill shown** (rule: skill if pooled model MAE < baseline MAE in A, B and C). Not run: India (no data for gini_disposable, cash_transfers_gdp); Singapore (no data for gini_disposable, cash_transfers_gdp).

## Fitted

One number per line, the spread of wages. It was chosen to meet the Gini of the fit year, so these years test nothing.

| Test | Country | Fit year | Spread of wages | Limit reached |
| --- | --- | --- | --- | --- |
| A | Brazil | 1998 | 10.000 | at the upper limit |
| A | China | 2003 | 2.249 |  |
| A | France | 1996 | 1.000 | at the lower limit |
| A | Germany | 1978 | 1.000 | at the lower limit |
| A | Japan | 1985 | 1.000 | at the lower limit |
| A | South Korea | 2011 | 1.000 | at the lower limit |
| A | Sweden | 1983 | 1.000 | at the lower limit |
| A | United Kingdom | 1978 | 1.000 | at the lower limit |
| A | United States | 1978 | 1.000 | at the lower limit |
| B | Brazil | 2023 | 9.929 |  |
| B | China | 2022 | 2.353 |  |
| B | France | 2024 | 1.000 | at the lower limit |
| B | Germany | 2023 | 1.000 | at the lower limit |
| B | Japan | 2021 | 1.000 | at the lower limit |
| B | South Korea | 2016 | 1.000 | at the lower limit |
| B | Sweden | 2023 | 1.000 | at the lower limit |
| B | United Kingdom | 2024 | 1.000 | at the lower limit |
| B | United States | 2024 | 1.396 |  |
| C | Brazil | none | 1.000 | at the lower limit |
| C | China | none | 1.000 | at the lower limit |
| C | France | none | 1.239 |  |
| C | Germany | none | 1.240 |  |
| C | Japan | none | 1.227 |  |
| C | South Korea | none | 1.266 |  |
| C | Sweden | none | 1.311 |  |
| C | United Kingdom | none | 1.258 |  |
| C | United States | none | 1.000 | at the lower limit |

## Predicted: mean error

| Test | Country | Years predicted | Model error | Error of the simple guess | Model better | Direction right |
| --- | --- | --- | --- | --- | --- | --- |
| A | Brazil | 4 | 0.014 | 0.060 | yes | 4 of 4 |
| A | China | 4 | 0.026 | 0.010 | no | 3 of 4 |
| A | France | 4 | 0.046 | 0.015 | no | 0 of 4 |
| A | Germany | 4 | 0.069 | 0.024 | no | 1 of 4 |
| A | Japan | 4 | 0.040 | 0.024 | no | 0 of 4 |
| A | South Korea | 4 | 0.027 | 0.023 | no | 4 of 4 |
| A | Sweden | 4 | 0.100 | 0.052 | no | 3 of 4 |
| A | United Kingdom | 4 | 0.029 | 0.089 | yes | 1 of 4 |
| A | United States | 4 | 0.023 | 0.065 | yes | 1 of 4 |
| A | **all** | 36 | **0.041** | **0.040** | 3 of 9 | 17 of 36 |
| B | Brazil | 4 | 0.013 | 0.041 | yes | 3 of 4 |
| B | China | 4 | 0.033 | 0.011 | no | 3 of 4 |
| B | France | 4 | 0.058 | 0.015 | no | 1 of 4 |
| B | Germany | 4 | 0.082 | 0.047 | no | 0 of 4 |
| B | Japan | 4 | 0.056 | 0.018 | no | 0 of 4 |
| B | South Korea | 4 | 0.019 | 0.021 | yes | 3 of 4 |
| B | Sweden | 4 | 0.117 | 0.062 | no | 3 of 4 |
| B | United Kingdom | 4 | 0.049 | 0.032 | no | 1 of 4 |
| B | United States | 4 | 0.075 | 0.041 | no | 0 of 4 |
| B | **all** | 36 | **0.056** | **0.032** | 2 of 9 | 14 of 36 |
| C | Brazil | 1 | 0.162 | 0.167 | yes | 1 of 1 |
| C | China | 1 | 0.072 | 0.113 | yes | 1 of 1 |
| C | France | 1 | 0.048 | 0.072 | yes | 1 of 1 |
| C | Germany | 1 | 0.050 | 0.060 | yes | 1 of 1 |
| C | Japan | 1 | 0.041 | 0.032 | no | 0 of 1 |
| C | South Korea | 1 | 0.073 | 0.015 | no | 0 of 1 |
| C | Sweden | 1 | 0.104 | 0.087 | no | 0 of 1 |
| C | United Kingdom | 1 | 0.065 | 0.044 | no | 0 of 1 |
| C | United States | 1 | 0.026 | 0.031 | yes | 1 of 1 |
| C | **all** | 9 | **0.071** | **0.069** | 5 of 9 | 5 of 9 |

## Predicted, test A, fitted on the first year, later years predicted

| Country | Year | Actual | Model | Simple guess | Model error | Error of the guess |
| --- | --- | --- | --- | --- | --- | --- |
| Brazil | 2004 | 0.565 | 0.564 | 0.596 | 0.001 | 0.031 |
| Brazil | 2011 | 0.529 | 0.556 | 0.596 | 0.027 | 0.067 |
| Brazil | 2017 | 0.533 | 0.536 | 0.596 | 0.003 | 0.063 |
| Brazil | 2023 | 0.515 | 0.540 | 0.596 | 0.025 | 0.081 |
| China | 2008 | 0.491 | 0.510 | 0.479 | 0.019 | 0.012 |
| China | 2012 | 0.474 | 0.505 | 0.479 | 0.031 | 0.005 |
| China | 2017 | 0.467 | 0.495 | 0.479 | 0.028 | 0.012 |
| China | 2022 | 0.467 | 0.494 | 0.479 | 0.027 | 0.012 |
| France | 2003 | 0.280 | 0.349 | 0.279 | 0.069 | 0.001 |
| France | 2010 | 0.303 | 0.343 | 0.279 | 0.040 | 0.024 |
| France | 2017 | 0.289 | 0.335 | 0.279 | 0.046 | 0.010 |
| France | 2024 | 0.302 | 0.331 | 0.279 | 0.029 | 0.023 |
| Germany | 1989 | 0.252 | 0.350 | 0.263 | 0.097 | 0.011 |
| Germany | 2000 | 0.256 | 0.354 | 0.263 | 0.098 | 0.007 |
| Germany | 2012 | 0.290 | 0.350 | 0.263 | 0.059 | 0.028 |
| Germany | 2023 | 0.313 | 0.334 | 0.263 | 0.021 | 0.050 |
| Japan | 1995 | 0.323 | 0.375 | 0.304 | 0.052 | 0.019 |
| Japan | 2003 | 0.321 | 0.379 | 0.304 | 0.058 | 0.017 |
| Japan | 2012 | 0.330 | 0.366 | 0.304 | 0.036 | 0.026 |
| Japan | 2021 | 0.338 | 0.350 | 0.304 | 0.012 | 0.034 |
| South Korea | 2012 | 0.383 | 0.393 | 0.387 | 0.009 | 0.004 |
| South Korea | 2013 | 0.370 | 0.392 | 0.387 | 0.022 | 0.017 |
| South Korea | 2015 | 0.350 | 0.389 | 0.387 | 0.039 | 0.037 |
| South Korea | 2016 | 0.353 | 0.389 | 0.387 | 0.036 | 0.034 |
| Sweden | 1991 | 0.209 | 0.319 | 0.198 | 0.110 | 0.011 |
| Sweden | 2004 | 0.234 | 0.346 | 0.198 | 0.112 | 0.036 |
| Sweden | 2013 | 0.267 | 0.368 | 0.198 | 0.101 | 0.069 |
| Sweden | 2023 | 0.289 | 0.365 | 0.198 | 0.076 | 0.091 |
| United Kingdom | 1989 | 0.327 | 0.378 | 0.250 | 0.051 | 0.077 |
| United Kingdom | 2001 | 0.359 | 0.364 | 0.250 | 0.005 | 0.109 |
| United Kingdom | 2012 | 0.344 | 0.366 | 0.250 | 0.022 | 0.094 |
| United Kingdom | 2024 | 0.327 | 0.364 | 0.250 | 0.037 | 0.077 |
| United States | 1989 | 0.347 | 0.385 | 0.310 | 0.037 | 0.037 |
| United States | 2001 | 0.374 | 0.384 | 0.310 | 0.010 | 0.064 |
| United States | 2012 | 0.383 | 0.401 | 0.310 | 0.018 | 0.073 |
| United States | 2024 | 0.394 | 0.368 | 0.310 | 0.026 | 0.084 |

## Predicted, test B, fitted on the last year, earlier years predicted

| Country | Year | Actual | Model | Simple guess | Model error | Error of the guess |
| --- | --- | --- | --- | --- | --- | --- |
| Brazil | 1998 | 0.596 | 0.576 | 0.515 | 0.020 | 0.081 |
| Brazil | 2004 | 0.565 | 0.563 | 0.515 | 0.002 | 0.050 |
| Brazil | 2011 | 0.529 | 0.555 | 0.515 | 0.026 | 0.014 |
| Brazil | 2017 | 0.533 | 0.536 | 0.515 | 0.003 | 0.018 |
| China | 2003 | 0.479 | 0.516 | 0.467 | 0.037 | 0.012 |
| China | 2008 | 0.491 | 0.515 | 0.467 | 0.024 | 0.024 |
| China | 2012 | 0.474 | 0.510 | 0.467 | 0.036 | 0.007 |
| China | 2017 | 0.467 | 0.500 | 0.467 | 0.033 | 0.000 |
| France | 1996 | 0.279 | 0.357 | 0.302 | 0.078 | 0.023 |
| France | 2003 | 0.280 | 0.349 | 0.302 | 0.069 | 0.022 |
| France | 2010 | 0.303 | 0.343 | 0.302 | 0.040 | 0.001 |
| France | 2017 | 0.289 | 0.335 | 0.302 | 0.046 | 0.013 |
| Germany | 1978 | 0.263 | 0.335 | 0.313 | 0.072 | 0.050 |
| Germany | 1989 | 0.252 | 0.350 | 0.313 | 0.097 | 0.060 |
| Germany | 2000 | 0.256 | 0.354 | 0.313 | 0.098 | 0.056 |
| Germany | 2012 | 0.290 | 0.350 | 0.313 | 0.059 | 0.022 |
| Japan | 1985 | 0.304 | 0.380 | 0.338 | 0.076 | 0.034 |
| Japan | 1995 | 0.323 | 0.375 | 0.338 | 0.052 | 0.015 |
| Japan | 2003 | 0.321 | 0.379 | 0.338 | 0.058 | 0.017 |
| Japan | 2012 | 0.330 | 0.366 | 0.338 | 0.036 | 0.008 |
| South Korea | 2011 | 0.387 | 0.393 | 0.353 | 0.006 | 0.034 |
| South Korea | 2012 | 0.383 | 0.393 | 0.353 | 0.009 | 0.030 |
| South Korea | 2013 | 0.370 | 0.392 | 0.353 | 0.022 | 0.017 |
| South Korea | 2015 | 0.350 | 0.389 | 0.353 | 0.039 | 0.003 |
| Sweden | 1983 | 0.198 | 0.343 | 0.289 | 0.145 | 0.091 |
| Sweden | 1991 | 0.209 | 0.319 | 0.289 | 0.110 | 0.080 |
| Sweden | 2004 | 0.234 | 0.346 | 0.289 | 0.112 | 0.055 |
| Sweden | 2013 | 0.267 | 0.368 | 0.289 | 0.101 | 0.022 |
| United Kingdom | 1978 | 0.250 | 0.367 | 0.327 | 0.117 | 0.077 |
| United Kingdom | 1989 | 0.327 | 0.378 | 0.327 | 0.051 | 0.000 |
| United Kingdom | 2001 | 0.359 | 0.364 | 0.327 | 0.005 | 0.032 |
| United Kingdom | 2012 | 0.344 | 0.366 | 0.327 | 0.022 | 0.017 |
| United States | 1978 | 0.310 | 0.430 | 0.394 | 0.119 | 0.084 |
| United States | 1989 | 0.347 | 0.427 | 0.394 | 0.080 | 0.047 |
| United States | 2001 | 0.374 | 0.426 | 0.394 | 0.052 | 0.020 |
| United States | 2012 | 0.383 | 0.433 | 0.394 | 0.050 | 0.011 |

## Predicted, test C, fitted on the other eight countries, this country predicted

| Country | Year | Actual | Model | Simple guess | Model error | Error of the guess |
| --- | --- | --- | --- | --- | --- | --- |
| Brazil | 2023 | 0.515 | 0.353 | 0.348 | 0.162 | 0.167 |
| China | 2022 | 0.467 | 0.395 | 0.354 | 0.072 | 0.113 |
| France | 2024 | 0.302 | 0.350 | 0.374 | 0.048 | 0.072 |
| Germany | 2023 | 0.313 | 0.363 | 0.373 | 0.050 | 0.060 |
| Japan | 2021 | 0.338 | 0.379 | 0.370 | 0.041 | 0.032 |
| South Korea | 2016 | 0.353 | 0.426 | 0.368 | 0.073 | 0.015 |
| Sweden | 2023 | 0.289 | 0.393 | 0.376 | 0.104 | 0.087 |
| United Kingdom | 2024 | 0.327 | 0.392 | 0.371 | 0.065 | 0.044 |
| United States | 2024 | 0.394 | 0.368 | 0.363 | 0.026 | 0.031 |
