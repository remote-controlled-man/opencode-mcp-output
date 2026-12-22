# Routing with observed feedback · GPT-5.5

[Protocol and interpretation](feedback.md) · [Session evidence](../evidence/feedback.jsonl)

Totals include calibration and follow-ups, including incorrect answers. Cold USD reprices the same tokens with zero cache credit. Wall time excludes Python server preparation.

| Arm | Exact | Calls | Reads | Input | Cached | Output | Tokens | USD | Cold USD | API s | Wall s | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| eager | 8/8 | 16 | 0 | 179,574 | 102,912 | 312 | 179,886 | 0.444126 | 0.907230 | 47.426 | 52.907 | 5.9275 |
| directory | 6/8 | 20 | 4 | 185,373 | 80,896 | 437 | 185,810 | 0.575943 | 0.939975 | 52.913 | 58.807 | 7.3975 |
| feedback | 8/8 | 17 | 1 | 157,075 | 89,472 | 341 | 157,416 | 0.392981 | 0.795605 | 52.907 | 58.480 | 5.9655 |
| All measured | 22/24 | 53 | 5 | 522,022 | 273,280 | 1,090 | 523,112 | 1.413050 | 2.642810 | 153.246 | 170.194 | 6.3855 |

## Source signals and route decisions

The byte estimate subtracts two directories and 10% of restored JSON from the inline view. The short text file never qualified for a directory. Hit and step refer to the source message in the feedback arm. Later hit pools all subsequent inputs in that session.

| Task | Inline B | Directory B | Saving B | Hit | Step ms | Later hit | Size only | Feedback |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| ocr-en | 7603 | 947 | 4713 | 0.0% | 3626 | 59.1% | eager | eager |
| pdf-three | 7877 | 2774 | 806 | 18.2% | 2595 | 84.2% | eager | eager |
| word-en | 2486 | 86 | 2065 | 67.4% | 2105 | 78.1% | eager | eager |
| ocr-zh | 3300 | 1062 | 733 | 44.9% | 4801 | 81.7% | eager | eager |
| pdf-limited | 3686 | 2910 | -2815 | 0.0% | 2077 | 73.9% | eager | eager |
| read-zh | 1257 | — | — | 16.5% | 2478 | 88.9% | eager | eager |
| pdf-open | 46395 | 2777 | 31733 | 94.5% | 2158 | 15.9% | eager | directory |
| pdf-late | 123465 | 2777 | 93629 | 98.1% | 3449 | 56.3% | directory | directory |

## Matched route replay

These estimates reuse one **entire measured control** per task, including its own cache hits, answer and time. Both rules use the same control when they agree. No extra requests.

| Rule | Exact | Calls | Reads | Input | Cached | Output | Tokens | USD | Cold USD | API s | Wall s | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Size only | 7/8 | 17 | 1 | 165,657 | 113,920 | 352 | 166,009 | 0.326205 | 0.838845 | 50.467 | 55.976 | 6.6660 |
| Feedback routes | 7/8 | 17 | 1 | 156,554 | 107,520 | 352 | 156,906 | 0.309490 | 0.793330 | 47.582 | 53.095 | 6.0920 |

## All sessions in execution order

Read refers to the local reader. Source USD includes just the calibration request. Total USD and wall time include the entire trial.

| Task | Arm | Delivery | Read | Exact | Source hit | Source ms | Source USD | Input | Cached | Output | Total USD | Wall s |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | eager | eager | initial | yes | 0.0% | 3216 | 0.029360 | 13989 | 4864 | 35 | 0.049107 | 7.698 |
| ocr-en | directory | directory | initial | yes | 0.0% | 4378 | 0.029360 | 11971 | 0 | 35 | 0.060905 | 8.089 |
| ocr-en | feedback | eager | initial | yes | 0.0% | 3626 | 0.029360 | 13997 | 4864 | 35 | 0.049147 | 7.555 |
| pdf-three | eager | eager | initial | yes | 16.9% | 2709 | 0.045321 | 22884 | 11776 | 36 | 0.062508 | 5.634 |
| pdf-three | feedback | eager | initial | yes | 18.2% | 2595 | 0.044745 | 22884 | 12288 | 36 | 0.060204 | 6.168 |
| pdf-three | directory | directory | full | yes | 16.9% | 2766 | 0.045321 | 36419 | 14592 | 71 | 0.118561 | 8.639 |
| word-en | directory | directory | initial | no | 67.4% | 2638 | 0.011895 | 11552 | 3840 | 28 | 0.041320 | 5.606 |
| word-en | eager | eager | initial | yes | 85.4% | 2404 | 0.007287 | 11927 | 9728 | 46 | 0.017239 | 5.534 |
| word-en | feedback | eager | initial | yes | 67.4% | 2105 | 0.011895 | 11927 | 8704 | 46 | 0.021847 | 4.630 |
| ocr-zh | directory | directory | full | yes | 0.0% | 2522 | 0.043300 | 28063 | 9728 | 97 | 0.099449 | 8.547 |
| ocr-zh | feedback | eager | initial | yes | 44.9% | 4801 | 0.026020 | 18266 | 11776 | 62 | 0.040198 | 10.311 |
| ocr-zh | eager | eager | initial | yes | 92.7% | 2171 | 0.007588 | 18258 | 15872 | 62 | 0.021726 | 5.465 |
| pdf-limited | feedback | eager | initial | yes | 0.0% | 2077 | 0.029220 | 12298 | 4864 | 45 | 0.040952 | 4.350 |
| pdf-limited | eager | eager | initial | yes | 85.2% | 1951 | 0.007332 | 12298 | 9728 | 45 | 0.019064 | 5.130 |
| pdf-limited | directory | directory | full | yes | 0.0% | 1792 | 0.029220 | 20170 | 6400 | 78 | 0.074390 | 6.706 |
| read-zh | feedback | eager | initial | yes | 16.5% | 2478 | 0.046671 | 22070 | 11776 | 34 | 0.058378 | 5.549 |
| read-zh | directory | eager | initial | yes | 16.5% | 2297 | 0.046671 | 22070 | 11776 | 34 | 0.058378 | 5.380 |
| read-zh | eager | eager | initial | yes | 92.1% | 4723 | 0.009807 | 22070 | 20992 | 34 | 0.016906 | 7.794 |
| pdf-open | eager | eager | initial | yes | 0.0% | 6263 | 0.053235 | 30977 | 9984 | 27 | 0.110767 | 9.431 |
| pdf-open | directory | directory | initial | yes | 17.0% | 2900 | 0.045171 | 21874 | 3584 | 27 | 0.094052 | 6.550 |
| pdf-open | feedback | directory | initial | yes | 94.5% | 2158 | 0.008307 | 21874 | 11776 | 27 | 0.057188 | 5.763 |
| pdf-late | eager | eager | initial | yes | 94.5% | 2434 | 0.008307 | 47171 | 19968 | 27 | 0.146809 | 6.221 |
| pdf-late | feedback | directory | field | yes | 98.1% | 3449 | 0.006339 | 33759 | 23424 | 56 | 0.065067 | 14.154 |
| pdf-late | directory | directory | invalid root range | no | 94.5% | 2794 | 0.008307 | 33254 | 30976 | 67 | 0.028888 | 9.290 |

## Sensitivity on the previous 30 page tasks

Each source signal is applied to the whole [earlier grid](live.md) with known read shares. Values are **mean totals per grid** over 24 scenarios. Only earlier measured answers, tokens, charges and times are used. This adds no new model observations.

| Ceiling | Exact / 30 | Reads | Tokens | USD | Wall s |
| --- | ---: | ---: | ---: | ---: | ---: |
| Size only | 29.00 | 9.00 | 965,505 | 3.953191 | 158.507 |
| 2000 ms | 29.04 | 1.29 | 1,255,922 | 5.593958 | 144.490 |
| 4000 ms | 29.29 | 14.00 | 1,015,862 | 4.020636 | 175.312 |
| 6000 ms | 29.33 | 16.04 | 976,027 | 3.762151 | 180.203 |
