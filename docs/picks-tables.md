# Autonomous first-call choices · measured results

[Protocol](picks.md) · [Sanitized records](../evidence/picks.jsonl)

Hit rate is cached input divided by all input. USD uses reported token counts and standard prices. Seconds are sums except the median. Overall figures include failures. The exploratory shared subset includes only tasks solved by all three arms.

| Sample | Arm | Exact | Calls | Reads | Input | Cached | Hit | Output | Tokens | USD | API s | Wall s | Median s |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| All | eager | 8/8 | 16 | 0 | 180,164 | 74,752 | 41.49% | 285 | 180,449 | 0.5729860 | 44.498 | 49.651 | 6.1025 |
| All | deferred | 6/8 | 22 | 6 | 197,465 | 126,208 | 63.91% | 545 | 198,010 | 0.4357390 | 53.788 | 59.247 | 7.5825 |
| All | first | 6/8 | 18 | 2 | 158,026 | 82,688 | 52.33% | 411 | 158,437 | 0.4303640 | 49.062 | 54.418 | 6.9590 |
| Original six | eager | 6/6 | 12 | 0 | 101,864 | 54,784 | 53.78% | 229 | 102,093 | 0.2696620 | 33.404 | 37.446 | 6.0900 |
| Original six | deferred | 4/6 | 16 | 4 | 131,416 | 76,800 | 58.44% | 390 | 131,806 | 0.3231800 | 39.770 | 44.082 | 7.7380 |
| Original six | first | 4/6 | 14 | 2 | 113,093 | 58,496 | 51.72% | 308 | 113,401 | 0.3114730 | 34.361 | 38.636 | 6.3560 |
| Large PDFs | eager | 2/2 | 4 | 0 | 78,300 | 19,968 | 25.50% | 56 | 78,356 | 0.3033240 | 11.094 | 12.205 | 6.1025 |
| Large PDFs | deferred | 2/2 | 6 | 2 | 66,049 | 49,408 | 74.81% | 155 | 66,204 | 0.1125590 | 14.018 | 15.165 | 7.5825 |
| Large PDFs | first | 2/2 | 4 | 0 | 44,933 | 24,192 | 53.84% | 103 | 45,036 | 0.1188910 | 14.701 | 15.782 | 7.8910 |
| Shared | eager | 6/6 | 12 | 0 | 149,459 | 60,288 | 40.34% | 189 | 149,648 | 0.4816690 | 34.957 | 38.669 | 6.2990 |
| Shared | deferred | 6/6 | 17 | 5 | 159,014 | 101,120 | 63.59% | 425 | 159,439 | 0.3527800 | 40.998 | 44.921 | 7.5825 |
| Shared | first | 6/6 | 14 | 2 | 128,071 | 69,248 | 54.07% | 343 | 128,414 | 0.3390290 | 40.452 | 44.301 | 7.3305 |

## Selections and follow-ups

Ranges are zero-based with an exclusive end. Tail columns are included in totals. They count the last request after a read, including the answer. Tail time starts when the read decision is ready.

| Trial | Selected | Delivery | Follow-up | Exact | Tokens | Cached | USD | Wall s | Tail tokens | Tail USD | Tail s |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en.eager | — | inline | — | yes | 14,084 | 4,864 | 0.0493320 | 7.956 | 0 | 0.0000000 | 0.000 |
| ocr-en.deferred | — | directory | `/width`, `/full_text` | yes | 18,714 | 9,728 | 0.0517190 | 9.438 | 6,645 | 0.0071790 | 2.589 |
| ocr-en.first | — | directory | `/width`, `/full_text` | yes | 18,929 | 11,776 | 0.0436280 | 7.384 | 6,718 | 0.0075440 | 2.165 |
| pdf-three.eager | — | inline | — | yes | 22,993 | 18,304 | 0.0334220 | 6.711 | 0 | 0.0000000 | 0.000 |
| pdf-three.first | `/total_pages`, `/pages[1:3]` | preview | — | yes | 23,079 | 9,984 | 0.0719420 | 8.423 | 0 | 0.0000000 | 0.000 |
| pdf-three.deferred | — | directory | `/total_pages`, `/pages/1/text`, `/pages/2/text` | yes | 33,656 | 19,968 | 0.0806990 | 8.456 | 11,973 | 0.0154120 | 2.440 |
| word-en.deferred | — | directory | `(root)` | yes | 18,398 | 10,368 | 0.0471090 | 7.020 | 6,515 | 0.0112620 | 2.195 |
| word-en.eager | — | inline | — | yes | 12,040 | 4,608 | 0.0403890 | 5.417 | 0 | 0.0000000 | 0.000 |
| word-en.first | — | directory | `(root)` | yes | 18,605 | 10,624 | 0.0469920 | 6.641 | 6,584 | 0.0069990 | 1.850 |
| ocr-zh.deferred | — | directory | `/height`, `/line_count`, `/lines/-1/text` (failed) | no | 26,609 | 19,584 | 0.0469920 | 9.506 | 8,951 | 0.0094680 | 3.214 |
| ocr-zh.first | — | directory | — | no | 17,922 | 7,936 | 0.0546730 | 5.803 | 0 | 0.0000000 | 0.000 |
| ocr-zh.eager | — | inline | — | yes | 18,390 | 9,600 | 0.0502250 | 5.800 | 0 | 0.0000000 | 0.000 |
| pdf-limited.first | — | directory | — | no | 12,101 | 5,504 | 0.0366620 | 4.314 | 0 | 0.0000000 | 0.000 |
| pdf-limited.eager | — | inline | — | yes | 12,411 | 4,864 | 0.0410920 | 5.182 | 0 | 0.0000000 | 0.000 |
| pdf-limited.deferred | — | directory | — | no | 11,962 | 5,504 | 0.0359670 | 4.820 | 0 | 0.0000000 | 0.000 |
| read-zh.first | — | inline | — | yes | 22,765 | 12,672 | 0.0575760 | 6.071 | 0 | 0.0000000 | 0.000 |
| read-zh.deferred | — | inline | — | yes | 22,467 | 11,648 | 0.0606940 | 4.842 | 0 | 0.0000000 | 0.000 |
| read-zh.eager | — | inline | — | yes | 22,175 | 12,544 | 0.0552020 | 6.380 | 0 | 0.0000000 | 0.000 |
| pdf-open.eager | — | inline | — | yes | 31,081 | 9,984 | 0.1111770 | 5.987 | 0 | 0.0000000 | 0.000 |
| pdf-open.deferred | — | directory | `/total_pages`, `/pages/0/text` | yes | 33,099 | 23,680 | 0.0608600 | 7.696 | 11,438 | 0.0126120 | 2.344 |
| pdf-open.first | `/total_pages`, `/pages/0/text` | preview | — | yes | 22,503 | 12,544 | 0.0572920 | 8.505 | 0 | 0.0000000 | 0.000 |
| pdf-late.first | `/total_pages`, `/pages[46:47]` | preview | — | yes | 22,533 | 11,648 | 0.0615990 | 7.277 | 0 | 0.0000000 | 0.000 |
| pdf-late.deferred | — | directory | `/total_pages`, `/pages/46/text` | yes | 33,105 | 25,728 | 0.0516990 | 7.469 | 11,441 | 0.0126270 | 2.089 |
| pdf-late.eager | — | inline | — | yes | 47,275 | 9,984 | 0.1921470 | 6.218 | 0 | 0.0000000 | 0.000 |

## Per-request usage

| Trial | Step | Input | Cached | Output | API ms | Status |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| ocr-en.eager | source | 5807 | 0 | 14 | 4150 | completed |
| ocr-en.eager | answer | 8245 | 4864 | 18 | 2772 | completed |
| ocr-en.deferred | source | 5953 | 0 | 14 | 1842 | completed |
| ocr-en.deferred | read | 6057 | 3840 | 45 | 3862 | completed |
| ocr-en.deferred | answer | 6627 | 5888 | 18 | 2559 | completed |
| ocr-en.first | source | 6022 | 0 | 14 | 2022 | completed |
| ocr-en.first | read | 6128 | 5888 | 47 | 2028 | completed |
| ocr-en.first | answer | 6700 | 5888 | 18 | 2136 | completed |
| pdf-three.eager | source | 10613 | 7936 | 14 | 3128 | completed |
| pdf-three.eager | answer | 12347 | 10368 | 19 | 3098 | completed |
| pdf-three.first | source | 10908 | 0 | 40 | 3793 | completed |
| pdf-three.first | answer | 12112 | 9984 | 19 | 4139 | completed |
| pdf-three.deferred | source | 10759 | 0 | 14 | 2989 | completed |
| pdf-three.deferred | read | 10852 | 9984 | 58 | 2552 | completed |
| pdf-three.deferred | answer | 11954 | 9984 | 19 | 2401 | completed |
| word-en.deferred | source | 5881 | 1664 | 14 | 1924 | completed |
| word-en.deferred | read | 5954 | 3840 | 34 | 2339 | completed |
| word-en.deferred | answer | 6492 | 4864 | 23 | 2164 | completed |
| word-en.eager | source | 5735 | 0 | 14 | 1789 | completed |
| word-en.eager | answer | 6268 | 4608 | 23 | 3064 | completed |
| word-en.first | source | 5950 | 0 | 14 | 2012 | completed |
| word-en.first | read | 6023 | 4736 | 34 | 2220 | completed |
| word-en.first | answer | 6561 | 5888 | 23 | 1836 | completed |
| ocr-zh.deferred | source | 8741 | 3712 | 14 | 2955 | completed |
| ocr-zh.deferred | read | 8851 | 7936 | 52 | 2313 | completed |
| ocr-zh.deferred | answer | 8934 | 7936 | 17 | 3183 | completed |
| ocr-zh.first | source | 8890 | 0 | 14 | 2450 | completed |
| ocr-zh.first | answer | 9001 | 7936 | 17 | 2331 | completed |
| ocr-zh.eager | source | 8595 | 1664 | 14 | 2431 | completed |
| ocr-zh.eager | answer | 9736 | 7936 | 45 | 2406 | completed |
| pdf-limited.first | source | 5965 | 1664 | 14 | 1927 | completed |
| pdf-limited.first | answer | 6099 | 3840 | 23 | 1902 | completed |
| pdf-limited.eager | source | 5750 | 0 | 14 | 1963 | completed |
| pdf-limited.eager | answer | 6624 | 4864 | 23 | 2741 | completed |
| pdf-limited.deferred | source | 5896 | 1664 | 14 | 2444 | completed |
| pdf-limited.deferred | answer | 6029 | 3840 | 23 | 1895 | completed |
| read-zh.first | source | 11177 | 1664 | 14 | 2607 | completed |
| read-zh.first | answer | 11557 | 11008 | 17 | 2958 | completed |
| read-zh.deferred | source | 11028 | 1664 | 14 | 2260 | completed |
| read-zh.deferred | answer | 11408 | 9984 | 17 | 2088 | completed |
| read-zh.eager | source | 10882 | 1792 | 14 | 3413 | completed |
| read-zh.eager | answer | 11262 | 10752 | 17 | 2449 | completed |
| pdf-open.eager | source | 10607 | 0 | 14 | 2657 | completed |
| pdf-open.eager | answer | 20446 | 9984 | 14 | 2808 | completed |
| pdf-open.deferred | source | 10753 | 3712 | 14 | 2328 | completed |
| pdf-open.deferred | read | 10845 | 9984 | 49 | 2521 | completed |
| pdf-open.deferred | answer | 11424 | 9984 | 14 | 2310 | completed |
| pdf-open.first | source | 10902 | 1792 | 35 | 4837 | completed |
| pdf-open.first | answer | 11552 | 10752 | 14 | 3177 | completed |
| pdf-late.first | source | 10902 | 1664 | 40 | 2939 | completed |
| pdf-late.first | answer | 11577 | 9984 | 14 | 3748 | completed |
| pdf-late.deferred | source | 10753 | 5760 | 14 | 2508 | completed |
| pdf-late.deferred | read | 10847 | 9984 | 50 | 2295 | completed |
| pdf-late.deferred | answer | 11427 | 9984 | 14 | 2056 | completed |
| pdf-late.eager | source | 10607 | 0 | 14 | 2884 | completed |
| pdf-late.eager | answer | 36640 | 9984 | 14 | 2745 | completed |
