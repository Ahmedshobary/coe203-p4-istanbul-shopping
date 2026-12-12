import argparse
import html
import io
import sqlite3
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlencode, urlsplit
from threading import Lock

import matplotlib
matplotlib.use("Agg")
from matplotlib.figure import Figure
import pandas as pd

PLOT_LOCK = Lock()

def connect(db):
    return sqlite3.connect(Path(db).resolve().as_uri() + "?mode=ro", uri=True)

def sales_data(db, country="", omit=False):
    where = "kind = 'sale' AND (? = '' OR country = ?) AND (? = 0 OR exact_repeat = 0)"
    with connect(db) as c:
        kpi = c.execute("SELECT COALESCE(SUM(value_4dp),0), COUNT(*), COUNT(DISTINCT invoice),"
                        " COUNT(DISTINCT customer_id), COUNT(*) - COUNT(customer_id)"
                        f" FROM lines WHERE {where}", (country,country,omit)).fetchone()
        monthly = pd.read_sql_query(f"SELECT month, SUM(value_4dp) AS value FROM lines WHERE {where}"
                                    " GROUP BY month ORDER BY month", c, params=(country,country,omit))
        ranked = pd.read_sql_query(f"SELECT country, SUM(value_4dp) AS value FROM lines WHERE {where}"
                                    " GROUP BY country ORDER BY value DESC, country LIMIT 8",
                                    c, params=(country,country,omit))
    return kpi, monthly, ranked

def plot(frame, name):
    with PLOT_LOCK:
        fig = Figure(figsize=(8,3.8), layout="constrained")
        ax = fig.subplots()
        if frame.empty:
            ax.text(.5,.5,"No data matches this filter", ha="center", va="center")
            ax.set_axis_off()
        elif name == "monthly":
            vals = frame.value / 1e7
            ax.plot(frame.month, vals, marker="o", color="#05665a")
            ax.scatter(frame.month.iloc[-1], vals.iloc[-1], color="#b45727", zorder=3)
            ax.tick_params(axis="x", labelrotation=55, labelsize=8)
            ax.set_ylim(bottom=0)
            ax.set_ylabel("Gross merchandise sales (£000)")
        else:
            ax.barh(frame.country[::-1], frame.value[::-1] / 1e7, color="#05665a")
            ax.set_xlabel("Gross merchandise sales (£000)")
        ax.spines[["top","right"]].set_visible(False)
        buf = io.BytesIO()
        fig.savefig(buf, format="png", dpi=130)
        return buf.getvalue()

def make_handler(db):
    def e(s): return html.escape(str(s), quote=True)
    def page(title, body):
        return ("<!doctype html><html lang='en'><meta charset='utf-8'>"
                "<meta name='viewport' content='width=device-width,initial-scale=1'>"
                f"<title>{title}</title><style>body{{font:16px system-ui;color:#172f2a;"
                "background:#f3f5ee;margin:0}main{max-width:1100px;margin:auto;padding:30px}"
                "nav,form{padding:12px 0}a{color:#05665a}img{width:100%;max-width:620px}"
                "td,th{text-align:left;padding:7px;border-bottom:1px solid #aaa}"
                ".plots{display:grid;grid-template-columns:repeat(auto-fit,minmax(290px,1fr));gap:20px}"
                ".kpi{font-size:1.12rem}aside{padding:14px;background:#fff1d9}</style>"
                f"<main><nav><a href='/'>Sales dashboard</a> / <a href='/pipeline'>Cleaning pipeline</a></nav>"
                f"<h1>{title}</h1>{body}<p><a href='https://doi.org/10.24432/C5CG6D'>UCI Online Retail II</a>"
                " (CC BY 4.0), 2009–2010 worksheet only.</p></main></html>").encode("utf-8")

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            req = urlsplit(self.path)
            q = parse_qs(req.query)
            country = q.get("country", [""])[0]
            omit = q.get("omit", ["0"])[0] == "1"
            if req.path == "/pipeline":
                with connect(db) as c:
                    audit = c.execute("SELECT problem, rows, treatment FROM audit ORDER BY rowid").fetchall()
                    kinds = c.execute("SELECT kind,count(*) FROM lines GROUP BY kind ORDER BY count(*) DESC").fetchall()
                rows = "".join(f"<tr><td>{e(p)}</td><td>{n:,}</td><td>{e(t)}</td></tr>" for p,n,t in audit)
                totals = ", ".join(f"{e(k)}: {n:,}" for k,n in kinds)
                body = page("Cleaning pipeline",
                            "<p>Read the raw Excel worksheet, normalize and classify invoice lines with pandas, "
                            "store records and audit counts in SQLite, then query sales for the dashboard.</p>"
                            "<p>Raw issue counts overlap. Stored line types below are mutually exclusive.</p>"
                            f"<table><tr><th>Problem</th><th>Rows</th><th>Treatment</th></tr>{rows}</table>"
                            f"<h2>Stored line types</h2><p>{totals}</p>")
            elif req.path == "/chart":
                _, monthly, ranked = sales_data(db,country,omit)
                name = q.get("view",["monthly"])[0]
                body = plot(monthly if name == "monthly" else ranked, name)
            elif req.path == "/":
                with connect(db) as c:
                    countries = c.execute("SELECT DISTINCT country FROM lines WHERE kind='sale' ORDER BY country").fetchall()
                options = "".join(f"<option{' selected' if name == country else ''}>{e(name)}</option>"
                                  for (name,) in countries)
                data, _, _ = sales_data(db,country,omit)
                gross, rows, invoices, buyers, anonymous = data
                coverage = anonymous / rows if rows else 0
                alert = (f"Data-quality notice: {coverage:.1%} of selected sales lines lack a buyer ID. "
                         "Known-buyer counts cannot represent all purchases. " if coverage >= .15 else "")
                query = e(urlencode({"country":country,"omit":int(omit)}))
                checked = " checked" if omit else ""
                body = page("Online Retail II",
                            "<form><label>Country <select name='country'><option value=''>All countries</option>"
                            f"{options}</select></label> <label><input type='checkbox' name='omit' value='1'{checked}>"
                            " Exclude exact repeats</label> <button>Apply</button></form>"
                            f"<p class='kpi'><strong>£{gross/10000:,.2f}</strong> gross merchandise sales &nbsp;|&nbsp; "
                            f"{rows:,} sales lines &nbsp;|&nbsp; {invoices:,} invoices &nbsp;|&nbsp; {buyers:,} known buyers</p>"
                            f"<aside role='status'>{alert}{anonymous:,} sales lines lack a known buyer ID. "
                            "December 2010 includes only December 1–9.</aside>"
                            f"<div class='plots'><section><h2>Sales by month</h2><img src='/chart?{query}&amp;view=monthly'"
                            " alt='Monthly gross merchandise sales in thousands of pounds'></section>"
                            f"<section><h2>Sales by country</h2><img src='/chart?{query}&amp;view=country'"
                            " alt='Top countries by gross merchandise sales in thousands of pounds'></section></div>")
            else:
                self.send_error(404)
                return
            self.send_response(200)
            self.send_header("Content-Type","image/png" if req.path == "/chart" else "text/html; charset=utf-8")
            self.send_header("Content-Length",str(len(body)))
            self.end_headers()
            self.wfile.write(body)
    return Handler

if __name__ == "__main__":
    p = argparse.ArgumentParser()
    p.add_argument("--db", default="retail.sqlite")
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args()
    with connect(args.db) as probe:
        probe.execute("SELECT 1 FROM lines LIMIT 1").fetchone()
    with ThreadingHTTPServer(("127.0.0.1",args.port),make_handler(args.db)) as server:
        print(f"Open http://127.0.0.1:{args.port}",flush=True)
        server.serve_forever()
