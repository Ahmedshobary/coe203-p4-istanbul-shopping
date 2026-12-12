# Project 4 contribution: Ahmet Şubari

- GitHub: `Ahmedshobary`
- Project: Online Retail II

I chose UCI Online Retail II as the dataset for Project 4. I used AI assistance to draft the pandas cleaning pipeline, the SQLite-backed dashboard, the cleaning report, and the presentation.

## Examples from the dataset

- **Invoice 500237, stock code 20681:** The same line appears twice. The source has no unique line ID, so the pipeline flags the repeat and lets the dashboard compare gross sales with and without it.
- **Invoice 489660:** The description says “lost” and the quantity is −1,043. The pipeline keeps this line separate from customer cancellations rather than treating every negative quantity as a return.

See the [cleaning report](../CLEANING_REPORT.md) for the full set of decisions and results.
