# Cleaning report

Source: [UCI Online Retail II](https://doi.org/10.24432/C5CG6D), worksheet
`Year 2009-2010`. A row represents an invoice line. Invoice identifiers
repeat across items; using an invoice number as a unique row key would lose items.
Coverage ends on December 9, 2010, so that month is partial.

| Issue | Raw rows | Impact and treatment |
| --- | ---: | --- |
| Exact repeated raw lines beyond the first | 6,865 | Identical lines might be repeated entries or real purchases. No unique line ID is available. Flag with `duplicated(keep="first")`; retain by default and provide an exclusion toggle. |
| Stock-code formatting | 1,495 | Identical identifiers could split across case or surrounding whitespace. Use `.str.strip().str.upper()`. |
| Description formatting | 99,583 | Surrounding whitespace can produce inconsistent display values. Use `.str.strip()`; preserve description case. |
| Missing or blank descriptions | 2,928 | A missing label does not establish that a line is invalid. Keep missing; use normalized stock code as the item identifier. |
| Missing or unusable customer IDs | 107,927 | Filling missing IDs creates a fictitious buyer. Parse with `to_numeric`, use nullable `Int64`, and keep qualifying anonymous sales in gross totals. |
| C-prefixed invoices | 10,206 | Mixing them with sales would change gross into a different measure. Use `.str.startswith("C")`; preserve as cancellations. |
| Negative quantity without C | 2,121 | Some descriptions read “lost” or “short”, so do not label all negative entries as customer returns. Separate with a Boolean mask. |
| Nonpositive price | 3,690 | Zero-price records do not contribute to paid gross merchandise sales; negative prices can be adjustments. Preserve the lines for audit, not as paid sales. |
| Listed non-merchandise codes | 2,881 | Known postage, fees, discounts and manual/adjustment codes do not belong in the merchandise metric. Classify using `.isin()`; the list is not a complete product taxonomy. |
| Missing keys, unusable dates or numeric fields | 0 | Check required identifiers, timestamps and whole-unit quantities. Keep malformed source rows in `rejected_lines`, with worksheet row number. |
| Missing country / zero quantity | 0 / 0 | Group unknown countries under Unknown. Preserve zero-quantity lines outside paid sales. |

Raw issue counts overlap. Storage assigns a single type: cancellation takes
precedence over negative quantity, then nonpositive price/zero quantity, then
non-merchandise, then sale. For example, some negative quantities also have
a zero price. Source invoice C489449 has multiple cancellation lines; invoice
489660 contains a negative stock adjustment marked “lost”. Invoice 500237
contains an exact repeated sales line for stock code 20681.

## Reconciliation and interpretation

- 525,461 stored lines and 0 rejected. The five stored types are 509,316 sales,
  10,206 cancellations, 2,121 negative quantities without C, 1,569 nonpositive
  lines and 2,249 non-merchandise lines.
- Values use integer ten-thousandths of a pound for exact aggregation at source
  precision. Sales use quantity × unit price only on qualifying lines.
- Gross merchandise sales were £9,840,044.31 (pre-cancellation, excluding
  classified non-merchandise), versus £9,805,943.60 without exact repeats.
  The £34,100.71 difference is sensitivity to a data decision, not a measured error.
- 102,995 qualifying sales lines lacked a buyer ID. Those lines account for
  £1,166,420.22 of gross sales. Excluding them would materially understate sales.
- The UK accounts for about 86.3% of retained gross merchandise sales. November
  2010 is the highest full month in the worksheet (about £1.44M). Do not infer
  a seasonal pattern from one year or compare partial December as a full month.
