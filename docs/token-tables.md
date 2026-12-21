## o200k_base

### Default plugin vs no plugin

| Case | Route | Off | On | Added | Repeated |
| --- | --- | ---: | ---: | ---: | ---: |
| chart | code | 1292 | 2477 | 1185 | 1185 |
| chart | direct | 1185 | 2477 | 1292 | 1185 |
| extract | code | 27 | 27 | 0 | 0 |
| extract | direct | 47 | 47 | 0 | 0 |
| pair | code | 1307 | 2529 | 1222 | 1196 |
| render | code | 14 | 14 | 0 | 0 |
| render | direct | 14 | 14 | 0 | 0 |
| repeat | code | 2397 | 4608 | 2211 | 2185 |
| screen | code | 11 | 11 | 0 | 0 |
| screen | direct | 11 | 11 | 0 | 0 |
| screen-typed | code | 15 | 26 | 11 | 11 |
| screen-typed | direct | 11 | 26 | 15 | 11 |
| triple | code | 1328 | 2577 | 1249 | 1210 |

### Deduplication vs default plugin

| Case | Route | Default | Deduplicated | Saved | Reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| chart | code | 2477 | 1292 | 1185 | 47.8% |
| chart | direct | 2477 | 1292 | 1185 | 47.8% |
| extract | code | 27 | 27 | 0 | 0.0% |
| extract | direct | 47 | 47 | 0 | 0.0% |
| pair | code | 2529 | 1344 | 1185 | 46.9% |
| render | code | 14 | 14 | 0 | 0.0% |
| render | direct | 14 | 14 | 0 | 0.0% |
| repeat | code | 4608 | 2423 | 2185 | 47.4% |
| screen | code | 11 | 11 | 0 | 0.0% |
| screen | direct | 11 | 11 | 0 | 0.0% |
| screen-typed | code | 26 | 26 | 0 | 0.0% |
| screen-typed | direct | 26 | 26 | 0 | 0.0% |
| triple | code | 2577 | 1392 | 1185 | 46.0% |
| Total | all | 14844 | 7919 | 6925 | 46.7% |

## cl100k_base

### Default plugin vs no plugin

| Case | Route | Off | On | Added | Repeated |
| --- | --- | ---: | ---: | ---: | ---: |
| chart | code | 1287 | 2470 | 1183 | 1183 |
| chart | direct | 1183 | 2470 | 1287 | 1183 |
| extract | code | 26 | 26 | 0 | 0 |
| extract | direct | 47 | 47 | 0 | 0 |
| pair | code | 1302 | 2522 | 1220 | 1194 |
| render | code | 15 | 15 | 0 | 0 |
| render | direct | 15 | 15 | 0 | 0 |
| repeat | code | 2386 | 4593 | 2207 | 2181 |
| screen | code | 11 | 11 | 0 | 0 |
| screen | direct | 11 | 11 | 0 | 0 |
| screen-typed | code | 15 | 26 | 11 | 11 |
| screen-typed | direct | 11 | 26 | 15 | 11 |
| triple | code | 1323 | 2571 | 1248 | 1209 |

### Deduplication vs default plugin

| Case | Route | Default | Deduplicated | Saved | Reduction |
| --- | --- | ---: | ---: | ---: | ---: |
| chart | code | 2470 | 1287 | 1183 | 47.9% |
| chart | direct | 2470 | 1287 | 1183 | 47.9% |
| extract | code | 26 | 26 | 0 | 0.0% |
| extract | direct | 47 | 47 | 0 | 0.0% |
| pair | code | 2522 | 1339 | 1183 | 46.9% |
| render | code | 15 | 15 | 0 | 0.0% |
| render | direct | 15 | 15 | 0 | 0.0% |
| repeat | code | 4593 | 2412 | 2181 | 47.5% |
| screen | code | 11 | 11 | 0 | 0.0% |
| screen | direct | 11 | 11 | 0 | 0.0% |
| screen-typed | code | 26 | 26 | 0 | 0.0% |
| screen-typed | direct | 26 | 26 | 0 | 0.0% |
| triple | code | 2571 | 1388 | 1183 | 46.0% |
| Total | all | 14803 | 7890 | 6913 | 46.7% |
