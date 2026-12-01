# loci's joins of the agent's unlinked sightings (identity: as stored)

A diagnostic, never a gate. Truth by visibility boxes (IoU 0.3; 0.5 in the last column).

| scene | model | loop | stores | joins | right | wrong | unmatched | precision | wrong first/missed | precision at IoU 0.5 | refs right/wrong | `new` left new, first/missed |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| car | haiku | plain | 10 | 51 | 0 | 0 | 51 | - | 0/0 | - | 12/1 | 22/41 |
| car | haiku | recall | 10 | 2 | 0 | 0 | 2 | - | 0/0 | - | 9/1 | 15/3 |
| car | sonnet | plain | 10 | 76 | 18 | 3 | 55 | 0.86 | 3/0 | 0.85 | 251/86 | 71/14 |
| car | sonnet | recall | 10 | 46 | 9 | 6 | 31 | 0.60 | 6/0 | 0.64 | 255/100 | 75/8 |
| home | haiku | plain | 11 | 87 | 1 | 4 | 82 | 0.20 | 1/3 | 0.00 | 60/37 | 101/76 |
| home | haiku | recall | 11 | 4 | 0 | 0 | 4 | - | 0/0 | - | 37/33 | 67/32 |
| home | sonnet | plain | 11 | 229 | 20 | 37 | 172 | 0.35 | 22/15 | 0.44 | 298/148 | 107/45 |
| home | sonnet | recall | 11 | 237 | 19 | 30 | 188 | 0.39 | 19/11 | 0.36 | 298/156 | 115/51 |

## By the join's p

| scene | p | joins | right | wrong | precision |
|---|---|---|---|---|---|
| car | 0.5-0.8 | 116 | 20 | 9 | 0.69 |
| car | 0.8-0.95 | 42 | 4 | 0 | 1.00 |
| car | 0.95-1 | 17 | 3 | 0 | 1.00 |
| home | 0.5-0.8 | 151 | 6 | 35 | 0.15 |
| home | 0.8-0.95 | 166 | 7 | 27 | 0.21 |
| home | 0.95-1 | 240 | 27 | 9 | 0.75 |
