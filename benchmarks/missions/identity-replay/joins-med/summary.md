# loci's joins of the agent's unlinked sightings (identity: as stored)

A diagnostic, never a gate. Truth by visibility boxes (IoU 0.3; 0.5 in the last column).

| scene | model | loop | stores | joins | right | wrong | unmatched | precision | wrong first/missed | precision at IoU 0.5 | refs right/wrong | `new` left new, first/missed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| car | sonnetmed | digest | 10 | 3 | 1 | 2 | 0 | 0.33 | 2/0 | 0.33 | 307/4 | 45/3 |
| car | sonnetmed | header | 10 | 33 | 9 | 5 | 19 | 0.64 | 4/1 | 0.64 | 296/4 | 45/4 |
| car | sonnetmed | header+digest | 10 | 23 | 6 | 5 | 12 | 0.55 | 5/0 | 0.50 | 305/5 | 38/1 |
| car | sonnetmed | plain | 10 | 4 | 1 | 1 | 2 | 0.50 | 1/0 | 0.50 | 304/3 | 53/5 |
| home | sonnetmed | digest | 11 | 15 | 0 | 3 | 12 | 0.00 | 2/1 | 0.00 | 389/102 | 124/54 |
| home | sonnetmed | header | 11 | 113 | 10 | 26 | 77 | 0.28 | 18/8 | 0.35 | 384/89 | 107/34 |
| home | sonnetmed | header+digest | 11 | 104 | 10 | 28 | 66 | 0.26 | 16/12 | 0.32 | 367/96 | 105/40 |
| home | sonnetmed | plain | 11 | 19 | 1 | 3 | 15 | 0.25 | 3/0 | 0.33 | 398/83 | 126/61 |

## By the join's p

| scene | p | joins | right | wrong | precision |
|---|---|---|---|---|---|
| car | 0.5-0.8 | 46 | 11 | 13 | 0.46 |
| car | 0.8-0.95 | 11 | 1 | 0 | 1.00 |
| car | 0.95-1 | 6 | 5 | 0 | 1.00 |
| home | 0.5-0.8 | 63 | 4 | 24 | 0.14 |
| home | 0.8-0.95 | 67 | 3 | 20 | 0.13 |
| home | 0.95-1 | 121 | 14 | 16 | 0.47 |
