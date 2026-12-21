# Autonomous reading results

[Protocol](choice.md) · [Responses, tool reads and usage](../evidence/choice.jsonl)

USD uses observed usage and standard text rates. Seconds include the source and model steps after server preparation. Cached input is included once.

| Plan | Exact | API calls | Read attempts | Input | Cached | Output | Tokens | USD | Model wait s | Total s | Median s |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| eager | 6/6 | 6 | 0 | 7554 | 0 | 145 | 7699 | 0.042120 | 15.965 | 20.527 | 2.9880 |
| single | 5/6 | 10 | 4 | 11684 | 0 | 281 | 11965 | 0.066850 | 26.200 | 30.527 | 4.8930 |
| adaptive | 6/6 | 10 | 4 | 9361 | 0 | 340 | 9701 | 0.057005 | 25.878 | 30.153 | 5.0190 |
| all | 17/18 | 26 | 8 | 28599 | 0 | 766 | 29365 | 0.165975 | 68.043 | 81.207 | 4.2205 |

## Individual trials in execution order

| Task | Mode | Plan | Reads | Exact | Input | Cached | Output | USD | Model wait s | Total s |
| --- | --- | --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ocr-en | code | eager | initial | yes | 2531 | 0 | 18 | 0.013195 | 4.506 | 5.963 |
| ocr-en | code | single | full | yes | 3621 | 0 | 52 | 0.019665 | 7.797 | 9.025 |
| ocr-en | code | adaptive | initial | yes | 650 | 0 | 18 | 0.003790 | 5.524 | 6.612 |
| pdf-three | direct | eager | initial | yes | 1805 | 0 | 19 | 0.009595 | 2.310 | 2.817 |
| pdf-three | direct | adaptive | slice | yes | 3034 | 0 | 62 | 0.017030 | 4.870 | 5.360 |
| pdf-three | direct | single | full | yes | 3906 | 0 | 54 | 0.021150 | 4.290 | 4.784 |
| word-en | code | single | full | yes | 1184 | 0 | 57 | 0.007630 | 4.376 | 5.002 |
| word-en | code | eager | initial | yes | 603 | 0 | 23 | 0.003705 | 2.588 | 3.159 |
| word-en | code | adaptive | full | yes | 1304 | 0 | 57 | 0.008230 | 4.090 | 4.678 |
| ocr-zh | direct | single | full | yes | 2133 | 0 | 78 | 0.013005 | 6.105 | 7.055 |
| ocr-zh | direct | adaptive | batch(3) rejected + batch(3) | yes | 2677 | 0 | 163 | 0.018275 | 6.857 | 7.871 |
| ocr-zh | direct | eager | initial | yes | 1215 | 0 | 45 | 0.007425 | 2.799 | 3.763 |
| pdf-limited | code | adaptive | initial | yes | 1009 | 0 | 23 | 0.005735 | 2.609 | 3.116 |
| pdf-limited | code | eager | initial | yes | 953 | 0 | 23 | 0.005455 | 2.022 | 2.529 |
| pdf-limited | code | single | initial | no | 393 | 0 | 23 | 0.002655 | 1.805 | 2.306 |
| read-zh | direct | adaptive | initial | yes | 687 | 0 | 17 | 0.003945 | 1.928 | 2.516 |
| read-zh | direct | single | initial | yes | 447 | 0 | 17 | 0.002745 | 1.827 | 2.355 |
| read-zh | direct | eager | initial | yes | 447 | 0 | 17 | 0.002745 | 1.740 | 2.296 |
