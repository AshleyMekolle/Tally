# Evaluation results

All invoices are synthetic and were made by me. Real invoices will vary more.

| Test | Invoices | Read fully correctly | Right problems and amounts |
|---|---|---|---|
| Known invoices | 7 | 7 | 7 |
| Unseen invoices, first run | 20 | 17 | 15 |
| Same 20, after first fixes | 20 | 18 | 19 |

The first run is the fair score. The later run only shows that the fixes work,
because I had already seen those invoices.

## What went wrong in the first run

- 4 problems were missed because a French product name was not in the dictionary.
- 1 problem was missed because the quantity was copied into the product name.
- 1 invoice was misread, but the right problem was still found.

## What I changed

- Added the missing French product names.
- Python now removes quantities and prices from product names.
- The prompt now asks for the full product name with its packaging.

The last two misread invoices passed when tested alone after the final fix.
A full run on the final code has not been done yet.