# COE203 P4 prototype ·

This is a working draft built around the published course topic (data cleaning,
analysis and visualization), **not yet matched to the Blackboard assignment**.
Confirm that the topic, input format, required analyses and permitted assistance
match the brief before adapting or submitting it.

## Run it
Python 3.10+ recommended. In Terminal, open this folder and run:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python analyze.py --input example/demo.csv --out demo-output
python -m unittest discover -s tests -v
```

For the real dataset, download and extract `customer_shopping_data.csv` from
[Mehmet Tahir Aslan, Customer Shopping Dataset – Retail Sales Data](https://www.kaggle.com/datasets/mehmettahiraslan/customer-shopping-dataset).
The raw file is not redistributed in this package. Run:

```sh
python analyze.py --input /path/to/customer_shopping_data.csv --out full-output
```
