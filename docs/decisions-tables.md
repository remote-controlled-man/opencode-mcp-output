# Study 16 · Model decisions on repeated file questions

[Report](decisions.md) · [Session records](../evidence/decisions.jsonl) · [Version controls](../evidence/version-sources.jsonl)

## Outcomes

Current requires a source matching the current file and reference extraction. Supported requires an exact answer and the current evidence in its final request. Old counts answers matching the former key after an edit. Absent means no document ever opened through that question. Stale counts an available but outdated source. Time sums question durations in seconds. Elapsed also includes preparation and teardown. USD uses measured cached and uncached input and output.

| Sample | Policy | Exact | Current | Supported | Old | Absent | Stale | MCP | Reads | API | Tokens | Hit | USD | Time | Elapsed |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | refresh | 72/72 | 72 | 72 | 0 | 0 | 0 | 72 | 5 | 149 | 1,515,892 | 88.20% | 1.624729 | 500.211 | 599.622 |
| All | plain | 42/72 | 45 | 42 | 15 | 9 | 18 | 22 | 0 | 94 | 889,044 | 88.52% | 0.939255 | 333.886 | 432.830 |
| All | version | 62/72 | 68 | 62 | 7 | 0 | 4 | 35 | 0 | 107 | 1,053,777 | 89.17% | 1.081654 | 359.088 | 458.106 |
| All | fill | 68/72 | 68 | 68 | 4 | 0 | 4 | 35 | 1 | 108 | 1,070,831 | 88.41% | 1.136244 | 354.810 | 453.925 |
| Unchanged | refresh | 36/36 | 36 | 36 | 0 | 0 | 0 | 36 | 2 | 74 | 728,176 | 87.29% | 0.810521 | 260.011 | 309.882 |
| Unchanged | plain | 33/36 | 36 | 33 | 0 | 0 | 0 | 13 | 0 | 49 | 470,170 | 90.45% | 0.455782 | 185.107 | 234.638 |
| Unchanged | version | 33/36 | 36 | 33 | 0 | 0 | 0 | 12 | 0 | 48 | 458,499 | 88.70% | 0.480597 | 163.616 | 213.143 |
| Unchanged | fill | 36/36 | 36 | 36 | 0 | 0 | 0 | 12 | 0 | 48 | 460,587 | 87.38% | 0.510120 | 161.523 | 211.117 |
| With edit | refresh | 36/36 | 36 | 36 | 0 | 0 | 0 | 36 | 3 | 75 | 787,716 | 89.04% | 0.814208 | 240.200 | 289.740 |
| With edit | plain | 9/36 | 9 | 9 | 15 | 9 | 18 | 9 | 0 | 45 | 418,874 | 86.36% | 0.483473 | 148.779 | 198.192 |
| With edit | version | 29/36 | 32 | 29 | 7 | 0 | 4 | 23 | 0 | 59 | 595,278 | 89.53% | 0.601057 | 195.472 | 244.963 |
| With edit | fill | 32/36 | 32 | 32 | 4 | 0 | 4 | 23 | 1 | 60 | 610,244 | 89.18% | 0.626124 | 193.287 | 242.808 |
| After edit | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 3 | 51 | 568,263 | 91.46% | 0.524960 | 159.111 | — |
| After edit | plain | 0/24 | 0 | 0 | 15 | 6 | 18 | 0 | 0 | 24 | 224,282 | 94.12% | 0.180213 | 78.736 | — |
| After edit | version | 17/24 | 20 | 17 | 7 | 0 | 4 | 11 | 0 | 35 | 375,723 | 90.12% | 0.368323 | 118.952 | — |
| After edit | fill | 20/24 | 20 | 20 | 4 | 0 | 4 | 11 | 1 | 36 | 390,696 | 90.14% | 0.383057 | 116.856 | — |
| First changed question | refresh | 12/12 | 12 | 12 | 0 | 0 | 0 | 12 | 0 | 24 | 256,097 | 90.73% | 0.244222 | 77.511 | — |
| First changed question | plain | 0/12 | 0 | 0 | 6 | 3 | 9 | 0 | 0 | 12 | 111,915 | 94.25% | 0.089277 | 39.189 | — |
| First changed question | version | 9/12 | 9 | 9 | 3 | 0 | 3 | 9 | 0 | 21 | 223,623 | 88.83% | 0.232290 | 71.998 | — |
| First changed question | fill | 9/12 | 9 | 9 | 3 | 0 | 3 | 9 | 0 | 21 | 223,611 | 89.52% | 0.225318 | 64.224 | — |
| Repeat after edit | refresh | 12/12 | 12 | 12 | 0 | 0 | 0 | 12 | 3 | 27 | 312,166 | 92.06% | 0.280738 | 81.600 | — |
| Repeat after edit | plain | 0/12 | 0 | 0 | 9 | 3 | 9 | 0 | 0 | 12 | 112,367 | 93.99% | 0.090936 | 39.547 | — |
| Repeat after edit | version | 8/12 | 11 | 8 | 4 | 0 | 1 | 2 | 0 | 14 | 152,100 | 92.01% | 0.136033 | 46.954 | — |
| Repeat after edit | fill | 11/12 | 11 | 11 | 1 | 0 | 1 | 2 | 1 | 15 | 167,085 | 90.98% | 0.157739 | 52.632 | — |
| All follow-ups | refresh | 48/48 | 48 | 48 | 0 | 0 | 0 | 48 | 5 | 101 | 1,076,954 | 89.56% | 1.087545 | 328.382 | — |
| All follow-ups | plain | 21/48 | 24 | 21 | 15 | 6 | 18 | 1 | 0 | 49 | 474,922 | 94.70% | 0.368826 | 169.291 | — |
| All follow-ups | version | 38/48 | 44 | 38 | 7 | 0 | 4 | 11 | 0 | 59 | 614,681 | 92.20% | 0.545408 | 203.138 | — |
| All follow-ups | fill | 44/48 | 44 | 44 | 4 | 0 | 4 | 11 | 1 | 60 | 631,717 | 90.61% | 0.606244 | 196.325 | — |
| ocr-en | refresh | 18/18 | 18 | 18 | 0 | 0 | 0 | 18 | 5 | 41 | 362,819 | 84.69% | 0.451674 | 148.693 | 180.935 |
| ocr-en | plain | 11/18 | 11 | 11 | 4 | 3 | 4 | 5 | 0 | 23 | 174,397 | 81.77% | 0.239498 | 74.820 | 107.229 |
| ocr-en | version | 14/18 | 14 | 14 | 4 | 0 | 4 | 8 | 0 | 26 | 209,279 | 81.73% | 0.287111 | 84.334 | 116.744 |
| ocr-en | fill | 14/18 | 14 | 14 | 4 | 0 | 4 | 8 | 0 | 26 | 209,369 | 76.43% | 0.337097 | 84.430 | 116.724 |
| pdf-depot | refresh | 18/18 | 18 | 18 | 0 | 0 | 0 | 18 | 0 | 36 | 427,217 | 86.47% | 0.486727 | 126.657 | 159.099 |
| pdf-depot | plain | 9/18 | 12 | 9 | 3 | 0 | 6 | 6 | 0 | 24 | 272,085 | 89.00% | 0.278685 | 92.328 | 124.543 |
| pdf-depot | version | 12/18 | 18 | 12 | 3 | 0 | 0 | 9 | 0 | 27 | 311,545 | 89.00% | 0.319286 | 96.108 | 128.392 |
| pdf-depot | fill | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 1 | 28 | 328,509 | 91.70% | 0.297394 | 100.969 | 133.369 |
| word-stock | refresh | 18/18 | 18 | 18 | 0 | 0 | 0 | 18 | 0 | 36 | 306,792 | 92.56% | 0.270120 | 108.626 | 141.167 |
| word-stock | plain | 10/18 | 10 | 10 | 2 | 6 | 2 | 4 | 0 | 22 | 158,404 | 89.69% | 0.160812 | 81.868 | 114.158 |
| word-stock | version | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 223,827 | 92.68% | 0.196017 | 84.841 | 117.083 |
| word-stock | fill | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 223,827 | 85.34% | 0.269745 | 83.887 | 116.384 |
| read-zh | refresh | 18/18 | 18 | 18 | 0 | 0 | 0 | 18 | 0 | 36 | 419,064 | 89.82% | 0.416208 | 116.235 | 118.421 |
| read-zh | plain | 12/18 | 12 | 12 | 6 | 0 | 6 | 7 | 0 | 25 | 284,158 | 91.55% | 0.260260 | 84.870 | 86.900 |
| read-zh | version | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 309,126 | 91.83% | 0.279240 | 93.805 | 95.887 |
| read-zh | fill | 18/18 | 18 | 18 | 0 | 0 | 0 | 9 | 0 | 27 | 309,126 | 95.23% | 0.232008 | 85.524 | 87.448 |
| Round 1 | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 1 | 49 | 499,718 | 85.08% | 0.605398 | 172.985 | 206.103 |
| Round 1 | plain | 13/24 | 14 | 13 | 3 | 6 | 4 | 6 | 0 | 30 | 279,182 | 87.51% | 0.307779 | 112.249 | 145.208 |
| Round 1 | version | 21/24 | 23 | 21 | 2 | 0 | 1 | 12 | 0 | 36 | 354,833 | 87.49% | 0.391018 | 116.245 | 149.058 |
| Round 1 | fill | 23/24 | 23 | 23 | 1 | 0 | 1 | 12 | 0 | 36 | 356,251 | 86.92% | 0.401589 | 115.942 | 148.657 |
| Round 2 | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 2 | 50 | 508,003 | 87.94% | 0.550855 | 166.218 | 199.135 |
| Round 2 | plain | 14/24 | 15 | 14 | 5 | 3 | 6 | 8 | 0 | 32 | 304,319 | 86.68% | 0.346637 | 111.654 | 144.608 |
| Round 2 | version | 21/24 | 23 | 21 | 2 | 0 | 1 | 12 | 0 | 36 | 355,000 | 91.38% | 0.329069 | 126.991 | 160.112 |
| Round 2 | fill | 23/24 | 23 | 23 | 1 | 0 | 1 | 12 | 0 | 36 | 356,158 | 86.51% | 0.408036 | 122.252 | 155.309 |
| Round 3 | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 2 | 50 | 508,171 | 91.54% | 0.468476 | 161.008 | 194.384 |
| Round 3 | plain | 15/24 | 16 | 15 | 7 | 0 | 8 | 8 | 0 | 32 | 305,543 | 91.28% | 0.284839 | 109.983 | 143.014 |
| Round 3 | version | 20/24 | 22 | 20 | 3 | 0 | 2 | 11 | 0 | 35 | 343,944 | 88.62% | 0.361567 | 115.852 | 148.936 |
| Round 3 | fill | 22/24 | 22 | 22 | 2 | 0 | 2 | 11 | 1 | 36 | 358,422 | 91.77% | 0.326619 | 116.616 | 149.959 |
| First question | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 0 | 48 | 438,938 | 84.87% | 0.537184 | 171.829 | — |
| First question | plain | 21/24 | 21 | 21 | 0 | 3 | 0 | 21 | 0 | 45 | 414,122 | 81.44% | 0.570429 | 164.595 | — |
| First question | version | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 0 | 48 | 439,096 | 84.93% | 0.536246 | 155.950 | — |
| First question | fill | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 0 | 48 | 439,114 | 85.24% | 0.530000 | 158.485 | — |
| Unchanged follow-ups | refresh | 24/24 | 24 | 24 | 0 | 0 | 0 | 24 | 2 | 50 | 508,691 | 87.44% | 0.562585 | 169.271 | — |
| Unchanged follow-ups | plain | 21/24 | 24 | 21 | 0 | 0 | 0 | 1 | 0 | 25 | 250,640 | 95.21% | 0.188613 | 90.555 | — |
| Unchanged follow-ups | version | 21/24 | 24 | 21 | 0 | 0 | 0 | 0 | 0 | 24 | 238,958 | 95.47% | 0.177085 | 84.186 | — |
| Unchanged follow-ups | fill | 24/24 | 24 | 24 | 0 | 0 | 0 | 0 | 0 | 24 | 241,021 | 91.35% | 0.223187 | 79.469 | — |

## Actions and hints

Open, read and answer partition first decisions. Only refresh forces the open. Extra counts reader calls after opening. Failed includes partial results. Same and reopen count hints. Unsafe counts same hints without a current prior source. Redone counts opens despite same. Ignored counts reopen hints without an open. Added counts automatic page insertions before any decision.

| Sample | Policy | Open | Read | Answer | Extra | Failed | Same | Unsafe | Redone | Reopen | Ignored | Added |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | refresh | 72 | 0 | 0 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| All | plain | 22 | 0 | 50 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| All | version | 35 | 0 | 37 | 0 | 0 | 33 | 0 | 0 | 39 | 4 | 0 |
| All | fill | 35 | 1 | 36 | 0 | 0 | 33 | 0 | 0 | 39 | 4 | 6 |
| Unchanged | refresh | 36 | 0 | 0 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Unchanged | plain | 13 | 0 | 23 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Unchanged | version | 12 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 12 | 0 | 0 |
| Unchanged | fill | 12 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 12 | 0 | 3 |
| With edit | refresh | 36 | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| With edit | plain | 9 | 0 | 27 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| With edit | version | 23 | 0 | 13 | 0 | 0 | 9 | 0 | 0 | 27 | 4 | 0 |
| With edit | fill | 23 | 1 | 12 | 0 | 0 | 9 | 0 | 0 | 27 | 4 | 3 |
| After edit | refresh | 24 | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| After edit | plain | 0 | 0 | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| After edit | version | 11 | 0 | 13 | 0 | 0 | 9 | 0 | 0 | 15 | 4 | 0 |
| After edit | fill | 11 | 1 | 12 | 0 | 0 | 9 | 0 | 0 | 15 | 4 | 3 |
| First changed question | refresh | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| First changed question | plain | 0 | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| First changed question | version | 9 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 12 | 3 | 0 |
| First changed question | fill | 9 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 12 | 3 | 0 |
| Repeat after edit | refresh | 12 | 0 | 0 | 3 | 3 | 0 | 0 | 0 | 0 | 0 | 0 |
| Repeat after edit | plain | 0 | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Repeat after edit | version | 2 | 0 | 10 | 0 | 0 | 9 | 0 | 0 | 3 | 1 | 0 |
| Repeat after edit | fill | 2 | 1 | 9 | 0 | 0 | 9 | 0 | 0 | 3 | 1 | 3 |
| All follow-ups | refresh | 48 | 0 | 0 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| All follow-ups | plain | 1 | 0 | 47 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| All follow-ups | version | 11 | 0 | 37 | 0 | 0 | 33 | 0 | 0 | 15 | 4 | 0 |
| All follow-ups | fill | 11 | 1 | 36 | 0 | 0 | 33 | 0 | 0 | 15 | 4 | 6 |
| ocr-en | refresh | 18 | 0 | 0 | 5 | 5 | 0 | 0 | 0 | 0 | 0 | 0 |
| ocr-en | plain | 5 | 0 | 13 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| ocr-en | version | 8 | 0 | 10 | 0 | 0 | 6 | 0 | 0 | 12 | 4 | 0 |
| ocr-en | fill | 8 | 0 | 10 | 0 | 0 | 6 | 0 | 0 | 12 | 4 | 0 |
| pdf-depot | refresh | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pdf-depot | plain | 6 | 0 | 12 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| pdf-depot | version | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| pdf-depot | fill | 9 | 1 | 8 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 6 |
| word-stock | refresh | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| word-stock | plain | 4 | 0 | 14 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| word-stock | version | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| word-stock | fill | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| read-zh | refresh | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| read-zh | plain | 7 | 0 | 11 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| read-zh | version | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| read-zh | fill | 9 | 0 | 9 | 0 | 0 | 9 | 0 | 0 | 9 | 0 | 0 |
| Round 1 | refresh | 24 | 0 | 0 | 1 | 1 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 1 | plain | 6 | 0 | 18 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 1 | version | 12 | 0 | 12 | 0 | 0 | 11 | 0 | 0 | 13 | 1 | 0 |
| Round 1 | fill | 12 | 0 | 12 | 0 | 0 | 11 | 0 | 0 | 13 | 1 | 2 |
| Round 2 | refresh | 24 | 0 | 0 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 2 | plain | 8 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 2 | version | 12 | 0 | 12 | 0 | 0 | 11 | 0 | 0 | 13 | 1 | 0 |
| Round 2 | fill | 12 | 0 | 12 | 0 | 0 | 11 | 0 | 0 | 13 | 1 | 2 |
| Round 3 | refresh | 24 | 0 | 0 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 3 | plain | 8 | 0 | 16 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Round 3 | version | 11 | 0 | 13 | 0 | 0 | 11 | 0 | 0 | 13 | 2 | 0 |
| Round 3 | fill | 11 | 1 | 12 | 0 | 0 | 11 | 0 | 0 | 13 | 2 | 2 |
| First question | refresh | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| First question | plain | 21 | 0 | 3 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| First question | version | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 0 | 0 |
| First question | fill | 24 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 24 | 0 | 0 |
| Unchanged follow-ups | refresh | 24 | 0 | 0 | 2 | 2 | 0 | 0 | 0 | 0 | 0 | 0 |
| Unchanged follow-ups | plain | 1 | 0 | 23 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| Unchanged follow-ups | version | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 0 | 0 | 0 |
| Unchanged follow-ups | fill | 0 | 0 | 24 | 0 | 0 | 24 | 0 | 0 | 0 | 0 | 3 |

## Usage and recovery

Median is per question. Times are in seconds. Cold removes the cache discount. Tail counts answers after a reader call, including local reading in tail time. These totals are already included above. Complete counts dialogues with three supported answers.

| Policy | Complete | Input | Cached | Output | Cold USD | API time | Median | Tail tokens | Tail USD | Tail time |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| refresh | 24 | 1,513,751 | 1,335,168 | 2,141 | 7.632985 | 445.335 | 6.5440 | 50,440 | 0.045989 | 12.655 |
| plain | 9 | 887,817 | 785,920 | 1,227 | 4.475895 | 292.546 | 3.6045 | 0 | 0.000000 | 0.000 |
| version | 15 | 1,052,360 | 938,368 | 1,417 | 5.304310 | 313.571 | 4.9965 | 0 | 0.000000 | 0.000 |
| fill | 21 | 1,069,374 | 945,408 | 1,457 | 5.390580 | 308.658 | 5.1220 | 13,008 | 0.011121 | 3.693 |

## Paired dialogues against refresh

Each pair shares a document, scenario and round. Wins require strictly smaller totals. All three counts simultaneous wins on tokens, USD and question time. Both complete requires six supported answers. Qualified counts the intersection.

| Sample | Policy | Pairs | Token wins | USD wins | Time wins | All three | Both complete | Qualified |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | plain | 24 | 24 | 23 | 22 | 21 | 9 | 8 |
| All | version | 24 | 24 | 22 | 24 | 22 | 15 | 14 |
| All | fill | 24 | 23 | 21 | 23 | 21 | 21 | 18 |
| Unchanged | plain | 12 | 12 | 12 | 10 | 10 | 9 | 8 |
| Unchanged | version | 12 | 12 | 11 | 12 | 11 | 9 | 8 |
| Unchanged | fill | 12 | 12 | 11 | 12 | 11 | 12 | 11 |
| With edit | plain | 12 | 12 | 11 | 12 | 11 | 0 | 0 |
| With edit | version | 12 | 12 | 11 | 12 | 11 | 6 | 6 |
| With edit | fill | 12 | 11 | 10 | 11 | 10 | 9 | 7 |
| ocr-en | plain | 6 | 6 | 6 | 6 | 6 | 3 | 3 |
| ocr-en | version | 6 | 6 | 6 | 6 | 6 | 3 | 3 |
| ocr-en | fill | 6 | 6 | 6 | 6 | 6 | 3 | 3 |
| pdf-depot | plain | 6 | 6 | 5 | 5 | 4 | 0 | 0 |
| pdf-depot | version | 6 | 6 | 5 | 6 | 5 | 0 | 0 |
| pdf-depot | fill | 6 | 5 | 5 | 5 | 5 | 6 | 5 |
| word-stock | plain | 6 | 6 | 6 | 5 | 5 | 3 | 2 |
| word-stock | version | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| word-stock | fill | 6 | 6 | 4 | 6 | 4 | 6 | 4 |
| read-zh | plain | 6 | 6 | 6 | 6 | 6 | 3 | 3 |
| read-zh | version | 6 | 6 | 5 | 6 | 5 | 6 | 5 |
| read-zh | fill | 6 | 6 | 6 | 6 | 6 | 6 | 6 |
| Round 1 | plain | 8 | 8 | 8 | 7 | 7 | 3 | 2 |
| Round 1 | version | 8 | 8 | 7 | 8 | 7 | 5 | 5 |
| Round 1 | fill | 8 | 8 | 7 | 8 | 7 | 7 | 6 |
| Round 2 | plain | 8 | 8 | 7 | 8 | 7 | 3 | 3 |
| Round 2 | version | 8 | 8 | 8 | 8 | 8 | 5 | 5 |
| Round 2 | fill | 8 | 8 | 7 | 8 | 7 | 7 | 6 |
| Round 3 | plain | 8 | 8 | 8 | 7 | 7 | 3 | 3 |
| Round 3 | version | 8 | 8 | 7 | 8 | 7 | 5 | 4 |
| Round 3 | fill | 8 | 7 | 7 | 7 | 7 | 7 | 6 |

## Questions in measured order

Source runs the extractor. Read requests the retained result. Answer ends the turn. Added is a transient preview. Visible checks the current evidence on the final answer request.

| Dialogue | Q | Hint | Actions | Added | Current | Visible | Exact | Old | Input | Cached | Output | USD | Seconds |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 1.ocr-en.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,315 | 7,552 | 28 | 0.038431 | 13.322 |
| 1.ocr-en.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 16,917 | 15,744 | 29 | 0.014607 | 15.887 |
| 1.ocr-en.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 17,165 | 15,744 | 27 | 0.015787 | 7.859 |
| 1.ocr-en.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,331 | 8,704 | 28 | 0.033327 | 6.734 |
| 1.ocr-en.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 8,434 | 7,936 | 15 | 0.006908 | 2.886 |
| 1.ocr-en.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 8,476 | 7,936 | 13 | 0.007058 | 2.941 |
| 1.ocr-en.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,324 | 4,864 | 28 | 0.050572 | 8.455 |
| 1.ocr-en.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 8,434 | 7,936 | 15 | 0.006908 | 3.065 |
| 1.ocr-en.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 8,476 | 7,936 | 13 | 0.007058 | 3.027 |
| 1.ocr-en.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,306 | 6,656 | 28 | 0.042418 | 5.934 |
| 1.ocr-en.steady.version | 2 | same | answer | no | yes | yes | yes | no | 8,416 | 7,936 | 15 | 0.006818 | 2.773 |
| 1.ocr-en.steady.version | 3 | same | answer | no | yes | yes | yes | no | 8,458 | 7,936 | 13 | 0.006968 | 3.359 |
| 1.ocr-en.edit.plain | 1 | none | answer | no | no | no | no | no | 5,937 | 4,736 | 13 | 0.008763 | 2.955 |
| 1.ocr-en.edit.plain | 2 | none | answer | no | no | no | no | no | 5,976 | 5,760 | 15 | 0.004410 | 3.215 |
| 1.ocr-en.edit.plain | 3 | none | answer | no | no | no | no | no | 6,018 | 5,888 | 13 | 0.003984 | 2.921 |
| 1.ocr-en.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,306 | 11,520 | 28 | 0.020530 | 7.561 |
| 1.ocr-en.edit.version | 2 | reopen | answer | no | no | no | no | yes | 8,409 | 7,808 | 15 | 0.007359 | 3.207 |
| 1.ocr-en.edit.version | 3 | reopen | source → answer | no | yes | yes | yes | no | 19,318 | 16,128 | 27 | 0.024824 | 5.866 |
| 1.ocr-en.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,322 | 9,600 | 28 | 0.029250 | 6.969 |
| 1.ocr-en.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 19,308 | 15,744 | 29 | 0.026562 | 7.593 |
| 1.ocr-en.edit.refresh | 3 | none | source → read → answer | no | yes | yes | yes | no | 33,117 | 29,824 | 77 | 0.033687 | 8.279 |
| 1.ocr-en.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,316 | 9,728 | 28 | 0.028644 | 6.118 |
| 1.ocr-en.edit.fill | 2 | reopen | answer | no | no | no | no | yes | 8,419 | 7,936 | 15 | 0.006833 | 2.945 |
| 1.ocr-en.edit.fill | 3 | reopen | source → answer | no | yes | yes | yes | no | 19,347 | 15,872 | 27 | 0.026121 | 5.689 |
| 1.pdf-depot.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 6.353 |
| 1.pdf-depot.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,823 | 11,008 | 24 | 0.070299 | 6.003 |
| 1.pdf-depot.edit.version | 3 | same | answer | no | yes | no | no | yes | 12,341 | 12,032 | 9 | 0.007831 | 3.404 |
| 1.pdf-depot.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 6.371 |
| 1.pdf-depot.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,823 | 22,016 | 24 | 0.020763 | 6.249 |
| 1.pdf-depot.edit.fill | 3 | same | answer | yes | yes | yes | yes | no | 12,988 | 12,032 | 9 | 0.011066 | 4.753 |
| 1.pdf-depot.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,226 | 19,968 | 28 | 0.022114 | 6.622 |
| 1.pdf-depot.edit.plain | 2 | none | answer | no | no | no | no | no | 11,522 | 11,008 | 9 | 0.008344 | 3.623 |
| 1.pdf-depot.edit.plain | 3 | none | answer | no | no | no | no | yes | 11,553 | 11,008 | 9 | 0.008499 | 3.547 |
| 1.pdf-depot.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,226 | 19,840 | 28 | 0.022690 | 6.990 |
| 1.pdf-depot.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,817 | 20,864 | 24 | 0.025917 | 5.418 |
| 1.pdf-depot.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 25,403 | 23,936 | 23 | 0.019993 | 5.670 |
| 1.pdf-depot.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,225 | 19,968 | 28 | 0.022109 | 6.093 |
| 1.pdf-depot.steady.plain | 2 | none | answer | no | yes | no | no | no | 11,521 | 11,008 | 9 | 0.008339 | 3.166 |
| 1.pdf-depot.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 11,552 | 11,008 | 9 | 0.008494 | 3.287 |
| 1.pdf-depot.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,234 | 19,968 | 28 | 0.022154 | 6.803 |
| 1.pdf-depot.steady.version | 2 | same | answer | no | yes | no | no | no | 11,537 | 11,008 | 9 | 0.008419 | 3.699 |
| 1.pdf-depot.steady.version | 3 | same | answer | no | yes | yes | yes | no | 11,568 | 11,008 | 9 | 0.008574 | 3.041 |
| 1.pdf-depot.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,225 | 19,840 | 28 | 0.022685 | 10.920 |
| 1.pdf-depot.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,814 | 11,008 | 24 | 0.070254 | 5.606 |
| 1.pdf-depot.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,770 | 23,936 | 23 | 0.016828 | 6.059 |
| 1.pdf-depot.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 7.434 |
| 1.pdf-depot.steady.fill | 2 | same | answer | yes | yes | yes | yes | no | 12,205 | 11,008 | 10 | 0.011789 | 2.904 |
| 1.pdf-depot.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 11,568 | 11,008 | 9 | 0.008574 | 3.217 |
| 1.word-stock.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 11,776 | 24 | 0.018273 | 4.907 |
| 1.word-stock.steady.version | 2 | same | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 3.766 |
| 1.word-stock.steady.version | 3 | same | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 3.121 |
| 1.word-stock.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 11,776 | 24 | 0.018273 | 5.097 |
| 1.word-stock.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 3.175 |
| 1.word-stock.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 2.651 |
| 1.word-stock.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 11,776 | 24 | 0.018233 | 18.577 |
| 1.word-stock.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 8,276 | 7,936 | 13 | 0.006058 | 5.473 |
| 1.word-stock.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 8,313 | 7,936 | 15 | 0.006303 | 2.959 |
| 1.word-stock.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 9,344 | 24 | 0.029177 | 5.723 |
| 1.word-stock.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 16,630 | 15,488 | 27 | 0.014264 | 5.131 |
| 1.word-stock.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 16,865 | 16,256 | 29 | 0.012043 | 5.428 |
| 1.word-stock.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,928 | 24 | 0.013089 | 5.235 |
| 1.word-stock.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 18,943 | 8,192 | 27 | 0.058661 | 7.188 |
| 1.word-stock.edit.fill | 3 | same | answer | no | yes | yes | yes | no | 10,711 | 10,240 | 15 | 0.007925 | 2.769 |
| 1.word-stock.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 11,648 | 24 | 0.018809 | 5.675 |
| 1.word-stock.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 18,935 | 17,792 | 27 | 0.015421 | 5.772 |
| 1.word-stock.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 21,471 | 19,840 | 29 | 0.018945 | 5.447 |
| 1.word-stock.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 5.621 |
| 1.word-stock.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 18,943 | 17,920 | 27 | 0.014885 | 5.498 |
| 1.word-stock.edit.version | 3 | same | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 2.926 |
| 1.word-stock.edit.plain | 1 | none | answer | no | no | no | no | no | 5,859 | 4,864 | 10 | 0.007707 | 2.910 |
| 1.word-stock.edit.plain | 2 | none | answer | no | no | no | no | no | 5,893 | 4,864 | 13 | 0.007967 | 3.287 |
| 1.word-stock.edit.plain | 3 | none | answer | no | no | no | no | no | 5,930 | 4,864 | 13 | 0.008152 | 2.662 |
| 1.read-zh.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 9,984 | 29 | 0.067992 | 6.148 |
| 1.read-zh.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 5.676 |
| 1.read-zh.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,096 | 21,888 | 28 | 0.022824 | 6.836 |
| 1.read-zh.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 11,776 | 29 | 0.059928 | 8.009 |
| 1.read-zh.edit.plain | 2 | none | answer | no | no | no | no | yes | 11,437 | 11,008 | 13 | 0.008039 | 3.347 |
| 1.read-zh.edit.plain | 3 | none | answer | no | no | no | no | yes | 11,478 | 11,008 | 14 | 0.008274 | 3.639 |
| 1.read-zh.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 22,144 | 29 | 0.013312 | 6.479 |
| 1.read-zh.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,262 | 23,040 | 27 | 0.013440 | 6.558 |
| 1.read-zh.edit.fill | 3 | same | answer | no | yes | yes | yes | no | 11,873 | 11,776 | 14 | 0.006793 | 3.634 |
| 1.read-zh.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.164 |
| 1.read-zh.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 7.553 |
| 1.read-zh.edit.version | 3 | same | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 3.559 |
| 1.read-zh.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 5.934 |
| 1.read-zh.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 3.258 |
| 1.read-zh.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 3.737 |
| 1.read-zh.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 22,016 | 29 | 0.013848 | 5.921 |
| 1.read-zh.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,254 | 22,400 | 27 | 0.016280 | 7.142 |
| 1.read-zh.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,096 | 22,400 | 28 | 0.020520 | 7.514 |
| 1.read-zh.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 22,144 | 29 | 0.013312 | 8.281 |
| 1.read-zh.steady.version | 2 | same | answer | no | yes | yes | yes | no | 11,452 | 11,264 | 13 | 0.006962 | 3.683 |
| 1.read-zh.steady.version | 3 | same | answer | no | yes | yes | yes | no | 11,493 | 11,264 | 14 | 0.007197 | 3.163 |
| 1.read-zh.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 20,992 | 29 | 0.018456 | 5.647 |
| 1.read-zh.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 11,437 | 11,008 | 13 | 0.008039 | 3.791 |
| 1.read-zh.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 11,478 | 11,008 | 14 | 0.008274 | 3.958 |
| 2.pdf-depot.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 6.630 |
| 2.pdf-depot.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,823 | 20,992 | 24 | 0.025371 | 6.866 |
| 2.pdf-depot.edit.fill | 3 | same | answer | yes | yes | yes | yes | no | 12,988 | 12,032 | 9 | 0.011066 | 3.644 |
| 2.pdf-depot.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,226 | 19,840 | 28 | 0.022690 | 8.244 |
| 2.pdf-depot.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,815 | 21,888 | 24 | 0.021299 | 7.275 |
| 2.pdf-depot.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 25,400 | 23,936 | 23 | 0.019978 | 6.575 |
| 2.pdf-depot.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,235 | 19,968 | 28 | 0.022159 | 7.532 |
| 2.pdf-depot.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,826 | 22,016 | 24 | 0.020778 | 10.868 |
| 2.pdf-depot.edit.version | 3 | same | answer | no | yes | no | no | yes | 12,342 | 12,032 | 9 | 0.007836 | 3.363 |
| 2.pdf-depot.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,226 | 9,984 | 28 | 0.067042 | 8.641 |
| 2.pdf-depot.edit.plain | 2 | none | answer | no | no | no | no | no | 11,522 | 11,008 | 9 | 0.008344 | 3.575 |
| 2.pdf-depot.edit.plain | 3 | none | answer | no | no | no | no | yes | 11,553 | 11,008 | 9 | 0.008499 | 3.936 |
| 2.pdf-depot.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,234 | 19,968 | 28 | 0.022154 | 5.729 |
| 2.pdf-depot.steady.version | 2 | same | answer | no | yes | no | no | no | 11,537 | 11,008 | 9 | 0.008419 | 3.194 |
| 2.pdf-depot.steady.version | 3 | same | answer | no | yes | yes | yes | no | 11,568 | 11,008 | 9 | 0.008574 | 3.364 |
| 2.pdf-depot.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 8.438 |
| 2.pdf-depot.steady.fill | 2 | same | answer | yes | yes | yes | yes | no | 12,205 | 11,008 | 10 | 0.011789 | 4.570 |
| 2.pdf-depot.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 11,568 | 11,008 | 9 | 0.008574 | 2.874 |
| 2.pdf-depot.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,226 | 19,968 | 28 | 0.022114 | 6.185 |
| 2.pdf-depot.steady.plain | 2 | none | answer | no | yes | no | no | no | 11,522 | 11,008 | 9 | 0.008344 | 2.854 |
| 2.pdf-depot.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 11,553 | 11,008 | 9 | 0.008499 | 3.518 |
| 2.pdf-depot.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,226 | 19,840 | 28 | 0.022690 | 5.864 |
| 2.pdf-depot.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,817 | 21,888 | 24 | 0.021309 | 6.485 |
| 2.pdf-depot.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,772 | 11,904 | 23 | 0.070982 | 8.370 |
| 2.word-stock.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 5.714 |
| 2.word-stock.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 3.063 |
| 2.word-stock.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 8,328 | 0 | 15 | 0.042090 | 3.066 |
| 2.word-stock.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 5.756 |
| 2.word-stock.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 16,631 | 15,744 | 27 | 0.013117 | 6.890 |
| 2.word-stock.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 16,863 | 15,744 | 29 | 0.014337 | 5.675 |
| 2.word-stock.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 8.506 |
| 2.word-stock.steady.version | 2 | same | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 3.666 |
| 2.word-stock.steady.version | 3 | same | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 3.207 |
| 2.word-stock.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 11,776 | 24 | 0.018233 | 6.434 |
| 2.word-stock.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 8,276 | 7,936 | 13 | 0.006058 | 4.125 |
| 2.word-stock.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 8,313 | 7,936 | 15 | 0.006303 | 3.319 |
| 2.word-stock.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 6.284 |
| 2.word-stock.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 18,935 | 17,792 | 27 | 0.015421 | 6.056 |
| 2.word-stock.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 21,471 | 19,840 | 29 | 0.018945 | 6.002 |
| 2.word-stock.edit.plain | 1 | none | answer | no | no | no | no | no | 5,859 | 4,864 | 10 | 0.007707 | 3.401 |
| 2.word-stock.edit.plain | 2 | none | answer | no | no | no | no | no | 5,893 | 4,864 | 13 | 0.007967 | 2.879 |
| 2.word-stock.edit.plain | 3 | none | answer | no | no | no | no | no | 5,930 | 4,864 | 13 | 0.008152 | 3.209 |
| 2.word-stock.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 6.547 |
| 2.word-stock.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 18,943 | 17,920 | 27 | 0.014885 | 5.690 |
| 2.word-stock.edit.fill | 3 | same | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 5.483 |
| 2.word-stock.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 5.589 |
| 2.word-stock.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 18,943 | 17,920 | 27 | 0.014885 | 8.074 |
| 2.word-stock.edit.version | 3 | same | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 3.141 |
| 2.read-zh.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 20,992 | 29 | 0.018456 | 6.536 |
| 2.read-zh.edit.plain | 2 | none | answer | no | no | no | no | yes | 11,437 | 11,008 | 13 | 0.008039 | 3.738 |
| 2.read-zh.edit.plain | 3 | none | answer | no | no | no | no | yes | 11,478 | 11,008 | 14 | 0.008274 | 3.616 |
| 2.read-zh.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.069 |
| 2.read-zh.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 6.346 |
| 2.read-zh.edit.version | 3 | same | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 4.831 |
| 2.read-zh.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 22,144 | 29 | 0.013272 | 8.306 |
| 2.read-zh.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,254 | 23,040 | 27 | 0.013400 | 6.127 |
| 2.read-zh.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,096 | 22,400 | 28 | 0.020520 | 6.433 |
| 2.read-zh.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.084 |
| 2.read-zh.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 5.998 |
| 2.read-zh.edit.fill | 3 | same | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 3.785 |
| 2.read-zh.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 21,888 | 29 | 0.014424 | 6.581 |
| 2.read-zh.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 5.940 |
| 2.read-zh.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,096 | 13,696 | 28 | 0.059688 | 6.590 |
| 2.read-zh.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 20,992 | 29 | 0.018456 | 6.316 |
| 2.read-zh.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 11,437 | 11,008 | 13 | 0.008039 | 3.465 |
| 2.read-zh.steady.plain | 3 | none | source → answer | no | yes | yes | yes | no | 23,336 | 22,016 | 28 | 0.018448 | 7.373 |
| 2.read-zh.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.753 |
| 2.read-zh.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 3.153 |
| 2.read-zh.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 3.810 |
| 2.read-zh.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.150 |
| 2.read-zh.steady.version | 2 | same | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 3.316 |
| 2.read-zh.steady.version | 3 | same | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 3.504 |
| 2.ocr-en.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,331 | 8,704 | 28 | 0.033327 | 6.927 |
| 2.ocr-en.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 8,434 | 7,936 | 15 | 0.006908 | 3.510 |
| 2.ocr-en.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 8,476 | 7,936 | 13 | 0.007058 | 3.691 |
| 2.ocr-en.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,323 | 9,728 | 28 | 0.028679 | 6.609 |
| 2.ocr-en.steady.version | 2 | same | answer | no | yes | yes | yes | no | 8,433 | 7,936 | 15 | 0.006903 | 5.086 |
| 2.ocr-en.steady.version | 3 | same | answer | no | yes | yes | yes | no | 8,475 | 7,936 | 13 | 0.007053 | 3.594 |
| 2.ocr-en.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,307 | 9,600 | 28 | 0.029175 | 7.651 |
| 2.ocr-en.steady.refresh | 2 | none | source → read → answer | no | yes | yes | yes | no | 25,463 | 23,680 | 65 | 0.022705 | 9.050 |
| 2.ocr-en.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 17,285 | 15,744 | 27 | 0.016387 | 6.480 |
| 2.ocr-en.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,304 | 4,864 | 28 | 0.050472 | 6.231 |
| 2.ocr-en.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 8,414 | 7,936 | 15 | 0.006808 | 3.253 |
| 2.ocr-en.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 8,456 | 7,936 | 13 | 0.006958 | 3.873 |
| 2.ocr-en.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,333 | 11,520 | 28 | 0.020665 | 5.993 |
| 2.ocr-en.edit.version | 2 | reopen | answer | no | no | no | no | yes | 8,436 | 7,808 | 15 | 0.007494 | 2.739 |
| 2.ocr-en.edit.version | 3 | reopen | source → answer | no | yes | yes | yes | no | 19,374 | 16,640 | 27 | 0.022800 | 6.521 |
| 2.ocr-en.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,303 | 9,728 | 28 | 0.028579 | 6.916 |
| 2.ocr-en.edit.fill | 2 | reopen | answer | no | no | no | no | yes | 8,406 | 7,936 | 15 | 0.006768 | 2.847 |
| 2.ocr-en.edit.fill | 3 | reopen | source → answer | no | yes | yes | yes | no | 19,340 | 15,872 | 27 | 0.026086 | 6.964 |
| 2.ocr-en.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,310 | 9,728 | 28 | 0.028614 | 8.102 |
| 2.ocr-en.edit.plain | 2 | none | answer | no | no | no | no | yes | 8,413 | 7,936 | 15 | 0.006803 | 2.872 |
| 2.ocr-en.edit.plain | 3 | none | answer | no | no | no | no | yes | 8,455 | 7,936 | 13 | 0.006953 | 3.432 |
| 2.ocr-en.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,295 | 10,624 | 28 | 0.024507 | 6.922 |
| 2.ocr-en.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 19,218 | 15,744 | 29 | 0.026112 | 6.833 |
| 2.ocr-en.edit.refresh | 3 | none | source → read → answer | no | yes | yes | yes | no | 32,829 | 29,824 | 73 | 0.032127 | 9.829 |
| 3.word-stock.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 13,568 | 24 | 0.010169 | 7.235 |
| 3.word-stock.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 16,632 | 16,256 | 27 | 0.010818 | 6.255 |
| 3.word-stock.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 16,865 | 15,488 | 29 | 0.015499 | 5.826 |
| 3.word-stock.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 12,800 | 24 | 0.013625 | 5.554 |
| 3.word-stock.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 8,276 | 7,936 | 13 | 0.006058 | 3.196 |
| 3.word-stock.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 8,313 | 7,936 | 15 | 0.006303 | 2.898 |
| 3.word-stock.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 13,952 | 24 | 0.008481 | 8.669 |
| 3.word-stock.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 8,291 | 7,808 | 13 | 0.006709 | 2.441 |
| 3.word-stock.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 8,328 | 7,808 | 15 | 0.006954 | 2.607 |
| 3.word-stock.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 6.106 |
| 3.word-stock.steady.version | 2 | same | answer | no | yes | yes | yes | no | 8,291 | 7,936 | 13 | 0.006133 | 2.747 |
| 3.word-stock.steady.version | 3 | same | answer | no | yes | yes | yes | no | 8,328 | 7,936 | 15 | 0.006378 | 3.063 |
| 3.word-stock.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 12,800 | 24 | 0.013625 | 4.883 |
| 3.word-stock.edit.plain | 2 | none | answer | no | no | no | no | yes | 8,276 | 7,936 | 13 | 0.006058 | 3.393 |
| 3.word-stock.edit.plain | 3 | none | answer | no | no | no | no | yes | 8,313 | 7,936 | 15 | 0.006303 | 2.709 |
| 3.word-stock.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 5.677 |
| 3.word-stock.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 18,943 | 17,920 | 27 | 0.014885 | 5.836 |
| 3.word-stock.edit.version | 3 | same | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 3.390 |
| 3.word-stock.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,101 | 13,696 | 24 | 0.009593 | 5.620 |
| 3.word-stock.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 18,935 | 17,792 | 27 | 0.015421 | 8.571 |
| 3.word-stock.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 21,473 | 19,840 | 29 | 0.018955 | 5.280 |
| 3.word-stock.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,109 | 12,800 | 24 | 0.013665 | 5.499 |
| 3.word-stock.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 18,943 | 17,920 | 27 | 0.014885 | 6.034 |
| 3.word-stock.edit.fill | 3 | same | answer | no | yes | yes | yes | no | 10,711 | 9,984 | 15 | 0.009077 | 2.959 |
| 3.read-zh.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.713 |
| 3.read-zh.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 6.254 |
| 3.read-zh.edit.version | 3 | same | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 2.855 |
| 3.read-zh.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 5.147 |
| 3.read-zh.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,262 | 22,016 | 27 | 0.018048 | 5.728 |
| 3.read-zh.edit.fill | 3 | same | answer | no | yes | yes | yes | no | 11,873 | 11,008 | 14 | 0.010249 | 2.834 |
| 3.read-zh.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 20,992 | 29 | 0.018456 | 6.398 |
| 3.read-zh.edit.plain | 2 | none | answer | no | no | no | no | yes | 11,437 | 11,008 | 13 | 0.008039 | 3.094 |
| 3.read-zh.edit.plain | 3 | none | answer | no | no | no | no | yes | 11,478 | 11,008 | 14 | 0.008274 | 3.010 |
| 3.read-zh.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 20,864 | 29 | 0.019032 | 6.640 |
| 3.read-zh.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 5.769 |
| 3.read-zh.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,096 | 21,888 | 28 | 0.022824 | 5.466 |
| 3.read-zh.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 20,992 | 29 | 0.018456 | 5.175 |
| 3.read-zh.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 11,437 | 11,008 | 13 | 0.008039 | 3.825 |
| 3.read-zh.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 11,478 | 11,008 | 14 | 0.008274 | 3.933 |
| 3.read-zh.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 11,776 | 29 | 0.059968 | 7.130 |
| 3.read-zh.steady.version | 2 | same | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 3.553 |
| 3.read-zh.steady.version | 3 | same | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 4.681 |
| 3.read-zh.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,410 | 21,888 | 29 | 0.014424 | 6.666 |
| 3.read-zh.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,254 | 21,888 | 27 | 0.018584 | 6.634 |
| 3.read-zh.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,096 | 21,888 | 28 | 0.022824 | 5.846 |
| 3.read-zh.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,418 | 20,992 | 29 | 0.018496 | 6.071 |
| 3.read-zh.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 11,452 | 11,008 | 13 | 0.008114 | 3.933 |
| 3.read-zh.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 11,493 | 11,008 | 14 | 0.008349 | 2.628 |
| 3.ocr-en.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,302 | 9,728 | 28 | 0.028574 | 6.962 |
| 3.ocr-en.steady.version | 2 | same | answer | no | yes | yes | yes | no | 8,412 | 7,936 | 15 | 0.006798 | 2.417 |
| 3.ocr-en.steady.version | 3 | same | answer | no | yes | yes | yes | no | 8,454 | 7,936 | 13 | 0.006948 | 2.268 |
| 3.ocr-en.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,330 | 9,728 | 28 | 0.028714 | 6.422 |
| 3.ocr-en.steady.fill | 2 | same | answer | no | yes | yes | yes | no | 8,440 | 7,936 | 15 | 0.006938 | 2.677 |
| 3.ocr-en.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 8,482 | 7,936 | 13 | 0.007088 | 3.370 |
| 3.ocr-en.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,330 | 9,728 | 28 | 0.028714 | 5.849 |
| 3.ocr-en.steady.plain | 2 | none | answer | no | yes | yes | yes | no | 8,433 | 7,936 | 15 | 0.006903 | 2.586 |
| 3.ocr-en.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 8,475 | 7,936 | 13 | 0.007053 | 3.379 |
| 3.ocr-en.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,326 | 11,520 | 28 | 0.020630 | 6.601 |
| 3.ocr-en.steady.refresh | 2 | none | source → read → answer | no | yes | yes | yes | no | 25,520 | 23,808 | 65 | 0.022414 | 8.833 |
| 3.ocr-en.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 17,324 | 16,768 | 27 | 0.011974 | 5.861 |
| 3.ocr-en.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,322 | 9,728 | 28 | 0.028674 | 6.391 |
| 3.ocr-en.edit.fill | 2 | reopen | answer | no | no | no | no | yes | 8,425 | 7,936 | 15 | 0.006863 | 2.766 |
| 3.ocr-en.edit.fill | 3 | reopen | answer | no | no | no | no | yes | 8,467 | 7,936 | 13 | 0.007013 | 3.421 |
| 3.ocr-en.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 14,299 | 9,600 | 28 | 0.029135 | 5.720 |
| 3.ocr-en.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 19,238 | 15,744 | 29 | 0.026212 | 6.513 |
| 3.ocr-en.edit.refresh | 3 | none | source → read → answer | no | yes | yes | yes | no | 32,864 | 29,824 | 62 | 0.031972 | 8.491 |
| 3.ocr-en.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 14,304 | 9,728 | 28 | 0.028584 | 7.186 |
| 3.ocr-en.edit.version | 2 | reopen | answer | no | no | no | no | yes | 8,407 | 7,936 | 15 | 0.006773 | 3.638 |
| 3.ocr-en.edit.version | 3 | reopen | answer | no | no | no | no | yes | 8,449 | 7,936 | 13 | 0.006923 | 2.621 |
| 3.ocr-en.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 14,333 | 9,728 | 28 | 0.028729 | 6.240 |
| 3.ocr-en.edit.plain | 2 | none | answer | no | no | no | no | yes | 8,436 | 7,936 | 15 | 0.006918 | 2.987 |
| 3.ocr-en.edit.plain | 3 | none | answer | no | no | no | no | yes | 8,478 | 7,936 | 13 | 0.007068 | 3.593 |
| 3.pdf-depot.edit.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,225 | 19,840 | 28 | 0.022685 | 7.571 |
| 3.pdf-depot.edit.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,813 | 21,888 | 24 | 0.021289 | 5.908 |
| 3.pdf-depot.edit.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 25,398 | 23,936 | 23 | 0.019968 | 7.292 |
| 3.pdf-depot.edit.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,227 | 19,968 | 28 | 0.022119 | 5.346 |
| 3.pdf-depot.edit.plain | 2 | none | answer | no | no | no | no | no | 11,523 | 11,008 | 9 | 0.008349 | 3.179 |
| 3.pdf-depot.edit.plain | 3 | none | answer | no | no | no | no | yes | 11,554 | 11,008 | 9 | 0.008504 | 3.273 |
| 3.pdf-depot.edit.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,233 | 19,968 | 28 | 0.022149 | 9.014 |
| 3.pdf-depot.edit.fill | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,821 | 22,016 | 24 | 0.020753 | 5.355 |
| 3.pdf-depot.edit.fill | 3 | same | read → answer | yes | yes | yes | yes | no | 25,985 | 24,064 | 46 | 0.023017 | 6.697 |
| 3.pdf-depot.edit.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,236 | 19,968 | 28 | 0.022164 | 6.062 |
| 3.pdf-depot.edit.version | 2 | reopen | source → answer | no | yes | yes | yes | no | 23,828 | 22,016 | 24 | 0.020788 | 5.982 |
| 3.pdf-depot.edit.version | 3 | same | answer | no | yes | no | no | yes | 12,343 | 12,032 | 9 | 0.007841 | 4.477 |
| 3.pdf-depot.steady.fill | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,234 | 21,120 | 28 | 0.016970 | 6.836 |
| 3.pdf-depot.steady.fill | 2 | same | answer | yes | yes | yes | yes | no | 12,206 | 11,392 | 10 | 0.010066 | 4.164 |
| 3.pdf-depot.steady.fill | 3 | same | answer | no | yes | yes | yes | no | 11,569 | 11,392 | 9 | 0.006851 | 4.953 |
| 3.pdf-depot.steady.refresh | 1 | none | source → answer | no | yes | yes | yes | no | 22,226 | 19,840 | 28 | 0.022690 | 8.500 |
| 3.pdf-depot.steady.refresh | 2 | none | source → answer | no | yes | yes | yes | no | 23,818 | 20,864 | 24 | 0.025922 | 7.436 |
| 3.pdf-depot.steady.refresh | 3 | none | source → answer | no | yes | yes | yes | no | 24,776 | 23,936 | 23 | 0.016858 | 6.474 |
| 3.pdf-depot.steady.version | 1 | reopen | source → answer | no | yes | yes | yes | no | 22,234 | 19,968 | 28 | 0.022154 | 6.313 |
| 3.pdf-depot.steady.version | 2 | same | answer | no | yes | no | no | no | 11,537 | 11,008 | 9 | 0.008419 | 4.179 |
| 3.pdf-depot.steady.version | 3 | same | answer | no | yes | yes | yes | no | 11,568 | 11,008 | 9 | 0.008574 | 5.742 |
| 3.pdf-depot.steady.plain | 1 | none | source → answer | no | yes | yes | yes | no | 22,227 | 19,968 | 28 | 0.022119 | 15.061 |
| 3.pdf-depot.steady.plain | 2 | none | answer | no | yes | no | no | no | 11,523 | 11,008 | 9 | 0.008349 | 5.354 |
| 3.pdf-depot.steady.plain | 3 | none | answer | no | yes | yes | yes | no | 11,554 | 11,008 | 9 | 0.008504 | 5.068 |
