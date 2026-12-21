# Prefix and cost sensitivity

See [method and definitions](cache.md). Local counts use o200k_base. USD scenarios vary the fraction of repeated prefix tokens charged at the cached rate.

| Plan | Requests | Input | Generated | Total | Matched prefix | USD 0% | USD 50% | USD 100% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| eager | 24 | 210452 | 525 | 210977 | 97568 | 1.068010 | 0.848482 | 0.628954 |
| serial | 44 | 373106 | 1077 | 374183 | 212146 | 1.897840 | 1.420511 | 0.943183 |
| stable-serial | 44 | 374798 | 1087 | 375885 | 267900 | 1.906600 | 1.303825 | 0.701050 |
| batch | 34 | 289282 | 938 | 290220 | 128112 | 1.474550 | 1.186298 | 0.898046 |
| stable-batch | 34 | 292122 | 948 | 293070 | 184831 | 1.489050 | 1.073180 | 0.657311 |
| preview | 24 | 202775 | 525 | 203300 | 54087 | 1.029625 | 0.907929 | 0.786234 |
| stable-preview | 24 | 204688 | 525 | 205213 | 98976 | 1.039190 | 0.816494 | 0.593798 |
| stable-batch-full | 44 | 403585 | 1175 | 404760 | 274949 | 2.053175 | 1.434540 | 0.815905 |

## By case

| Case | Plan | Requests | Input | Generated | Matched prefix |
| --- | --- | ---: | ---: | ---: | ---: |
| ocr-en.code | batch | 3 | 19880 | 102 | 7050 |
| ocr-en.code | eager | 2 | 15142 | 61 | 6272 |
| ocr-en.code | preview | 2 | 13088 | 61 | 400 |
| ocr-en.code | serial | 4 | 26438 | 117 | 13622 |
| ocr-en.code | stable-batch-full | 4 | 30083 | 129 | 20091 |
| ocr-en.code | stable-batch | 3 | 20082 | 101 | 13120 |
| ocr-en.code | stable-preview | 2 | 13213 | 61 | 6389 |
| ocr-en.code | stable-serial | 4 | 26549 | 117 | 19607 |
| ocr-en.direct | batch | 3 | 30954 | 67 | 15321 |
| ocr-en.direct | eager | 2 | 22547 | 27 | 9990 |
| ocr-en.direct | preview | 2 | 20484 | 27 | 4994 |
| ocr-en.direct | serial | 4 | 41183 | 85 | 25567 |
| ocr-en.direct | stable-batch-full | 4 | 44831 | 91 | 31156 |
| ocr-en.direct | stable-batch | 3 | 31162 | 70 | 20517 |
| ocr-en.direct | stable-preview | 2 | 20612 | 27 | 10111 |
| ocr-en.direct | stable-serial | 4 | 41288 | 83 | 30671 |
| ocr-zh.code | batch | 3 | 19937 | 109 | 7057 |
| ocr-zh.code | eager | 2 | 13801 | 67 | 6270 |
| ocr-zh.code | preview | 2 | 13144 | 67 | 400 |
| ocr-zh.code | serial | 4 | 26464 | 117 | 13617 |
| ocr-zh.code | stable-batch-full | 4 | 28643 | 131 | 20139 |
| ocr-zh.code | stable-batch | 3 | 20130 | 109 | 13120 |
| ocr-zh.code | stable-preview | 2 | 13255 | 67 | 6387 |
| ocr-zh.code | stable-serial | 4 | 26609 | 123 | 19619 |
| ocr-zh.direct | batch | 3 | 30998 | 71 | 15325 |
| ocr-zh.direct | eager | 2 | 21193 | 32 | 9992 |
| ocr-zh.direct | preview | 2 | 20528 | 32 | 4994 |
| ocr-zh.direct | serial | 4 | 41230 | 88 | 25574 |
| ocr-zh.direct | stable-batch-full | 4 | 43377 | 96 | 31209 |
| ocr-zh.direct | stable-batch | 3 | 31206 | 72 | 20523 |
| ocr-zh.direct | stable-preview | 2 | 20648 | 32 | 10107 |
| ocr-zh.direct | stable-serial | 4 | 41349 | 88 | 30687 |
| pdf-limited.code | batch | 3 | 20279 | 105 | 7081 |
| pdf-limited.code | eager | 2 | 13538 | 63 | 6272 |
| pdf-limited.code | preview | 2 | 13449 | 63 | 400 |
| pdf-limited.code | serial | 4 | 26824 | 116 | 13662 |
| pdf-limited.code | stable-batch-full | 4 | 29377 | 128 | 20472 |
| pdf-limited.code | stable-batch | 3 | 20475 | 106 | 13147 |
| pdf-limited.code | stable-preview | 2 | 13567 | 63 | 6387 |
| pdf-limited.code | stable-serial | 4 | 26989 | 126 | 19674 |
| pdf-limited.direct | batch | 3 | 31361 | 73 | 15355 |
| pdf-limited.direct | eager | 2 | 20938 | 30 | 9993 |
| pdf-limited.direct | preview | 2 | 20857 | 30 | 4994 |
| pdf-limited.direct | serial | 4 | 41604 | 85 | 25625 |
| pdf-limited.direct | stable-batch-full | 4 | 44149 | 97 | 31560 |
| pdf-limited.direct | stable-batch | 3 | 31557 | 74 | 20548 |
| pdf-limited.direct | stable-preview | 2 | 20975 | 30 | 10112 |
| pdf-limited.direct | stable-serial | 4 | 41721 | 87 | 30738 |
| pdf-one.code | batch | 3 | 20176 | 97 | 7031 |
| pdf-one.code | eager | 2 | 13302 | 54 | 6272 |
| pdf-one.code | preview | 2 | 13294 | 54 | 6268 |
| pdf-one.code | serial | 4 | 26691 | 107 | 13572 |
| pdf-one.code | stable-batch-full | 4 | 28837 | 119 | 20372 |
| pdf-one.code | stable-batch | 3 | 20378 | 96 | 13099 |
| pdf-one.code | stable-preview | 2 | 13536 | 54 | 6389 |
| pdf-one.code | stable-serial | 4 | 26818 | 107 | 19565 |
| pdf-one.direct | batch | 3 | 31244 | 64 | 15301 |
| pdf-one.direct | eager | 2 | 20694 | 23 | 9988 |
| pdf-one.direct | preview | 2 | 20686 | 23 | 9984 |
| pdf-one.direct | serial | 4 | 41469 | 82 | 25535 |
| pdf-one.direct | stable-batch-full | 4 | 43605 | 88 | 31458 |
| pdf-one.direct | stable-batch | 3 | 31464 | 65 | 20503 |
| pdf-one.direct | stable-preview | 2 | 20928 | 23 | 10105 |
| pdf-one.direct | stable-serial | 4 | 41568 | 78 | 30636 |
| pdf-short.code | batch | 2 | 12792 | 61 | 6268 |
| pdf-short.code | eager | 2 | 12792 | 61 | 6268 |
| pdf-short.code | preview | 2 | 12792 | 61 | 6268 |
| pdf-short.code | serial | 2 | 12796 | 61 | 6270 |
| pdf-short.code | stable-batch-full | 2 | 13194 | 61 | 6469 |
| pdf-short.code | stable-batch | 2 | 13190 | 61 | 6467 |
| pdf-short.code | stable-preview | 2 | 13026 | 61 | 6385 |
| pdf-short.code | stable-serial | 2 | 13034 | 61 | 6389 |
| pdf-short.direct | batch | 2 | 20237 | 28 | 9989 |
| pdf-short.direct | eager | 2 | 20245 | 28 | 9993 |
| pdf-short.direct | preview | 2 | 20241 | 28 | 9991 |
| pdf-short.direct | serial | 2 | 20249 | 28 | 9995 |
| pdf-short.direct | stable-batch-full | 2 | 20643 | 28 | 10192 |
| pdf-short.direct | stable-batch | 2 | 20635 | 28 | 10188 |
| pdf-short.direct | stable-preview | 2 | 20479 | 28 | 10110 |
| pdf-short.direct | stable-serial | 2 | 20483 | 28 | 10112 |
| pdf-three.code | batch | 3 | 20178 | 96 | 7032 |
| pdf-three.code | eager | 2 | 14436 | 55 | 6272 |
| pdf-three.code | preview | 2 | 13410 | 55 | 400 |
| pdf-three.code | serial | 4 | 26706 | 112 | 13580 |
| pdf-three.code | stable-batch-full | 4 | 31044 | 118 | 20377 |
| pdf-three.code | stable-batch | 3 | 20377 | 98 | 13097 |
| pdf-three.code | stable-preview | 2 | 13529 | 55 | 6389 |
| pdf-three.code | stable-serial | 4 | 26805 | 108 | 19555 |
| pdf-three.direct | batch | 3 | 31246 | 65 | 15302 |
| pdf-three.direct | eager | 2 | 21824 | 24 | 9986 |
| pdf-three.direct | preview | 2 | 20802 | 24 | 4994 |
| pdf-three.direct | serial | 4 | 41452 | 79 | 25527 |
| pdf-three.direct | stable-batch-full | 4 | 45802 | 89 | 31454 |
| pdf-three.direct | stable-batch | 3 | 31466 | 68 | 20502 |
| pdf-three.direct | stable-preview | 2 | 20920 | 24 | 10105 |
| pdf-three.direct | stable-serial | 4 | 41585 | 81 | 30647 |
