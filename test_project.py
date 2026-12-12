import tempfile
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from urllib.request import urlopen

import pandas as pd

from pipeline import clean, build, COLUMNS, SHEET
from dashboard import make_handler, sales_data

def sample():
    rows = [
        [" 101 ", " a ", " mug ", 2, "2010-11-03", 2.1234, None, " UK "],
        [" 101 ", " a ", " mug ", 2, "2010-11-03", 2.1234, None, " UK "],
        [" 101 ", "12345B", None, 1, "2010-11-03", 1.25, 4, "UK"],
        ["c102","A","return",-1,"2010-11-04",2.1234,4,"UK"],
        ["103","A","lost",-2,"2010-11-04",0,None,"UK"],
        ["104","A","promo",2,"2010-11-04",0,4,None],
        ["105","POST","postage",1,"2010-11-04",5,4,"UK"],
        ["106","A","bad date",1,"invalid",2,4,"UK"],
    ]
    return pd.DataFrame(rows,columns=list(COLUMNS))

class ProjectTests(unittest.TestCase):
    def test_raw_grain_and_duplicates(self):
        rows, _, _ = clean(sample())
        self.assertEqual(rows.invoice.eq("101").sum(),3)
        self.assertEqual(rows.exact_repeat.sum(),1)
        self.assertEqual(rows.loc[0,"stock_code"],"A")
    def test_missing_values_and_rejection(self):
        rows, rejected, audit = clean(sample())
        self.assertTrue(pd.isna(rows.loc[0,"customer_id"]))
        self.assertTrue(pd.isna(rows.loc[2,"description"]))
        self.assertEqual(rows.loc[5,"country"],"Unknown")
        self.assertEqual(rejected.iloc[0].sheet_row,9)
        self.assertEqual(audit.loc[audit.problem.eq("Nonpositive unit price"),"rows"].iat[0],2)
    def test_classification_and_precision(self):
        rows,_,_ = clean(sample())
        self.assertEqual(list(rows.kind),["sale","sale","sale","cancellation","negative","nonpositive","non_item"])
        self.assertEqual(rows.loc[0,"value_4dp"],42468)
        self.assertEqual(rows.loc[3,"value_4dp"],-21234)
    def test_database_and_filters(self):
        with tempfile.TemporaryDirectory() as tmp:
            book, db = Path(tmp)/"data.xlsx",Path(tmp)/"retail.sqlite"
            sample().to_excel(book, sheet_name=SHEET, index=False)
            result = build(book,db)
            self.assertEqual((result["stored_rows"], result["rejected_rows"]),(7,1))
            self.assertEqual(sales_data(db,"UK")[0],(97436,3,1,1,2))
            self.assertEqual(sales_data(db,"UK",True)[0],(54968,2,1,1,1))
            self.assertEqual(sales_data(db,"Never")[0],(0,0,0,0,0))
    def test_dashboard_through_http(self):
        with tempfile.TemporaryDirectory() as tmp:
            book, db = Path(tmp)/"data.xlsx",Path(tmp)/"retail.sqlite"
            sample().to_excel(book, sheet_name=SHEET,index=False)
            build(book,db)
            with ThreadingHTTPServer(("127.0.0.1",0),make_handler(db)) as server:
                t = threading.Thread(target=server.serve_forever, daemon=True)
                t.start()
                try:
                    link = f"http://127.0.0.1:{server.server_port}"
                    self.assertIn("Data-quality notice",urlopen(link+"/?country=UK&omit=1").read().decode())
                    self.assertIn("Cancellation prefix C",urlopen(link+"/pipeline").read().decode())
                    self.assertTrue(urlopen(link+"/chart?view=country").read().startswith(b"\x89PNG"))
                    self.assertTrue(urlopen(link+"/chart?country=Never").read().startswith(b"\x89PNG"))
                finally:
                    server.shutdown()
                    t.join()

if __name__ == "__main__": unittest.main()
