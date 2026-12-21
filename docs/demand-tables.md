# On-demand read costs

¹ Outputs count each returned text once. They are already inside History.
Total adds Reader, History, Generated and Other. See [methods](on-demand.md).
The code- rows use only the five eligible Code Mode cases.

## o200k_base

| Plan | Cases | Outputs¹ | Reader | History | Generated | Other | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline | 12 | 13488 | 0 | 15316 | 525 | 195108 | 210949 |
| preview | 12 | 868 | 1190 | 2138 | 525 | 195088 | 198941 |
| field | 12 | 884 | 2380 | 4543 | 811 | 276375 | 284109 |
| page | 12 | 4943 | 2380 | 8825 | 849 | 276369 | 288423 |
| both | 12 | 4961 | 3570 | 12036 | 1143 | 357654 | 374403 |
| full | 12 | 20609 | 2380 | 25124 | 761 | 276351 | 304616 |
| code-known-field | 5 | 61 | 0 | 739 | 363 | 62680 | 63782 |
| code-known-page | 5 | 2081 | 0 | 2865 | 365 | 62708 | 65938 |
| code-field | 5 | 303 | 1190 | 2221 | 443 | 94026 | 97880 |
| code-page | 5 | 2331 | 1190 | 4363 | 462 | 94020 | 100035 |
| code-baseline | 5 | 6604 | 0 | 7503 | 300 | 62688 | 70491 |

### Total by case

| Case | Route | baseline | preview | field | page | both | full |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | code | 15203 | 12899 | 19574 | 19801 | 26557 | 22518 |
| ocr-en | direct | 22578 | 20270 | 30624 | 30840 | 41294 | 33570 |
| ocr-zh | code | 13864 | 12906 | 19582 | 19851 | 26631 | 20984 |
| ocr-zh | direct | 21221 | 20277 | 30637 | 30897 | 41352 | 32042 |
| pdf-limited | code | 13593 | 12929 | 19633 | 20192 | 26962 | 21139 |
| pdf-limited | direct | 20964 | 20301 | 30689 | 31242 | 41719 | 32183 |
| pdf-one | code | 13344 | 12871 | 19532 | 20097 | 26828 | 20637 |
| pdf-one | direct | 20713 | 20243 | 30583 | 31134 | 41541 | 31694 |
| pdf-short | code | 12865 | 12853 | 12853 | 12853 | 12853 | 12853 |
| pdf-short | direct | 20265 | 20265 | 20265 | 20265 | 20265 | 20265 |
| pdf-three | code | 14487 | 12889 | 19559 | 20094 | 26824 | 22846 |
| pdf-three | direct | 21852 | 20238 | 30578 | 31157 | 41577 | 33885 |
| Total | all | 210949 | 198941 | 284109 | 288423 | 374403 | 304616 |

### Output text by case

| Case | Route | baseline | preview | field | page | both | full |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | code | 2404 | 58 | 59 | 269 | 269 | 2916 |
| ocr-en | direct | 2395 | 57 | 58 | 269 | 272 | 2909 |
| ocr-zh | code | 1096 | 57 | 58 | 310 | 312 | 1432 |
| ocr-zh | direct | 1107 | 58 | 59 | 313 | 315 | 1447 |
| pdf-limited | code | 823 | 84 | 86 | 609 | 610 | 1519 |
| pdf-limited | direct | 823 | 85 | 87 | 607 | 611 | 1517 |
| pdf-one | code | 605 | 48 | 50 | 573 | 573 | 1105 |
| pdf-one | direct | 605 | 47 | 49 | 570 | 572 | 1107 |
| pdf-short | code | 123 | 123 | 123 | 123 | 123 | 123 |
| pdf-short | direct | 155 | 155 | 155 | 155 | 155 | 155 |
| pdf-three | code | 1676 | 48 | 50 | 570 | 573 | 3190 |
| pdf-three | direct | 1676 | 48 | 50 | 575 | 576 | 3189 |
| Total | all | 13488 | 868 | 884 | 4943 | 4961 | 20609 |

## cl100k_base

| Plan | Cases | Outputs¹ | Reader | History | Generated | Other | Total |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| baseline | 12 | 13731 | 0 | 15594 | 505 | 193800 | 209899 |
| preview | 12 | 922 | 1160 | 2181 | 505 | 193788 | 197634 |
| field | 12 | 938 | 2320 | 4620 | 792 | 274532 | 282264 |
| page | 12 | 5031 | 2320 | 8932 | 822 | 274520 | 286594 |
| both | 12 | 5047 | 3480 | 12152 | 1105 | 355268 | 372005 |
| full | 12 | 21072 | 2320 | 25666 | 737 | 274502 | 303225 |
| code-known-field | 5 | 72 | 0 | 745 | 358 | 62464 | 63567 |
| code-known-page | 5 | 2108 | 0 | 2898 | 360 | 62488 | 65746 |
| code-field | 5 | 318 | 1160 | 2248 | 438 | 93696 | 97542 |
| code-page | 5 | 2365 | 1160 | 4411 | 455 | 93690 | 99716 |
| code-baseline | 5 | 6713 | 0 | 7631 | 295 | 62468 | 70394 |

### Total by case

| Case | Route | baseline | preview | field | page | both | full |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | code | 15157 | 12850 | 19498 | 19725 | 26462 | 22443 |
| ocr-en | direct | 22402 | 20091 | 30359 | 30567 | 40921 | 33294 |
| ocr-zh | code | 13934 | 12862 | 19516 | 19805 | 26558 | 21144 |
| ocr-zh | direct | 21159 | 20098 | 30372 | 30650 | 41017 | 32001 |
| pdf-limited | code | 13561 | 12892 | 19583 | 20137 | 26899 | 21100 |
| pdf-limited | direct | 20801 | 20132 | 30439 | 30995 | 41387 | 31952 |
| pdf-one | code | 13299 | 12824 | 19464 | 20028 | 26724 | 20564 |
| pdf-one | direct | 20537 | 20069 | 30325 | 30861 | 41176 | 31421 |
| pdf-short | code | 12831 | 12823 | 12823 | 12823 | 12823 | 12823 |
| pdf-short | direct | 20098 | 20098 | 20098 | 20098 | 20098 | 20098 |
| pdf-three | code | 14443 | 12837 | 19481 | 20021 | 26728 | 22767 |
| pdf-three | direct | 21677 | 20058 | 30306 | 30884 | 41212 | 33618 |
| Total | all | 209899 | 197634 | 282264 | 286594 | 372005 | 303225 |

### Output text by case

| Case | Route | baseline | preview | field | page | both | full |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | code | 2401 | 58 | 59 | 269 | 270 | 2909 |
| ocr-en | direct | 2394 | 59 | 60 | 269 | 271 | 2901 |
| ocr-zh | code | 1209 | 58 | 59 | 340 | 342 | 1662 |
| ocr-zh | direct | 1220 | 60 | 61 | 342 | 345 | 1676 |
| pdf-limited | code | 831 | 95 | 97 | 616 | 618 | 1537 |
| pdf-limited | direct | 831 | 95 | 97 | 615 | 618 | 1536 |
| pdf-one | code | 602 | 50 | 52 | 572 | 570 | 1100 |
| pdf-one | direct | 602 | 49 | 51 | 567 | 569 | 1101 |
| pdf-short | code | 134 | 134 | 134 | 134 | 134 | 134 |
| pdf-short | direct | 167 | 167 | 167 | 167 | 167 | 167 |
| pdf-three | code | 1670 | 49 | 51 | 568 | 570 | 3174 |
| pdf-three | direct | 1670 | 48 | 50 | 572 | 573 | 3175 |
| Total | all | 13731 | 922 | 938 | 5031 | 5047 | 21072 |
