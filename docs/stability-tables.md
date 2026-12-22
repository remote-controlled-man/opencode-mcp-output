# Stable tools and cache-aware previews · measured results

[Study and accounting](stability.md) · [Records](../evidence/stability.jsonl)

Every completed trial counts, including misses. An exact answer requires the right JSON types. Tokens include output. Hit is cached input over input. USD uses actual cache usage at standard rates. Cold USD reprices the same tokens without cache discounts. Times are sums in seconds except the median and nearest-rank P90. [Interruptions](stability.md#accounting) are separate.

Vetoed is the exploratory subset of eligible page tasks where the aware arm returned the full block. All arms use those same task-round pairs. New includes three PDFs and one DOCX.

## End to end

| Sample | Arm | Exact | Previews | Reads | Calls | Input | Cached | Hit | Output | Tokens | USD | Cold USD | API s | Wall s | Median s | P90 s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | eager | 36/36 | 0 | 0 | 72 | 864,315 | 539,136 | 62.38% | 1,221 | 865,536 | 1.9320930 | 4.3582050 | 181.821 | 204.667 | 5.3130 | 7.614 |
| All | auto | 36/36 | 15 | 3 | 75 | 685,739 | 465,536 | 67.89% | 1,330 | 687,069 | 1.3736830 | 3.4685950 | 209.440 | 232.271 | 5.6470 | 9.205 |
| All | stable | 36/36 | 15 | 3 | 75 | 694,646 | 509,568 | 73.36% | 1,343 | 695,989 | 1.2204640 | 3.5135200 | 201.398 | 224.226 | 5.4220 | 8.965 |
| All | aware | 36/36 | 6 | 0 | 72 | 748,011 | 492,928 | 65.90% | 1,221 | 749,232 | 1.5585090 | 3.7766850 | 211.650 | 234.351 | 5.5095 | 10.077 |
| Original six | eager | 18/18 | 0 | 0 | 36 | 305,691 | 199,936 | 65.40% | 687 | 306,378 | 0.6493530 | 1.5490650 | 95.138 | 107.852 | 5.6110 | 8.121 |
| Original six | auto | 18/18 | 0 | 0 | 36 | 305,698 | 177,152 | 57.95% | 687 | 306,385 | 0.7519160 | 1.5491000 | 101.012 | 113.656 | 5.7025 | 9.655 |
| Original six | stable | 18/18 | 0 | 0 | 36 | 310,910 | 196,736 | 63.28% | 687 | 311,597 | 0.6898480 | 1.5751600 | 102.462 | 115.088 | 5.3100 | 10.902 |
| Original six | aware | 18/18 | 0 | 0 | 36 | 310,896 | 194,688 | 62.62% | 687 | 311,583 | 0.6989940 | 1.5750900 | 111.477 | 124.136 | 5.5620 | 12.255 |
| Original large | eager | 6/6 | 0 | 0 | 12 | 234,900 | 158,976 | 67.68% | 168 | 235,068 | 0.4641480 | 1.1795400 | 29.039 | 32.520 | 4.9435 | 7.614 |
| Original large | auto | 6/6 | 6 | 0 | 12 | 131,995 | 92,928 | 70.40% | 168 | 132,163 | 0.2468390 | 0.6650150 | 31.844 | 35.314 | 5.3350 | 7.726 |
| Original large | stable | 6/6 | 6 | 0 | 12 | 132,875 | 120,448 | 90.65% | 168 | 133,043 | 0.1273990 | 0.6694150 | 31.439 | 34.810 | 4.8730 | 8.965 |
| Original large | aware | 6/6 | 4 | 0 | 12 | 151,271 | 103,936 | 68.71% | 168 | 151,439 | 0.2936830 | 0.7613950 | 36.304 | 39.665 | 5.0480 | 14.540 |
| New | eager | 12/12 | 0 | 0 | 24 | 323,724 | 180,224 | 55.67% | 366 | 324,090 | 0.8185920 | 1.6296000 | 57.644 | 64.295 | 5.1490 | 5.852 |
| New | auto | 12/12 | 9 | 3 | 27 | 248,046 | 195,456 | 78.80% | 475 | 248,521 | 0.3749280 | 1.2544800 | 76.584 | 83.301 | 5.9630 | 9.205 |
| New | stable | 12/12 | 9 | 3 | 27 | 250,861 | 192,384 | 76.69% | 488 | 251,349 | 0.4032170 | 1.2689450 | 67.497 | 74.328 | 5.5170 | 8.894 |
| New | aware | 12/12 | 2 | 0 | 24 | 285,844 | 194,304 | 67.98% | 366 | 286,210 | 0.5658320 | 1.4402000 | 63.869 | 70.550 | 5.3515 | 8.596 |
| All paged targets | eager | 15/15 | 0 | 0 | 30 | 517,041 | 316,800 | 61.27% | 423 | 517,464 | 1.1722950 | 2.5978950 | 70.635 | 78.971 | 5.1120 | 5.852 |
| All paged targets | auto | 15/15 | 15 | 3 | 33 | 338,458 | 261,504 | 77.26% | 532 | 338,990 | 0.5314820 | 1.7082500 | 93.267 | 101.641 | 5.5740 | 9.205 |
| All paged targets | stable | 15/15 | 15 | 3 | 33 | 341,277 | 286,080 | 83.83% | 545 | 341,822 | 0.4353750 | 1.7227350 | 84.263 | 92.616 | 5.3910 | 8.965 |
| All paged targets | aware | 15/15 | 6 | 0 | 30 | 394,656 | 263,296 | 66.72% | 423 | 395,079 | 0.8011380 | 1.9859700 | 84.197 | 92.424 | 5.3350 | 10.077 |
| Vetoed | eager | 9/9 | 0 | 0 | 18 | 278,381 | 178,816 | 64.23% | 255 | 278,636 | 0.5948830 | 1.3995550 | 44.389 | 49.168 | 5.1860 | 7.614 |
| Vetoed | auto | 9/9 | 9 | 3 | 21 | 225,688 | 202,240 | 89.61% | 364 | 226,052 | 0.2292800 | 1.1393600 | 65.564 | 70.371 | 7.0200 | 16.203 |
| Vetoed | stable | 9/9 | 9 | 3 | 21 | 227,624 | 188,160 | 82.66% | 377 | 228,001 | 0.3027100 | 1.1494300 | 56.341 | 61.227 | 5.8510 | 11.173 |
| Vetoed | aware | 9/9 | 0 | 0 | 18 | 281,009 | 183,936 | 65.46% | 255 | 281,264 | 0.5849830 | 1.4126950 | 57.623 | 62.306 | 5.3680 | 14.540 |
| Round 1 | eager | 12/12 | 0 | 0 | 24 | 288,080 | 118,400 | 41.10% | 407 | 288,487 | 0.9198100 | 1.4526100 | 57.606 | 65.311 | 5.3450 | 7.150 |
| Round 1 | auto | 12/12 | 5 | 1 | 25 | 228,562 | 124,544 | 54.49% | 444 | 229,006 | 0.5956820 | 1.1561300 | 71.033 | 78.622 | 6.2450 | 9.205 |
| Round 1 | stable | 12/12 | 5 | 1 | 25 | 231,967 | 134,912 | 58.16% | 456 | 232,423 | 0.5664110 | 1.1735150 | 60.593 | 68.304 | 5.1255 | 8.894 |
| Round 1 | aware | 12/12 | 2 | 0 | 24 | 257,001 | 137,088 | 53.34% | 407 | 257,408 | 0.6803190 | 1.2972150 | 52.949 | 60.571 | 5.1065 | 5.600 |
| Round 2 | eager | 12/12 | 0 | 0 | 24 | 288,111 | 168,704 | 58.56% | 407 | 288,518 | 0.6935970 | 1.4527650 | 58.187 | 65.801 | 5.0235 | 6.310 |
| Round 2 | auto | 12/12 | 5 | 1 | 25 | 228,593 | 161,280 | 70.55% | 444 | 229,037 | 0.4305250 | 1.1562850 | 60.108 | 67.787 | 5.4210 | 7.073 |
| Round 2 | stable | 12/12 | 5 | 1 | 25 | 231,332 | 178,688 | 77.24% | 442 | 231,774 | 0.3658240 | 1.1699200 | 62.560 | 70.153 | 5.1915 | 7.570 |
| Round 2 | aware | 12/12 | 2 | 0 | 24 | 245,503 | 172,928 | 70.44% | 407 | 245,910 | 0.4615490 | 1.2397250 | 74.920 | 82.433 | 5.6590 | 7.979 |
| Round 3 | eager | 12/12 | 0 | 0 | 24 | 288,124 | 252,032 | 87.47% | 407 | 288,531 | 0.3186860 | 1.4528300 | 66.028 | 73.555 | 5.4470 | 8.121 |
| Round 3 | auto | 12/12 | 5 | 1 | 25 | 228,584 | 179,712 | 78.62% | 442 | 229,026 | 0.3474760 | 1.1561800 | 78.299 | 85.862 | 5.8620 | 11.650 |
| Round 3 | stable | 12/12 | 5 | 1 | 25 | 231,347 | 195,968 | 84.71% | 445 | 231,792 | 0.2882290 | 1.1700850 | 78.245 | 85.769 | 5.7885 | 11.173 |
| Round 3 | aware | 12/12 | 2 | 0 | 24 | 245,507 | 182,912 | 74.50% | 407 | 245,914 | 0.4166410 | 1.2397450 | 83.781 | 91.347 | 5.5955 | 12.255 |

## Paired comparisons

Differences subtract the second arm from the first. Matched by task and round. Cheaper and faster are strict counts. Both requires both in the same pair. Subgroups overlap.

| Sample | Difference | Pairs | Exact | Tokens | USD | Wall s | Cheaper | Faster | Both |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | auto − eager | 36 | +0 | -178,467 | -0.5584100 | +27.604 | 23 | 13 | 9 |
| All | stable − eager | 36 | +0 | -169,547 | -0.7116290 | +19.559 | 25 | 19 | 13 |
| All | stable − auto | 36 | +0 | +8,920 | -0.1532190 | -8.045 | 18 | 22 | 11 |
| All | aware − stable | 36 | +0 | +53,243 | +0.3380450 | +10.125 | 12 | 19 | 6 |
| All | aware − auto | 36 | +0 | +62,163 | +0.1848260 | +2.080 | 18 | 16 | 6 |
| All | aware − eager | 36 | +0 | -116,304 | -0.3735840 | +29.684 | 20 | 15 | 8 |
| Original six | auto − eager | 18 | +0 | +7 | +0.1025630 | +5.804 | 8 | 8 | 4 |
| Original six | stable − eager | 18 | +0 | +5,219 | +0.0404950 | +7.236 | 10 | 12 | 7 |
| Original six | stable − auto | 18 | +0 | +5,212 | -0.0620680 | +1.432 | 10 | 11 | 5 |
| Original six | aware − stable | 18 | +0 | -14 | +0.0091460 | +9.048 | 8 | 8 | 3 |
| Original six | aware − auto | 18 | +0 | +5,198 | -0.0529220 | +10.480 | 11 | 7 | 3 |
| Original six | aware − eager | 18 | +0 | +5,205 | +0.0496410 | +16.284 | 7 | 8 | 2 |
| Original large | auto − eager | 6 | +0 | -102,905 | -0.2173090 | +2.794 | 6 | 1 | 1 |
| Original large | stable − eager | 6 | +0 | -102,025 | -0.3367490 | +2.290 | 4 | 3 | 2 |
| Original large | stable − auto | 6 | +0 | +880 | -0.1194400 | -0.504 | 4 | 4 | 3 |
| Original large | aware − stable | 6 | +0 | +18,396 | +0.1662840 | +4.855 | 1 | 4 | 1 |
| Original large | aware − auto | 6 | +0 | +19,276 | +0.0468440 | +4.351 | 2 | 4 | 2 |
| Original large | aware − eager | 6 | +0 | -83,629 | -0.1704650 | +7.145 | 4 | 3 | 3 |
| New | auto − eager | 12 | +0 | -75,569 | -0.4436640 | +19.006 | 9 | 4 | 4 |
| New | stable − eager | 12 | +0 | -72,741 | -0.4153750 | +10.033 | 11 | 4 | 4 |
| New | stable − auto | 12 | +0 | +2,828 | +0.0282890 | -8.973 | 4 | 7 | 3 |
| New | aware − stable | 12 | +0 | +34,861 | +0.1626150 | -3.778 | 3 | 7 | 2 |
| New | aware − auto | 12 | +0 | +37,689 | +0.1909040 | -12.751 | 5 | 5 | 1 |
| New | aware − eager | 12 | +0 | -37,880 | -0.2527600 | +6.255 | 9 | 4 | 3 |
| All paged targets | auto − eager | 15 | +0 | -178,474 | -0.6408130 | +22.670 | 14 | 4 | 4 |
| All paged targets | stable − eager | 15 | +0 | -175,642 | -0.7369200 | +13.645 | 12 | 6 | 5 |
| All paged targets | stable − auto | 15 | +0 | +2,832 | -0.0961070 | -9.025 | 6 | 9 | 5 |
| All paged targets | aware − stable | 15 | +0 | +53,257 | +0.3657630 | -0.192 | 3 | 10 | 3 |
| All paged targets | aware − auto | 15 | +0 | +56,089 | +0.2696560 | -9.217 | 4 | 8 | 2 |
| All paged targets | aware − eager | 15 | +0 | -122,385 | -0.3711570 | +13.453 | 10 | 6 | 5 |
| Vetoed | auto − eager | 9 | +0 | -52,584 | -0.3656030 | +21.203 | 8 | 1 | 1 |
| Vetoed | stable − eager | 9 | +0 | -50,635 | -0.2921730 | +12.059 | 6 | 2 | 1 |
| Vetoed | stable − auto | 9 | +0 | +1,949 | +0.0734300 | -9.144 | 0 | 4 | 0 |
| Vetoed | aware − stable | 9 | +0 | +53,263 | +0.2822730 | +1.079 | 2 | 7 | 2 |
| Vetoed | aware − auto | 9 | +0 | +55,212 | +0.3557030 | -8.065 | 1 | 4 | 0 |
| Vetoed | aware − eager | 9 | +0 | +2,628 | -0.0099000 | +13.138 | 5 | 2 | 1 |
| Round 1 | auto − eager | 12 | +0 | -59,481 | -0.3241280 | +13.311 | 7 | 3 | 3 |
| Round 1 | stable − eager | 12 | +0 | -56,064 | -0.3533990 | +2.993 | 9 | 6 | 4 |
| Round 1 | stable − auto | 12 | +0 | +3,417 | -0.0292710 | -10.318 | 5 | 8 | 2 |
| Round 1 | aware − stable | 12 | +0 | +24,985 | +0.1139080 | -7.733 | 4 | 8 | 1 |
| Round 1 | aware − auto | 12 | +0 | +28,402 | +0.0846370 | -18.051 | 5 | 7 | 2 |
| Round 1 | aware − eager | 12 | +0 | -31,079 | -0.2394910 | -4.740 | 7 | 7 | 3 |
| Round 2 | auto − eager | 12 | +0 | -59,481 | -0.2630720 | +1.986 | 9 | 4 | 3 |
| Round 2 | stable − eager | 12 | +0 | -56,744 | -0.3277730 | +4.352 | 8 | 6 | 4 |
| Round 2 | stable − auto | 12 | +0 | +2,737 | -0.0647010 | +2.366 | 6 | 7 | 5 |
| Round 2 | aware − stable | 12 | +0 | +14,136 | +0.0957250 | +12.280 | 4 | 5 | 2 |
| Round 2 | aware − auto | 12 | +0 | +16,873 | +0.0310240 | +14.646 | 7 | 4 | 2 |
| Round 2 | aware − eager | 12 | +0 | -42,608 | -0.2320480 | +16.632 | 7 | 4 | 3 |
| Round 3 | auto − eager | 12 | +0 | -59,505 | +0.0287900 | +12.307 | 7 | 6 | 3 |
| Round 3 | stable − eager | 12 | +0 | -56,739 | -0.0304570 | +12.214 | 8 | 7 | 5 |
| Round 3 | stable − auto | 12 | +0 | +2,766 | -0.0592470 | -0.093 | 7 | 7 | 4 |
| Round 3 | aware − stable | 12 | +0 | +14,122 | +0.1284120 | +5.578 | 4 | 6 | 3 |
| Round 3 | aware − auto | 12 | +0 | +16,888 | +0.0691650 | +5.485 | 6 | 5 | 2 |
| Round 3 | aware − eager | 12 | +0 | -42,617 | +0.0979550 | +17.792 | 6 | 4 | 2 |

## Catalogs and follow-ups

Same counts sessions with an identical ordered tool catalog across every step. Later includes answer and any follow-up inputs. Tail is the entire request after a read decision plus local read time for tail seconds. Tail is already included above.

| Arm | Same | Source input | Source hit | Later input | Later hit | Reads | Tail tokens | Tail USD | Tail s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| eager | 36/36 | 303,903 | 56.19% | 560,412 | 65.73% | 0 | 0 | 0.0000000 | 0.000 |
| auto | 21/36 | 303,903 | 59.30% | 381,836 | 74.72% | 3 | 36,677 | 0.0341740 | 10.522 |
| stable | 36/36 | 309,159 | 65.87% | 385,487 | 79.36% | 3 | 37,299 | 0.0390120 | 10.507 |
| aware | 36/36 | 309,159 | 65.95% | 438,852 | 65.86% | 0 | 0 | 0.0000000 | 0.000 |

## Eligible decisions

The aware arm revisits these cases only. Bytes come from the matching control views. The score is the byte saving times one minus 0.9 times the source hit fraction. The cutoff is 12,288. Later hit is diagnostic only. Deltas subtract stable.

| Round | Task | Inline B | Preview B | Source hit | Score | Delivery | Later hit | Δ tokens | Δ USD | Δ wall s |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: | ---: | ---: | ---: |
| 1 | pdf-open | 46,395 | 2,752 | 15.47% | 37,564.7 | preview | 87.64% | -2 | +0.0368540 | -0.004 |
| 1 | pdf-late | 123,465 | 2,754 | 15.47% | 103,899.2 | preview | 87.64% | -3 | +0.0368490 | -3.469 |
| 1 | pdf-depot | 33,558 | 2,960 | 91.63% | 5,364.0 | inline | 53.24% | +7,246 | +0.0028220 | -1.105 |
| 1 | pdf-tide | 89,878 | 2,995 | 97.94% | 10,297.1 | inline | 0.00% | +20,692 | +0.0948200 | -0.449 |
| 1 | pdf-audit | 44,678 | 2,953 | 91.65% | 7,308.3 | inline | 46.58% | -2,946 | +0.0335810 | -3.559 |
| 2 | pdf-open | 46,395 | 2,752 | 91.66% | 7,640.9 | inline | 48.48% | +9,202 | +0.0460100 | -1.986 |
| 2 | pdf-late | 123,465 | 2,754 | 97.61% | 14,667.6 | preview | 93.27% | -2 | -0.0057700 | -0.209 |
| 2 | pdf-depot | 33,558 | 2,960 | 91.63% | 5,364.0 | inline | 53.24% | +7,246 | +0.0362300 | +0.313 |
| 2 | pdf-tide | 89,878 | 2,995 | 63.12% | 37,527.7 | preview | 57.74% | +1 | +0.0000050 | +0.369 |
| 2 | pdf-audit | 44,678 | 2,953 | 91.65% | 7,308.3 | inline | 99.12% | -2,307 | -0.0135620 | -0.512 |
| 3 | pdf-audit | 44,678 | 2,953 | 91.65% | 7,308.3 | inline | 46.58% | -2,319 | +0.0369910 | -1.096 |
| 3 | pdf-open | 46,395 | 2,752 | 91.66% | 7,640.9 | inline | 48.48% | +9,202 | +0.0460100 | +9.956 |
| 3 | pdf-late | 123,465 | 2,754 | 91.66% | 21,133.7 | preview | 87.63% | -1 | +0.0063310 | +0.567 |
| 3 | pdf-depot | 33,558 | 2,960 | 91.63% | 5,364.0 | inline | 96.93% | +7,247 | -0.0006290 | -0.483 |
| 3 | pdf-tide | 89,878 | 2,995 | 63.12% | 37,527.7 | preview | 57.72% | +1 | +0.0092210 | +1.475 |

## Sessions in measured order

| Trial | Delivery | Exact | Reads | Source hit | Later hit | Tokens | USD | Wall s |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.ocr-en.eager | inline | yes | 0 | 0.00% | 59.07% | 14,077 | 0.0492970 | 7.150 |
| 1.ocr-en.auto | inline | yes | 0 | 0.00% | 59.08% | 14,076 | 0.0492920 | 5.599 |
| 1.ocr-en.aware | inline | yes | 0 | 0.00% | 45.80% | 14,374 | 0.0553900 | 5.852 |
| 1.ocr-en.stable | inline | yes | 0 | 0.00% | 0.00% | 14,370 | 0.0726500 | 4.883 |
| 1.pdf-three.auto | inline | yes | 0 | 0.00% | 80.86% | 22,993 | 0.0708620 | 4.551 |
| 1.pdf-three.stable | inline | yes | 0 | 15.47% | 79.92% | 23,285 | 0.0648340 | 5.167 |
| 1.pdf-three.eager | inline | yes | 0 | 0.00% | 80.86% | 22,993 | 0.0708620 | 4.385 |
| 1.pdf-three.aware | inline | yes | 0 | 91.61% | 96.31% | 23,285 | 0.0187540 | 5.523 |
| 1.word-en.stable | inline | yes | 0 | 0.00% | 59.83% | 12,340 | 0.0453450 | 4.452 |
| 1.word-en.aware | inline | yes | 0 | 0.00% | 59.83% | 12,340 | 0.0453450 | 5.277 |
| 1.word-en.auto | inline | yes | 0 | 0.00% | 77.55% | 12,048 | 0.0392770 | 5.121 |
| 1.word-en.eager | inline | yes | 0 | 0.00% | 77.55% | 12,048 | 0.0392770 | 4.428 |
| 1.ocr-zh.aware | inline | yes | 0 | 42.47% | 80.29% | 18,683 | 0.0424740 | 4.936 |
| 1.ocr-zh.eager | inline | yes | 0 | 43.19% | 81.55% | 18,385 | 0.0409840 | 5.712 |
| 1.ocr-zh.stable | inline | yes | 0 | 0.00% | 80.24% | 18,689 | 0.0592080 | 5.479 |
| 1.ocr-zh.auto | inline | yes | 0 | 0.00% | 81.45% | 18,396 | 0.0577430 | 6.891 |
| 1.pdf-limited.eager | inline | yes | 0 | 0.00% | 73.39% | 12,419 | 0.0411320 | 7.423 |
| 1.pdf-limited.auto | inline | yes | 0 | 0.00% | 73.39% | 12,419 | 0.0411320 | 9.655 |
| 1.pdf-limited.aware | inline | yes | 0 | 0.00% | 56.69% | 12,711 | 0.0472000 | 4.012 |
| 1.pdf-limited.stable | inline | yes | 0 | 28.20% | 56.69% | 12,711 | 0.0397120 | 4.694 |
| 1.read-zh.auto | inline | yes | 0 | 15.29% | 88.64% | 22,179 | 0.0592540 | 5.406 |
| 1.read-zh.stable | inline | yes | 0 | 15.09% | 87.50% | 22,471 | 0.0607140 | 4.926 |
| 1.read-zh.eager | inline | yes | 0 | 0.00% | 88.64% | 22,179 | 0.0667420 | 5.728 |
| 1.read-zh.aware | inline | yes | 0 | 52.22% | 87.50% | 22,471 | 0.0422820 | 5.600 |
| 1.pdf-open.stable | preview | yes | 0 | 91.66% | 87.63% | 22,175 | 0.0222950 | 4.830 |
| 1.pdf-open.aware | preview | yes | 0 | 15.47% | 87.64% | 22,173 | 0.0591490 | 4.826 |
| 1.pdf-open.auto | preview | yes | 0 | 15.69% | 33.71% | 22,026 | 0.0860620 | 4.985 |
| 1.pdf-open.eager | inline | yes | 0 | 0.00% | 50.71% | 31,081 | 0.1094490 | 5.253 |
| 1.pdf-late.aware | preview | yes | 0 | 15.47% | 87.64% | 22,173 | 0.0591490 | 5.496 |
| 1.pdf-late.eager | inline | yes | 0 | 96.54% | 28.30% | 47,275 | 0.1443390 | 4.962 |
| 1.pdf-late.stable | preview | yes | 0 | 91.66% | 87.62% | 22,176 | 0.0223000 | 8.965 |
| 1.pdf-late.auto | preview | yes | 0 | 92.92% | 15.73% | 22,028 | 0.0584240 | 6.937 |
| 1.pdf-depot.eager | inline | yes | 0 | 15.68% | 53.66% | 29,244 | 0.0945040 | 5.852 |
| 1.pdf-depot.auto | preview | yes | 0 | 92.89% | 86.79% | 22,141 | 0.0221250 | 6.946 |
| 1.pdf-depot.aware | inline | yes | 0 | 91.63% | 53.24% | 29,536 | 0.0591000 | 4.286 |
| 1.pdf-depot.stable | preview | yes | 0 | 16.66% | 92.33% | 22,290 | 0.0562780 | 5.391 |
| 1.pdf-tide.auto | preview | yes | 0 | 82.58% | 26.94% | 12,414 | 0.0333940 | 9.205 |
| 1.pdf-tide.stable | preview | yes | 0 | 0.00% | 57.73% | 12,561 | 0.0462250 | 5.084 |
| 1.pdf-tide.eager | inline | yes | 0 | 0.00% | 17.88% | 32,961 | 0.1436170 | 4.498 |
| 1.pdf-tide.aware | inline | yes | 0 | 97.94% | 0.00% | 33,253 | 0.1410450 | 4.635 |
| 1.pdf-audit.stable | preview | yes | 1 | 91.65% | 86.27% | 35,165 | 0.0389590 | 8.894 |
| 1.pdf-audit.aware | inline | yes | 0 | 91.65% | 46.58% | 32,219 | 0.0725400 | 5.335 |
| 1.pdf-audit.auto | preview | yes | 1 | 96.53% | 92.84% | 34,388 | 0.0284380 | 8.621 |
| 1.pdf-audit.eager | inline | yes | 0 | 92.91% | 46.90% | 31,927 | 0.0710800 | 5.437 |
| 1.word-stock.aware | inline | yes | 0 | 63.08% | 46.44% | 14,190 | 0.0378910 | 4.793 |
| 1.word-stock.eager | inline | yes | 0 | 0.00% | 59.89% | 13,898 | 0.0485270 | 4.483 |
| 1.word-stock.stable | inline | yes | 0 | 63.08% | 46.44% | 14,190 | 0.0378910 | 5.539 |
| 1.word-stock.auto | inline | yes | 0 | 0.00% | 56.73% | 13,898 | 0.0496790 | 4.705 |
| 2.read-zh.stable | inline | yes | 0 | 15.09% | 87.50% | 22,471 | 0.0607140 | 4.930 |
| 2.read-zh.aware | inline | yes | 0 | 16.25% | 95.35% | 22,471 | 0.0561060 | 5.584 |
| 2.read-zh.auto | inline | yes | 0 | 52.92% | 0.00% | 22,179 | 0.0857500 | 5.340 |
| 2.read-zh.eager | inline | yes | 0 | 90.55% | 97.73% | 22,179 | 0.0177820 | 4.935 |
| 2.pdf-open.aware | inline | yes | 0 | 91.66% | 48.48% | 31,373 | 0.0682850 | 5.199 |
| 2.pdf-open.eager | inline | yes | 0 | 98.95% | 99.54% | 31,081 | 0.0172890 | 4.869 |
| 2.pdf-open.stable | preview | yes | 0 | 91.66% | 87.66% | 22,171 | 0.0222750 | 7.185 |
| 2.pdf-open.auto | preview | yes | 0 | 98.95% | 93.25% | 22,028 | 0.0158000 | 4.996 |
| 2.pdf-late.eager | inline | yes | 0 | 92.92% | 27.25% | 47,275 | 0.1477950 | 4.897 |
| 2.pdf-late.auto | preview | yes | 0 | 35.00% | 87.63% | 22,028 | 0.0492080 | 5.096 |
| 2.pdf-late.aware | preview | yes | 0 | 97.61% | 93.27% | 22,172 | 0.0165200 | 4.707 |
| 2.pdf-late.stable | preview | yes | 0 | 91.66% | 87.63% | 22,174 | 0.0222900 | 4.916 |
| 2.pdf-depot.auto | preview | yes | 0 | 92.89% | 86.78% | 22,143 | 0.0221350 | 4.674 |
| 2.pdf-depot.stable | preview | yes | 0 | 91.63% | 86.77% | 22,290 | 0.0228700 | 5.495 |
| 2.pdf-depot.eager | inline | yes | 0 | 0.00% | 53.66% | 29,244 | 0.1019920 | 5.112 |
| 2.pdf-depot.aware | inline | yes | 0 | 91.63% | 53.24% | 29,536 | 0.0591000 | 5.808 |
| 2.pdf-tide.stable | preview | yes | 0 | 63.12% | 57.74% | 12,559 | 0.0295110 | 4.172 |
| 2.pdf-tide.aware | preview | yes | 0 | 63.12% | 57.74% | 12,560 | 0.0295160 | 4.541 |
| 2.pdf-tide.auto | preview | yes | 0 | 0.00% | 0.00% | 12,414 | 0.0627700 | 4.262 |
| 2.pdf-tide.eager | inline | yes | 0 | 82.58% | 17.88% | 32,961 | 0.1223050 | 4.548 |
| 2.pdf-audit.aware | inline | yes | 0 | 91.65% | 99.12% | 32,219 | 0.0218520 | 7.058 |
| 2.pdf-audit.eager | inline | yes | 0 | 92.91% | 46.90% | 31,927 | 0.0710800 | 5.186 |
| 2.pdf-audit.stable | preview | yes | 1 | 91.65% | 88.54% | 34,526 | 0.0354140 | 7.570 |
| 2.pdf-audit.auto | preview | yes | 1 | 92.91% | 88.52% | 34,388 | 0.0347740 | 7.020 |
| 2.word-stock.eager | inline | yes | 0 | 0.00% | 59.89% | 13,898 | 0.0485270 | 8.832 |
| 2.word-stock.auto | inline | yes | 0 | 82.52% | 97.71% | 13,898 | 0.0133910 | 4.962 |
| 2.word-stock.aware | inline | yes | 0 | 97.88% | 95.98% | 14,190 | 0.0102430 | 4.402 |
| 2.word-stock.stable | inline | yes | 0 | 28.28% | 46.44% | 14,190 | 0.0471070 | 4.241 |
| 2.ocr-en.auto | inline | yes | 0 | 81.50% | 58.84% | 14,110 | 0.0281500 | 5.695 |
| 2.ocr-en.stable | inline | yes | 0 | 96.69% | 70.25% | 14,370 | 0.0202340 | 6.403 |
| 2.ocr-en.eager | inline | yes | 0 | 0.00% | 58.96% | 14,093 | 0.0493770 | 5.474 |
| 2.ocr-en.aware | inline | yes | 0 | 96.69% | 56.47% | 14,376 | 0.0254480 | 6.923 |
| 2.pdf-three.stable | inline | yes | 0 | 97.56% | 85.04% | 23,285 | 0.0222100 | 5.453 |
| 2.pdf-three.aware | inline | yes | 0 | 91.61% | 79.92% | 23,285 | 0.0279700 | 4.813 |
| 2.pdf-three.auto | inline | yes | 0 | 96.49% | 83.97% | 22,993 | 0.0230540 | 5.502 |
| 2.pdf-three.eager | inline | yes | 0 | 92.87% | 97.45% | 22,993 | 0.0172940 | 6.310 |
| 2.word-en.aware | inline | yes | 0 | 28.28% | 59.83% | 12,340 | 0.0378570 | 5.734 |
| 2.word-en.eager | inline | yes | 0 | 0.00% | 77.55% | 12,048 | 0.0392770 | 4.777 |
| 2.word-en.stable | inline | yes | 0 | 63.08% | 59.83% | 12,340 | 0.0286410 | 4.519 |
| 2.word-en.auto | inline | yes | 0 | 82.52% | 93.88% | 12,048 | 0.0133570 | 7.305 |
| 2.ocr-zh.eager | inline | yes | 0 | 43.19% | 81.42% | 18,400 | 0.0410590 | 6.055 |
| 2.ocr-zh.auto | inline | yes | 0 | 43.19% | 81.51% | 18,389 | 0.0410040 | 7.073 |
| 2.ocr-zh.aware | inline | yes | 0 | 42.47% | 0.00% | 18,677 | 0.0781560 | 7.979 |
| 2.ocr-zh.stable | inline | yes | 0 | 42.47% | 80.26% | 18,687 | 0.0424940 | 10.902 |
| 2.pdf-limited.auto | inline | yes | 0 | 0.00% | 73.39% | 12,419 | 0.0411320 | 5.862 |
| 2.pdf-limited.stable | inline | yes | 0 | 97.63% | 86.92% | 12,711 | 0.0120640 | 4.367 |
| 2.pdf-limited.eager | inline | yes | 0 | 82.31% | 73.39% | 12,419 | 0.0198200 | 4.806 |
| 2.pdf-limited.aware | inline | yes | 0 | 62.92% | 56.69% | 12,711 | 0.0304960 | 19.685 |
| 3.pdf-audit.eager | inline | yes | 0 | 92.91% | 99.80% | 31,927 | 0.0203920 | 5.840 |
| 3.pdf-audit.auto | preview | yes | 1 | 92.91% | 88.54% | 34,380 | 0.0346840 | 16.203 |
| 3.pdf-audit.aware | inline | yes | 0 | 91.65% | 46.58% | 32,219 | 0.0725400 | 10.077 |
| 3.pdf-audit.stable | preview | yes | 1 | 91.65% | 88.51% | 34,538 | 0.0355490 | 11.173 |
| 3.word-stock.auto | inline | yes | 0 | 82.52% | 59.89% | 13,898 | 0.0272150 | 7.307 |
| 3.word-stock.stable | inline | yes | 0 | 97.88% | 95.98% | 14,190 | 0.0102430 | 6.742 |
| 3.word-stock.eager | inline | yes | 0 | 82.52% | 97.71% | 13,898 | 0.0133910 | 4.529 |
| 3.word-stock.aware | inline | yes | 0 | 97.88% | 95.98% | 14,190 | 0.0102430 | 8.596 |
| 3.ocr-en.stable | inline | yes | 0 | 27.93% | 45.76% | 14,381 | 0.0479370 | 17.933 |
| 3.ocr-en.aware | inline | yes | 0 | 27.93% | 45.83% | 14,367 | 0.0478670 | 8.043 |
| 3.ocr-en.auto | inline | yes | 0 | 0.00% | 58.85% | 14,108 | 0.0494520 | 5.087 |
| 3.ocr-en.eager | inline | yes | 0 | 0.00% | 96.02% | 14,108 | 0.0356280 | 5.384 |
| 3.pdf-three.aware | inline | yes | 0 | 98.75% | 99.38% | 23,285 | 0.0135700 | 5.474 |
| 3.pdf-three.eager | inline | yes | 0 | 92.87% | 80.86% | 22,993 | 0.0265100 | 5.804 |
| 3.pdf-three.stable | inline | yes | 0 | 91.61% | 96.31% | 23,285 | 0.0187540 | 5.726 |
| 3.pdf-three.auto | inline | yes | 0 | 92.87% | 97.45% | 22,993 | 0.0172940 | 5.710 |
| 3.word-en.eager | inline | yes | 0 | 78.06% | 73.47% | 12,048 | 0.0202690 | 8.121 |
| 3.word-en.auto | inline | yes | 0 | 82.52% | 77.55% | 12,048 | 0.0179650 | 6.482 |
| 3.word-en.aware | inline | yes | 0 | 97.88% | 91.74% | 12,340 | 0.0102090 | 12.255 |
| 3.word-en.stable | inline | yes | 0 | 97.88% | 91.74% | 12,340 | 0.0102090 | 7.439 |
| 3.ocr-zh.auto | inline | yes | 0 | 44.68% | 86.77% | 18,389 | 0.0381240 | 11.650 |
| 3.ocr-zh.stable | inline | yes | 0 | 89.34% | 80.32% | 18,679 | 0.0240220 | 5.623 |
| 3.ocr-zh.eager | inline | yes | 0 | 43.19% | 81.44% | 18,398 | 0.0410490 | 5.510 |
| 3.ocr-zh.aware | inline | yes | 0 | 19.04% | 80.28% | 18,685 | 0.0517000 | 5.379 |
| 3.pdf-limited.stable | inline | yes | 0 | 0.00% | 56.69% | 12,711 | 0.0472000 | 4.494 |
| 3.pdf-limited.aware | inline | yes | 0 | 97.63% | 86.92% | 12,711 | 0.0120640 | 5.527 |
| 3.pdf-limited.auto | inline | yes | 0 | 82.31% | 73.39% | 12,419 | 0.0198200 | 4.713 |
| 3.pdf-limited.eager | inline | yes | 0 | 82.31% | 88.84% | 12,419 | 0.0152120 | 5.373 |
| 3.read-zh.aware | inline | yes | 0 | 15.09% | 96.48% | 22,471 | 0.0561060 | 5.540 |
| 3.read-zh.eager | inline | yes | 0 | 90.55% | 97.73% | 22,179 | 0.0177820 | 10.477 |
| 3.read-zh.stable | inline | yes | 0 | 98.64% | 99.84% | 22,471 | 0.0129060 | 7.698 |
| 3.read-zh.auto | inline | yes | 0 | 15.29% | 88.64% | 22,179 | 0.0592540 | 6.014 |
| 3.pdf-open.eager | inline | yes | 0 | 98.95% | 99.54% | 31,081 | 0.0172890 | 7.614 |
| 3.pdf-open.auto | preview | yes | 0 | 98.95% | 93.26% | 22,027 | 0.0157950 | 7.726 |
| 3.pdf-open.aware | inline | yes | 0 | 91.66% | 48.48% | 31,373 | 0.0682850 | 14.540 |
| 3.pdf-open.stable | preview | yes | 0 | 91.66% | 87.66% | 22,171 | 0.0222750 | 4.584 |
| 3.pdf-late.auto | preview | yes | 0 | 92.92% | 87.65% | 22,026 | 0.0215500 | 5.574 |
| 3.pdf-late.stable | preview | yes | 0 | 98.80% | 93.23% | 22,176 | 0.0159640 | 4.330 |
| 3.pdf-late.eager | inline | yes | 0 | 92.92% | 99.91% | 47,275 | 0.0279870 | 4.925 |
| 3.pdf-late.aware | preview | yes | 0 | 91.66% | 87.63% | 22,175 | 0.0222950 | 4.897 |
| 3.pdf-depot.stable | preview | yes | 0 | 91.63% | 86.78% | 22,289 | 0.0228650 | 5.851 |
| 3.pdf-depot.aware | inline | yes | 0 | 91.63% | 96.93% | 29,536 | 0.0222360 | 5.368 |
| 3.pdf-depot.auto | preview | yes | 0 | 92.89% | 86.78% | 22,143 | 0.0221350 | 4.980 |
| 3.pdf-depot.eager | inline | yes | 0 | 92.89% | 53.66% | 29,244 | 0.0576400 | 4.760 |
| 3.pdf-tide.aware | preview | yes | 0 | 63.12% | 57.72% | 12,562 | 0.0295260 | 5.651 |
| 3.pdf-tide.eager | inline | yes | 0 | 82.58% | 96.95% | 32,961 | 0.0255370 | 5.218 |
| 3.pdf-tide.stable | preview | yes | 0 | 97.94% | 57.73% | 12,561 | 0.0203050 | 4.176 |
| 3.pdf-tide.auto | preview | yes | 0 | 82.58% | 57.72% | 12,416 | 0.0241880 | 4.416 |
