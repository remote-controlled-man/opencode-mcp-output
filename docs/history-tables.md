# Document reuse · three consecutive questions

[Study 14](history.md) · [Session records](../evidence/history.jsonl)

## End to end

Sources counts fresh MCP calls. Repeats counts new results replaced with a reference. Reads includes failed reads. Calls counts model responses. Tokens include input and output. Hit is cached input over all input. USD uses reported usage at standard rates. Time sums question latencies, including recovery. Median and nearest-rank P90 are per question. Elapsed also includes local prestart and shutdown and is available for whole dialogues. All times are seconds. Misses count. Above marking floor excludes the short Filesystem result. [Accounting and interruptions](history.md#accounting).

| Sample | Arm | Exact | Sources | Repeats | Reads | Failed | Calls | Tokens | Hit | USD | Time | Median | P90 | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | eager | 36/36 | 36 | 0 | 0 | 0 | 72 | 953,138 | 80.20% | 1.353499 | 216.401 | 5.6500 | 7.755 | 266.157 |
| All | stable | 36/36 | 36 | 0 | 0 | 0 | 72 | 768,081 | 84.25% | 0.956406 | 214.258 | 5.6495 | 7.837 | 263.699 |
| All | reuse | 36/36 | 36 | 15 | 2 | 2 | 74 | 727,632 | 85.23% | 0.877622 | 208.638 | 5.6120 | 7.229 | 258.293 |
| All | snapshot | 34/36 | 12 | 0 | 1 | 0 | 49 | 470,868 | 84.66% | 0.579680 | 147.610 | 3.4725 | 6.330 | 197.199 |
| Above marking floor | eager | 27/27 | 27 | 0 | 0 | 0 | 54 | 746,342 | 76.84% | 1.171459 | 166.036 | 5.6610 | 8.696 | 214.700 |
| Above marking floor | stable | 27/27 | 27 | 0 | 0 | 0 | 54 | 558,657 | 82.36% | 0.743370 | 167.295 | 5.6950 | 8.442 | 215.801 |
| Above marking floor | reuse | 27/27 | 27 | 15 | 2 | 2 | 56 | 518,208 | 82.35% | 0.693386 | 156.160 | 5.6240 | 7.229 | 204.827 |
| Above marking floor | snapshot | 25/27 | 9 | 0 | 1 | 0 | 37 | 334,788 | 85.16% | 0.405416 | 112.996 | 3.5040 | 6.654 | 161.495 |
| ocr-en | eager | 9/9 | 9 | 0 | 0 | 0 | 18 | 171,140 | 72.96% | 0.300976 | 56.980 | 5.8010 | 9.840 | 73.141 |
| ocr-en | stable | 9/9 | 9 | 0 | 0 | 0 | 18 | 173,637 | 72.50% | 0.308853 | 58.092 | 6.3520 | 8.442 | 74.207 |
| ocr-en | reuse | 9/9 | 9 | 6 | 2 | 2 | 20 | 162,734 | 80.63% | 0.232647 | 54.860 | 5.6240 | 7.454 | 71.070 |
| ocr-en | snapshot | 9/9 | 3 | 0 | 0 | 0 | 12 | 93,672 | 74.47% | 0.159216 | 32.537 | 2.7120 | 6.330 | 48.752 |
| pdf-depot | eager | 9/9 | 9 | 0 | 0 | 0 | 18 | 407,265 | 76.57% | 0.639390 | 61.738 | 6.8650 | 9.133 | 77.970 |
| pdf-depot | stable | 9/9 | 9 | 0 | 0 | 0 | 18 | 214,455 | 90.82% | 0.202380 | 55.775 | 5.6320 | 10.068 | 71.948 |
| pdf-depot | reuse | 9/9 | 9 | 3 | 0 | 0 | 18 | 212,540 | 89.89% | 0.209509 | 52.765 | 5.6540 | 7.229 | 69.049 |
| pdf-depot | snapshot | 7/9 | 3 | 0 | 1 | 0 | 13 | 148,953 | 90.42% | 0.143789 | 46.859 | 5.4720 | 7.492 | 62.920 |
| word-stock | eager | 9/9 | 9 | 0 | 0 | 0 | 18 | 167,937 | 81.44% | 0.231093 | 47.318 | 4.9880 | 6.514 | 63.589 |
| word-stock | stable | 9/9 | 9 | 0 | 0 | 0 | 18 | 170,565 | 81.76% | 0.232137 | 53.428 | 5.1850 | 8.529 | 69.646 |
| word-stock | reuse | 9/9 | 9 | 6 | 0 | 0 | 18 | 142,934 | 73.11% | 0.251230 | 48.535 | 5.3120 | 6.582 | 64.708 |
| word-stock | snapshot | 9/9 | 3 | 0 | 0 | 0 | 12 | 92,163 | 87.51% | 0.102411 | 33.600 | 3.4410 | 5.884 | 49.823 |
| read-zh | eager | 9/9 | 9 | 0 | 0 | 0 | 18 | 206,796 | 92.34% | 0.182040 | 50.365 | 5.2300 | 7.606 | 51.457 |
| read-zh | stable | 9/9 | 9 | 0 | 0 | 0 | 18 | 209,424 | 89.28% | 0.213036 | 46.963 | 4.9480 | 6.198 | 47.898 |
| read-zh | reuse | 9/9 | 9 | 0 | 0 | 0 | 18 | 209,424 | 92.34% | 0.184236 | 52.478 | 5.5970 | 7.443 | 53.466 |
| read-zh | snapshot | 9/9 | 3 | 0 | 0 | 0 | 12 | 136,080 | 83.44% | 0.174264 | 34.614 | 3.1490 | 5.810 | 35.704 |
| Round 1 | eager | 12/12 | 12 | 0 | 0 | 0 | 24 | 317,806 | 79.30% | 0.464113 | 78.184 | 6.0970 | 9.133 | 94.947 |
| Round 1 | stable | 12/12 | 12 | 0 | 0 | 0 | 24 | 256,081 | 80.43% | 0.362848 | 71.993 | 5.6855 | 8.442 | 88.694 |
| Round 1 | reuse | 12/12 | 12 | 5 | 1 | 1 | 25 | 245,597 | 83.62% | 0.314333 | 75.053 | 6.0130 | 7.443 | 91.723 |
| Round 1 | snapshot | 11/12 | 4 | 0 | 0 | 0 | 16 | 152,659 | 72.96% | 0.268001 | 48.698 | 3.4725 | 6.330 | 65.245 |
| Round 2 | eager | 12/12 | 12 | 0 | 0 | 0 | 24 | 317,691 | 76.95% | 0.497522 | 72.277 | 5.6585 | 7.606 | 88.772 |
| Round 2 | stable | 12/12 | 12 | 0 | 0 | 0 | 24 | 255,973 | 85.37% | 0.305860 | 69.595 | 5.2050 | 6.895 | 85.938 |
| Round 2 | reuse | 12/12 | 12 | 5 | 1 | 1 | 25 | 245,382 | 88.08% | 0.264749 | 69.246 | 5.7310 | 6.582 | 85.738 |
| Round 2 | snapshot | 12/12 | 4 | 0 | 1 | 0 | 17 | 165,595 | 87.94% | 0.179839 | 52.876 | 3.7955 | 6.654 | 69.369 |
| Round 3 | eager | 12/12 | 12 | 0 | 0 | 0 | 24 | 317,641 | 84.35% | 0.391864 | 65.940 | 5.1785 | 6.514 | 82.438 |
| Round 3 | stable | 12/12 | 12 | 0 | 0 | 0 | 24 | 256,027 | 86.95% | 0.287698 | 72.670 | 5.8985 | 7.137 | 89.067 |
| Round 3 | reuse | 12/12 | 12 | 5 | 0 | 0 | 24 | 236,653 | 83.95% | 0.298540 | 64.339 | 5.3305 | 5.944 | 80.832 |
| Round 3 | snapshot | 11/12 | 4 | 0 | 0 | 0 | 16 | 152,614 | 92.81% | 0.131840 | 46.036 | 3.0350 | 5.810 | 62.585 |
| First | eager | 12/12 | 12 | 0 | 0 | 0 | 24 | 237,677 | 61.16% | 0.543376 | 74.290 | 5.5395 | 9.133 | — |
| First | stable | 12/12 | 12 | 0 | 0 | 0 | 24 | 219,398 | 74.85% | 0.367309 | 68.242 | 5.6855 | 6.742 | — |
| First | reuse | 12/12 | 12 | 0 | 0 | 0 | 24 | 219,389 | 68.25% | 0.432352 | 66.475 | 5.4235 | 6.119 | — |
| First | snapshot | 12/12 | 12 | 0 | 0 | 0 | 24 | 219,407 | 79.17% | 0.324730 | 69.437 | 5.5365 | 7.427 | — |
| Second | eager | 12/12 | 12 | 0 | 0 | 0 | 24 | 317,727 | 85.69% | 0.372660 | 75.605 | 6.2440 | 7.606 | — |
| Second | stable | 12/12 | 12 | 0 | 0 | 0 | 24 | 256,017 | 88.81% | 0.266286 | 69.209 | 5.3005 | 7.137 | — |
| Second | reuse | 12/12 | 12 | 6 | 2 | 2 | 26 | 259,199 | 93.48% | 0.217305 | 73.016 | 5.7390 | 7.449 | — |
| Second | snapshot | 10/12 | 0 | 0 | 1 | 0 | 13 | 131,297 | 84.16% | 0.164673 | 41.858 | 2.8360 | 5.896 | — |
| Third | eager | 12/12 | 12 | 0 | 0 | 0 | 24 | 397,734 | 87.19% | 0.437463 | 66.506 | 5.5155 | 6.865 | — |
| Third | stable | 12/12 | 12 | 0 | 0 | 0 | 24 | 292,666 | 87.31% | 0.322811 | 76.807 | 5.6495 | 8.529 | — |
| Third | reuse | 12/12 | 12 | 9 | 0 | 0 | 24 | 249,044 | 91.60% | 0.227965 | 69.147 | 5.7185 | 6.582 | — |
| Third | snapshot | 12/12 | 0 | 0 | 0 | 0 | 12 | 120,164 | 95.24% | 0.090277 | 36.315 | 2.8935 | 3.683 | — |
| Follow-ups | eager | 24/24 | 24 | 0 | 0 | 0 | 48 | 715,461 | 86.52% | 0.810123 | 142.111 | 5.6500 | 7.606 | — |
| Follow-ups | stable | 24/24 | 24 | 0 | 0 | 0 | 48 | 548,683 | 88.01% | 0.589097 | 146.016 | 5.6025 | 8.442 | — |
| Follow-ups | reuse | 24/24 | 24 | 15 | 2 | 2 | 50 | 508,243 | 92.56% | 0.445270 | 142.163 | 5.7185 | 7.443 | — |
| Follow-ups | snapshot | 22/24 | 0 | 0 | 1 | 0 | 25 | 251,461 | 89.46% | 0.254950 | 78.173 | 2.8680 | 4.527 | — |

## Input and recovery

Cold USD reprices all tokens with no discount. Tail covers the answer request after a read including its output. Tail time also includes executing the read. All tails are included in the totals.

| Arm | Input | Cached | Output | Cold USD | API s | Tail tokens | Tail USD | Tail s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| eager | 952,169 | 763,648 | 969 | 4.789915 | 189.093 | 0 | 0.000000 | 0.000 |
| stable | 767,112 | 646,272 | 969 | 3.864630 | 187.080 | 0 | 0.000000 | 0.000 |
| reuse | 726,586 | 619,264 | 1,046 | 3.664310 | 181.808 | 17,157 | 0.015111 | 4.170 |
| snapshot | 470,200 | 398,080 | 668 | 2.371040 | 126.238 | 12,236 | 0.011894 | 2.592 |

## Paired dialogues

First arm minus second, matched by document and round. Count strict wins across whole dialogues. Both means cheaper and faster. Three also requires fewer tokens. Correct pairs have six exact answers. Qualified counts three-way wins within those correct pairs.

| Sample | Pair | N | Δ exact | Δ tokens | Δ USD | Δ time s | Cheaper | Faster | Both | Three | Correct pairs | Qualified |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | stable − eager | 12 | +0 | -185,057 | -0.397093 | -2.143 | 5 | 4 | 1 | 1 | 12 | 1 |
| All | reuse − eager | 12 | +0 | -225,506 | -0.475877 | -7.763 | 9 | 6 | 5 | 3 | 12 | 3 |
| All | reuse − stable | 12 | +0 | -40,449 | -0.078784 | -5.620 | 7 | 8 | 5 | 4 | 12 | 4 |
| All | snapshot − eager | 12 | -2 | -482,270 | -0.773819 | -68.791 | 11 | 12 | 11 | 11 | 10 | 9 |
| All | snapshot − stable | 12 | -2 | -297,213 | -0.376726 | -66.648 | 11 | 12 | 11 | 11 | 10 | 9 |
| All | snapshot − reuse | 12 | -2 | -256,764 | -0.297942 | -61.028 | 11 | 11 | 10 | 10 | 10 | 8 |
| Above marking floor | stable − eager | 9 | +0 | -187,685 | -0.428089 | +1.259 | 5 | 2 | 1 | 1 | 9 | 1 |
| Above marking floor | reuse − eager | 9 | +0 | -228,134 | -0.478073 | -9.876 | 8 | 5 | 4 | 3 | 9 | 3 |
| Above marking floor | reuse − stable | 9 | +0 | -40,449 | -0.049984 | -11.135 | 5 | 7 | 4 | 4 | 9 | 4 |
| Above marking floor | snapshot − eager | 9 | -2 | -411,554 | -0.766043 | -53.040 | 9 | 9 | 9 | 9 | 7 | 7 |
| Above marking floor | snapshot − stable | 9 | -2 | -223,869 | -0.337954 | -54.299 | 9 | 9 | 9 | 9 | 7 | 7 |
| Above marking floor | snapshot − reuse | 9 | -2 | -183,420 | -0.287970 | -43.164 | 9 | 8 | 8 | 8 | 7 | 6 |
| ocr-en | stable − eager | 3 | +0 | +2,497 | +0.007877 | +1.112 | 1 | 1 | 0 | 0 | 3 | 0 |
| ocr-en | reuse − eager | 3 | +0 | -8,406 | -0.068329 | -2.120 | 3 | 1 | 1 | 0 | 3 | 0 |
| ocr-en | reuse − stable | 3 | +0 | -10,903 | -0.076206 | -3.232 | 3 | 3 | 3 | 3 | 3 | 3 |
| ocr-en | snapshot − eager | 3 | +0 | -77,468 | -0.141760 | -24.443 | 3 | 3 | 3 | 3 | 3 | 3 |
| ocr-en | snapshot − stable | 3 | +0 | -79,965 | -0.149637 | -25.555 | 3 | 3 | 3 | 3 | 3 | 3 |
| ocr-en | snapshot − reuse | 3 | +0 | -69,062 | -0.073431 | -22.323 | 3 | 3 | 3 | 3 | 3 | 3 |
| pdf-depot | stable − eager | 3 | +0 | -192,810 | -0.437010 | -5.963 | 3 | 1 | 1 | 1 | 3 | 1 |
| pdf-depot | reuse − eager | 3 | +0 | -194,725 | -0.429881 | -8.973 | 3 | 3 | 3 | 3 | 3 | 3 |
| pdf-depot | reuse − stable | 3 | +0 | -1,915 | +0.007129 | -3.010 | 1 | 2 | 0 | 0 | 3 | 0 |
| pdf-depot | snapshot − eager | 3 | -2 | -258,312 | -0.495601 | -14.879 | 3 | 3 | 3 | 3 | 1 | 1 |
| pdf-depot | snapshot − stable | 3 | -2 | -65,502 | -0.058591 | -8.916 | 3 | 3 | 3 | 3 | 1 | 1 |
| pdf-depot | snapshot − reuse | 3 | -2 | -63,587 | -0.065720 | -5.906 | 3 | 2 | 2 | 2 | 1 | 0 |
| word-stock | stable − eager | 3 | +0 | +2,628 | +0.001044 | +6.110 | 1 | 0 | 0 | 0 | 3 | 0 |
| word-stock | reuse − eager | 3 | +0 | -25,003 | +0.020137 | +1.217 | 2 | 1 | 0 | 0 | 3 | 0 |
| word-stock | reuse − stable | 3 | +0 | -27,631 | +0.019093 | -4.893 | 1 | 2 | 1 | 1 | 3 | 1 |
| word-stock | snapshot − eager | 3 | +0 | -75,774 | -0.128682 | -13.718 | 3 | 3 | 3 | 3 | 3 | 3 |
| word-stock | snapshot − stable | 3 | +0 | -78,402 | -0.129726 | -19.828 | 3 | 3 | 3 | 3 | 3 | 3 |
| word-stock | snapshot − reuse | 3 | +0 | -50,771 | -0.148819 | -14.935 | 3 | 3 | 3 | 3 | 3 | 3 |
| read-zh | stable − eager | 3 | +0 | +2,628 | +0.030996 | -3.402 | 0 | 2 | 0 | 0 | 3 | 0 |
| read-zh | reuse − eager | 3 | +0 | +2,628 | +0.002196 | +2.113 | 1 | 1 | 1 | 0 | 3 | 0 |
| read-zh | reuse − stable | 3 | +0 | +0 | -0.028800 | +5.515 | 2 | 1 | 1 | 0 | 3 | 0 |
| read-zh | snapshot − eager | 3 | +0 | -70,716 | -0.007776 | -15.751 | 2 | 3 | 2 | 2 | 3 | 2 |
| read-zh | snapshot − stable | 3 | +0 | -73,344 | -0.038772 | -12.349 | 2 | 3 | 2 | 2 | 3 | 2 |
| read-zh | snapshot − reuse | 3 | +0 | -73,344 | -0.009972 | -17.864 | 2 | 3 | 2 | 2 | 3 | 2 |
| Round 1 | stable − eager | 4 | +0 | -61,725 | -0.101265 | -6.191 | 1 | 3 | 1 | 1 | 4 | 1 |
| Round 1 | reuse − eager | 4 | +0 | -72,209 | -0.149780 | -3.131 | 3 | 2 | 2 | 1 | 4 | 1 |
| Round 1 | reuse − stable | 4 | +0 | -10,484 | -0.048515 | +3.060 | 3 | 2 | 2 | 2 | 4 | 2 |
| Round 1 | snapshot − eager | 4 | -1 | -165,147 | -0.196112 | -29.486 | 3 | 4 | 3 | 3 | 3 | 2 |
| Round 1 | snapshot − stable | 4 | -1 | -103,422 | -0.094847 | -23.295 | 3 | 4 | 3 | 3 | 3 | 2 |
| Round 1 | snapshot − reuse | 4 | -1 | -92,938 | -0.046332 | -26.355 | 3 | 4 | 3 | 3 | 3 | 2 |
| Round 2 | stable − eager | 4 | +0 | -61,718 | -0.191662 | -2.682 | 3 | 1 | 0 | 0 | 4 | 0 |
| Round 2 | reuse − eager | 4 | +0 | -72,309 | -0.232773 | -3.031 | 4 | 2 | 2 | 1 | 4 | 1 |
| Round 2 | reuse − stable | 4 | +0 | -10,591 | -0.041111 | -0.349 | 2 | 2 | 1 | 1 | 4 | 1 |
| Round 2 | snapshot − eager | 4 | +0 | -152,096 | -0.317683 | -19.401 | 4 | 4 | 4 | 4 | 4 | 4 |
| Round 2 | snapshot − stable | 4 | +0 | -90,378 | -0.126021 | -16.719 | 4 | 4 | 4 | 4 | 4 | 4 |
| Round 2 | snapshot − reuse | 4 | +0 | -79,787 | -0.084910 | -16.370 | 4 | 3 | 3 | 3 | 4 | 3 |
| Round 3 | stable − eager | 4 | +0 | -61,614 | -0.104166 | +6.730 | 1 | 0 | 0 | 0 | 4 | 0 |
| Round 3 | reuse − eager | 4 | +0 | -80,988 | -0.093324 | -1.601 | 2 | 2 | 1 | 1 | 4 | 1 |
| Round 3 | reuse − stable | 4 | +0 | -19,374 | +0.010842 | -8.331 | 2 | 4 | 2 | 1 | 4 | 1 |
| Round 3 | snapshot − eager | 4 | -1 | -165,027 | -0.260024 | -19.904 | 4 | 4 | 4 | 4 | 3 | 3 |
| Round 3 | snapshot − stable | 4 | -1 | -103,413 | -0.155858 | -26.634 | 4 | 4 | 4 | 4 | 3 | 3 |
| Round 3 | snapshot − reuse | 4 | -1 | -84,039 | -0.166700 | -18.303 | 4 | 4 | 4 | 4 | 3 | 3 |

## Questions in measured order

Snapshot indicates no new source. Repeat indicates an earlier visible match after a fresh call.

| Dialogue | Q | Delivery | Exact | Reads | Failed | Calls | Input | Cached | Output | USD | Time s |
| --- | ---: | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.ocr-en.eager | 1 | inline | yes | 0 | 0 | 2 | 14,035 | 6,528 | 28 | 0.041639 | 9.840 |
| 1.ocr-en.eager | 2 | inline | yes | 0 | 0 | 2 | 19,023 | 15,744 | 29 | 0.025137 | 6.585 |
| 1.ocr-en.eager | 3 | inline | yes | 0 | 0 | 2 | 23,998 | 19,840 | 27 | 0.031520 | 5.524 |
| 1.ocr-en.stable | 1 | inline | yes | 0 | 0 | 2 | 14,311 | 5,504 | 28 | 0.047627 | 5.695 |
| 1.ocr-en.stable | 2 | inline | yes | 0 | 0 | 2 | 19,284 | 15,744 | 29 | 0.026442 | 8.442 |
| 1.ocr-en.stable | 3 | inline | yes | 0 | 0 | 2 | 24,252 | 19,840 | 27 | 0.032790 | 5.913 |
| 1.ocr-en.snapshot | 1 | inline | yes | 0 | 0 | 2 | 14,317 | 5,504 | 28 | 0.047657 | 6.330 |
| 1.ocr-en.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 8,420 | 7,936 | 15 | 0.006838 | 2.646 |
| 1.ocr-en.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 8,459 | 7,936 | 13 | 0.006973 | 2.284 |
| 1.ocr-en.reuse | 1 | inline | yes | 0 | 0 | 2 | 14,326 | 5,504 | 28 | 0.047702 | 5.624 |
| 1.ocr-en.reuse | 2 | repeat | yes | 1 | 1 | 3 | 25,523 | 23,680 | 70 | 0.023155 | 7.449 |
| 1.ocr-en.reuse | 3 | repeat | yes | 0 | 0 | 2 | 17,326 | 15,744 | 27 | 0.016592 | 5.600 |
| 1.pdf-depot.stable | 1 | preview | yes | 0 | 0 | 2 | 22,221 | 17,792 | 28 | 0.031881 | 5.676 |
| 1.pdf-depot.stable | 2 | preview | yes | 0 | 0 | 2 | 23,806 | 21,888 | 24 | 0.021254 | 5.352 |
| 1.pdf-depot.stable | 3 | preview | yes | 0 | 0 | 2 | 25,385 | 23,936 | 23 | 0.019903 | 5.573 |
| 1.pdf-depot.reuse | 1 | preview | yes | 0 | 0 | 2 | 22,219 | 17,792 | 28 | 0.031871 | 5.447 |
| 1.pdf-depot.reuse | 2 | preview | yes | 0 | 0 | 2 | 23,801 | 21,888 | 24 | 0.021229 | 7.229 |
| 1.pdf-depot.reuse | 3 | repeat | yes | 0 | 0 | 2 | 24,749 | 23,936 | 23 | 0.016723 | 6.738 |
| 1.pdf-depot.eager | 1 | inline | yes | 0 | 0 | 2 | 29,174 | 17,792 | 28 | 0.066646 | 9.133 |
| 1.pdf-depot.eager | 2 | inline | yes | 0 | 0 | 2 | 45,228 | 36,224 | 24 | 0.063852 | 6.311 |
| 1.pdf-depot.eager | 3 | inline | yes | 0 | 0 | 2 | 61,278 | 52,608 | 23 | 0.070344 | 7.755 |
| 1.pdf-depot.snapshot | 1 | preview | yes | 0 | 0 | 2 | 22,220 | 19,840 | 28 | 0.022660 | 7.492 |
| 1.pdf-depot.snapshot | 2 | snapshot | no | 0 | 0 | 1 | 11,516 | 7,936 | 9 | 0.022138 | 3.504 |
| 1.pdf-depot.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 11,544 | 11,008 | 9 | 0.008454 | 4.527 |
| 1.word-stock.reuse | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 5,504 | 24 | 0.046427 | 5.085 |
| 1.word-stock.reuse | 2 | repeat | yes | 0 | 0 | 2 | 16,620 | 15,744 | 27 | 0.013062 | 5.312 |
| 1.word-stock.reuse | 3 | repeat | yes | 0 | 0 | 2 | 16,850 | 15,744 | 29 | 0.014272 | 5.783 |
| 1.word-stock.snapshot | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 5,504 | 24 | 0.046427 | 5.288 |
| 1.word-stock.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 8,270 | 7,936 | 13 | 0.006028 | 2.738 |
| 1.word-stock.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 8,304 | 7,936 | 15 | 0.006258 | 3.441 |
| 1.word-stock.stable | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 3,840 | 24 | 0.053915 | 5.939 |
| 1.word-stock.stable | 2 | inline | yes | 0 | 0 | 2 | 18,923 | 15,744 | 27 | 0.024577 | 5.900 |
| 1.word-stock.stable | 3 | inline | yes | 0 | 0 | 2 | 23,757 | 19,840 | 29 | 0.030375 | 8.529 |
| 1.word-stock.eager | 1 | inline | yes | 0 | 0 | 2 | 13,803 | 6,528 | 24 | 0.040359 | 5.883 |
| 1.word-stock.eager | 2 | inline | yes | 0 | 0 | 2 | 18,631 | 15,744 | 27 | 0.023117 | 5.293 |
| 1.word-stock.eager | 3 | inline | yes | 0 | 0 | 2 | 23,465 | 19,840 | 29 | 0.028915 | 4.988 |
| 1.read-zh.snapshot | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 18,816 | 29 | 0.028218 | 4.763 |
| 1.read-zh.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 11,431 | 0 | 13 | 0.057545 | 2.934 |
| 1.read-zh.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 11,469 | 10,880 | 14 | 0.008805 | 2.751 |
| 1.read-zh.eager | 1 | inline | yes | 0 | 0 | 2 | 22,112 | 16,640 | 29 | 0.036550 | 5.230 |
| 1.read-zh.eager | 2 | inline | yes | 0 | 0 | 2 | 22,950 | 22,144 | 27 | 0.015912 | 6.955 |
| 1.read-zh.eager | 3 | inline | yes | 0 | 0 | 2 | 23,786 | 22,144 | 28 | 0.020122 | 4.687 |
| 1.read-zh.reuse | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 15,744 | 29 | 0.042042 | 7.100 |
| 1.read-zh.reuse | 2 | inline | yes | 0 | 0 | 2 | 23,242 | 21,888 | 27 | 0.018524 | 7.443 |
| 1.read-zh.reuse | 3 | inline | yes | 0 | 0 | 2 | 24,078 | 21,888 | 28 | 0.022734 | 6.243 |
| 1.read-zh.stable | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 17,792 | 29 | 0.032826 | 4.657 |
| 1.read-zh.stable | 2 | inline | yes | 0 | 0 | 2 | 23,242 | 21,888 | 27 | 0.018524 | 4.930 |
| 1.read-zh.stable | 3 | inline | yes | 0 | 0 | 2 | 24,078 | 21,888 | 28 | 0.022734 | 5.387 |
| 2.pdf-depot.reuse | 1 | preview | yes | 0 | 0 | 2 | 22,220 | 17,792 | 28 | 0.031876 | 6.090 |
| 2.pdf-depot.reuse | 2 | preview | yes | 0 | 0 | 2 | 23,804 | 21,888 | 24 | 0.021244 | 5.013 |
| 2.pdf-depot.reuse | 3 | repeat | yes | 0 | 0 | 2 | 24,753 | 23,936 | 23 | 0.016743 | 5.553 |
| 2.pdf-depot.snapshot | 1 | preview | yes | 0 | 0 | 2 | 22,220 | 19,840 | 28 | 0.022660 | 7.427 |
| 2.pdf-depot.snapshot | 2 | snapshot | yes | 1 | 0 | 2 | 23,742 | 22,016 | 47 | 0.021048 | 6.654 |
| 2.pdf-depot.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 12,255 | 12,032 | 9 | 0.007401 | 2.802 |
| 2.pdf-depot.stable | 1 | preview | yes | 0 | 0 | 2 | 22,220 | 18,432 | 28 | 0.028996 | 5.431 |
| 2.pdf-depot.stable | 2 | preview | yes | 0 | 0 | 2 | 23,806 | 22,656 | 24 | 0.017798 | 6.004 |
| 2.pdf-depot.stable | 3 | preview | yes | 0 | 0 | 2 | 25,387 | 24,192 | 23 | 0.018761 | 10.068 |
| 2.pdf-depot.eager | 1 | inline | yes | 0 | 0 | 2 | 29,174 | 9,600 | 28 | 0.103510 | 7.143 |
| 2.pdf-depot.eager | 2 | inline | yes | 0 | 0 | 2 | 45,228 | 36,224 | 24 | 0.063852 | 8.696 |
| 2.pdf-depot.eager | 3 | inline | yes | 0 | 0 | 2 | 61,278 | 52,608 | 23 | 0.070344 | 5.507 |
| 2.word-stock.snapshot | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 13,696 | 24 | 0.009563 | 5.884 |
| 2.word-stock.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 8,270 | 7,936 | 13 | 0.006028 | 2.515 |
| 2.word-stock.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 8,304 | 7,936 | 15 | 0.006258 | 3.683 |
| 2.word-stock.eager | 1 | inline | yes | 0 | 0 | 2 | 13,803 | 6,528 | 24 | 0.040359 | 4.943 |
| 2.word-stock.eager | 2 | inline | yes | 0 | 0 | 2 | 18,631 | 15,744 | 27 | 0.023117 | 5.486 |
| 2.word-stock.eager | 3 | inline | yes | 0 | 0 | 2 | 23,465 | 19,840 | 29 | 0.028915 | 4.699 |
| 2.word-stock.reuse | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 4,736 | 24 | 0.049883 | 6.119 |
| 2.word-stock.reuse | 2 | repeat | yes | 0 | 0 | 2 | 16,621 | 15,488 | 27 | 0.014219 | 5.881 |
| 2.word-stock.reuse | 3 | repeat | yes | 0 | 0 | 2 | 16,852 | 16,256 | 29 | 0.011978 | 6.582 |
| 2.word-stock.stable | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 13,696 | 24 | 0.009563 | 4.981 |
| 2.word-stock.stable | 2 | inline | yes | 0 | 0 | 2 | 18,923 | 15,744 | 27 | 0.024577 | 4.990 |
| 2.word-stock.stable | 3 | inline | yes | 0 | 0 | 2 | 23,757 | 19,840 | 29 | 0.030375 | 5.161 |
| 2.read-zh.eager | 1 | inline | yes | 0 | 0 | 2 | 22,112 | 17,792 | 29 | 0.031366 | 5.701 |
| 2.read-zh.eager | 2 | inline | yes | 0 | 0 | 2 | 22,950 | 21,888 | 27 | 0.017064 | 7.606 |
| 2.read-zh.eager | 3 | inline | yes | 0 | 0 | 2 | 23,786 | 21,888 | 28 | 0.021274 | 5.656 |
| 2.read-zh.stable | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 17,792 | 29 | 0.032826 | 4.613 |
| 2.read-zh.stable | 2 | inline | yes | 0 | 0 | 2 | 23,242 | 21,888 | 27 | 0.018524 | 4.903 |
| 2.read-zh.stable | 3 | inline | yes | 0 | 0 | 2 | 24,078 | 18,816 | 28 | 0.036558 | 4.948 |
| 2.read-zh.snapshot | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 17,792 | 29 | 0.032826 | 5.601 |
| 2.read-zh.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 11,431 | 11,008 | 13 | 0.008009 | 3.908 |
| 2.read-zh.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 11,469 | 11,008 | 14 | 0.008229 | 3.149 |
| 2.read-zh.reuse | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 21,888 | 29 | 0.014394 | 4.636 |
| 2.read-zh.reuse | 2 | inline | yes | 0 | 0 | 2 | 23,242 | 21,888 | 27 | 0.018524 | 5.597 |
| 2.read-zh.reuse | 3 | inline | yes | 0 | 0 | 2 | 24,078 | 22,912 | 28 | 0.018126 | 5.865 |
| 2.ocr-en.stable | 1 | inline | yes | 0 | 0 | 2 | 14,303 | 9,600 | 28 | 0.029155 | 6.352 |
| 2.ocr-en.stable | 2 | inline | yes | 0 | 0 | 2 | 19,245 | 15,744 | 29 | 0.026247 | 5.249 |
| 2.ocr-en.stable | 3 | inline | yes | 0 | 0 | 2 | 24,190 | 19,840 | 27 | 0.032480 | 6.895 |
| 2.ocr-en.reuse | 1 | inline | yes | 0 | 0 | 2 | 14,291 | 9,600 | 28 | 0.029095 | 5.311 |
| 2.ocr-en.reuse | 2 | repeat | yes | 1 | 1 | 3 | 25,415 | 23,680 | 65 | 0.022465 | 7.454 |
| 2.ocr-en.reuse | 3 | repeat | yes | 0 | 0 | 2 | 17,248 | 15,744 | 27 | 0.016202 | 5.145 |
| 2.ocr-en.eager | 1 | inline | yes | 0 | 0 | 2 | 14,030 | 6,528 | 28 | 0.041614 | 5.378 |
| 2.ocr-en.eager | 2 | inline | yes | 0 | 0 | 2 | 18,990 | 15,744 | 29 | 0.024972 | 5.801 |
| 2.ocr-en.eager | 3 | inline | yes | 0 | 0 | 2 | 23,921 | 19,840 | 27 | 0.031135 | 5.661 |
| 2.ocr-en.snapshot | 1 | inline | yes | 0 | 0 | 2 | 14,304 | 6,528 | 28 | 0.042984 | 5.293 |
| 2.ocr-en.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 8,407 | 7,808 | 15 | 0.007349 | 3.248 |
| 2.ocr-en.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 8,446 | 7,808 | 13 | 0.007484 | 2.712 |
| 3.word-stock.eager | 1 | inline | yes | 0 | 0 | 2 | 13,803 | 12,672 | 24 | 0.012711 | 4.880 |
| 3.word-stock.eager | 2 | inline | yes | 0 | 0 | 2 | 18,631 | 17,792 | 27 | 0.013901 | 6.514 |
| 3.word-stock.eager | 3 | inline | yes | 0 | 0 | 2 | 23,465 | 21,888 | 29 | 0.019699 | 4.632 |
| 3.word-stock.stable | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 13,952 | 24 | 0.008411 | 5.185 |
| 3.word-stock.stable | 2 | inline | yes | 0 | 0 | 2 | 18,923 | 16,256 | 27 | 0.022273 | 4.906 |
| 3.word-stock.stable | 3 | inline | yes | 0 | 0 | 2 | 23,757 | 20,352 | 29 | 0.028071 | 7.837 |
| 3.word-stock.snapshot | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 13,696 | 24 | 0.009563 | 4.829 |
| 3.word-stock.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 8,270 | 7,936 | 13 | 0.006028 | 2.675 |
| 3.word-stock.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 8,304 | 7,936 | 15 | 0.006258 | 2.547 |
| 3.word-stock.reuse | 1 | inline | yes | 0 | 0 | 2 | 14,095 | 5,504 | 24 | 0.046427 | 4.458 |
| 3.word-stock.reuse | 2 | repeat | yes | 0 | 0 | 2 | 16,619 | 15,744 | 27 | 0.013057 | 4.649 |
| 3.word-stock.reuse | 3 | repeat | yes | 0 | 0 | 2 | 16,847 | 9,600 | 29 | 0.041905 | 4.666 |
| 3.read-zh.stable | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 21,888 | 29 | 0.014394 | 6.130 |
| 3.read-zh.stable | 2 | inline | yes | 0 | 0 | 2 | 23,242 | 21,888 | 27 | 0.018524 | 6.198 |
| 3.read-zh.stable | 3 | inline | yes | 0 | 0 | 2 | 24,078 | 22,912 | 28 | 0.018126 | 5.197 |
| 3.read-zh.reuse | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 22,144 | 29 | 0.013242 | 5.261 |
| 3.read-zh.reuse | 2 | inline | yes | 0 | 0 | 2 | 23,242 | 22,400 | 27 | 0.016220 | 4.930 |
| 3.read-zh.reuse | 3 | inline | yes | 0 | 0 | 2 | 24,078 | 22,400 | 28 | 0.020430 | 5.403 |
| 3.read-zh.eager | 1 | inline | yes | 0 | 0 | 2 | 22,112 | 21,888 | 29 | 0.012934 | 4.909 |
| 3.read-zh.eager | 2 | inline | yes | 0 | 0 | 2 | 22,950 | 22,784 | 27 | 0.013032 | 4.733 |
| 3.read-zh.eager | 3 | inline | yes | 0 | 0 | 2 | 23,786 | 23,552 | 28 | 0.013786 | 4.888 |
| 3.read-zh.snapshot | 1 | inline | yes | 0 | 0 | 2 | 22,404 | 21,888 | 29 | 0.014394 | 5.810 |
| 3.read-zh.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 11,431 | 11,008 | 13 | 0.008009 | 2.713 |
| 3.read-zh.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 11,469 | 11,008 | 14 | 0.008229 | 2.985 |
| 3.ocr-en.reuse | 1 | inline | yes | 0 | 0 | 2 | 14,291 | 5,504 | 28 | 0.047527 | 5.400 |
| 3.ocr-en.reuse | 2 | repeat | yes | 0 | 0 | 2 | 16,871 | 15,744 | 29 | 0.014377 | 6.962 |
| 3.ocr-en.reuse | 3 | repeat | yes | 0 | 0 | 2 | 17,114 | 15,744 | 27 | 0.015532 | 5.915 |
| 3.ocr-en.snapshot | 1 | inline | yes | 0 | 0 | 2 | 14,302 | 10,496 | 28 | 0.025118 | 5.248 |
| 3.ocr-en.snapshot | 2 | snapshot | yes | 0 | 0 | 1 | 8,405 | 7,808 | 15 | 0.007339 | 2.427 |
| 3.ocr-en.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 8,444 | 7,808 | 13 | 0.007474 | 2.349 |
| 3.ocr-en.stable | 1 | inline | yes | 0 | 0 | 2 | 14,300 | 3,840 | 28 | 0.055060 | 6.742 |
| 3.ocr-en.stable | 2 | inline | yes | 0 | 0 | 2 | 19,258 | 15,744 | 29 | 0.026312 | 7.137 |
| 3.ocr-en.stable | 3 | inline | yes | 0 | 0 | 2 | 24,242 | 19,840 | 27 | 0.032740 | 5.667 |
| 3.ocr-en.eager | 1 | inline | yes | 0 | 0 | 2 | 14,018 | 4,864 | 28 | 0.049042 | 6.370 |
| 3.ocr-en.eager | 2 | inline | yes | 0 | 0 | 2 | 18,966 | 15,744 | 29 | 0.024852 | 6.177 |
| 3.ocr-en.eager | 3 | inline | yes | 0 | 0 | 2 | 23,907 | 19,840 | 27 | 0.031065 | 5.644 |
| 3.pdf-depot.snapshot | 1 | preview | yes | 0 | 0 | 2 | 22,220 | 19,840 | 28 | 0.022660 | 5.472 |
| 3.pdf-depot.snapshot | 2 | snapshot | no | 0 | 0 | 1 | 11,516 | 11,008 | 9 | 0.008314 | 5.896 |
| 3.pdf-depot.snapshot | 3 | snapshot | yes | 0 | 0 | 1 | 11,544 | 11,008 | 9 | 0.008454 | 3.085 |
| 3.pdf-depot.eager | 1 | inline | yes | 0 | 0 | 2 | 29,174 | 17,792 | 28 | 0.066646 | 4.880 |
| 3.pdf-depot.eager | 2 | inline | yes | 0 | 0 | 2 | 45,228 | 36,224 | 24 | 0.063852 | 5.448 |
| 3.pdf-depot.eager | 3 | inline | yes | 0 | 0 | 2 | 61,278 | 52,608 | 23 | 0.070344 | 6.865 |
| 3.pdf-depot.reuse | 1 | preview | yes | 0 | 0 | 2 | 22,218 | 17,792 | 28 | 0.031866 | 5.944 |
| 3.pdf-depot.reuse | 2 | preview | yes | 0 | 0 | 2 | 23,801 | 21,888 | 24 | 0.021229 | 5.097 |
| 3.pdf-depot.reuse | 3 | repeat | yes | 0 | 0 | 2 | 24,750 | 23,936 | 23 | 0.016728 | 5.654 |
| 3.pdf-depot.stable | 1 | preview | yes | 0 | 0 | 2 | 22,219 | 19,840 | 28 | 0.022655 | 6.841 |
| 3.pdf-depot.stable | 2 | preview | yes | 0 | 0 | 2 | 23,802 | 21,888 | 24 | 0.021234 | 5.198 |
| 3.pdf-depot.stable | 3 | preview | yes | 0 | 0 | 2 | 25,384 | 23,936 | 23 | 0.019898 | 5.632 |
