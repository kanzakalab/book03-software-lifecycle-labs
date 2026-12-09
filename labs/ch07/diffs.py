"""Twenty labelled diffs from the MDX-1 work. Each lists the lines it adds and the real problems in them,
as two senior reviewers agreed. A comment on any other line, or of another category, is a false positive."""

DIFFS = [
 {"id": "D01", "lines": ["def vat(net):", "    return round(float(net) * 0.15, 2)"], "issues": [(2, "money")]},
 {"id": "D02", "lines": ["def stamp(doc):", "    doc['sent_at'] = datetime.now().isoformat()"], "issues": [(2, "time")]},
 {"id": "D03", "lines": ["def find(db, store):", "    return db.execute(f\"SELECT * FROM invoices WHERE store_code = '{store}'\")"],
  "issues": [(2, "security")]},
 {"id": "D04", "lines": ["row = db.execute('SELECT status FROM deliveries WHERE invoice_no = ?', (no,)).fetchone()",
                         "if row is None:", "    transport(doc)", "    db.execute('INSERT INTO deliveries VALUES (?, ?)', (no, 'sent'))"],
  "issues": [(3, "concurrency")]},
 {"id": "D05", "lines": ["if code != 202:", "    retry(doc)"], "issues": [(1, "domain")]},
 {"id": "D06", "lines": ["API_KEY = 'mg_live_4f9a2c7e11b3'", "client = Client(API_KEY)"], "issues": [(1, "security")]},
 {"id": "D07", "lines": ["log.info('delivery for %s phone %s', store, customer_phone)"], "issues": [(1, "security")]},
 {"id": "D08", "lines": ["def total(lines):", "    return sum(Decimal(l['line_total']) for l in lines)"], "issues": []},
 {"id": "D09", "lines": ["try:", "    deliver(doc)", "except Exception:", "    pass"], "issues": [(3, "errors")]},
 {"id": "D10", "lines": ["def split(doc, size=1000):", "    return [doc['lines'][i:i + size] for i in range(0, len(doc['lines']), size)]"],
  "issues": [(1, "domain")]},
 {"id": "D11", "lines": ["import json", "def dump(doc):", "    return json.dumps(doc, ensure_ascii=False)"], "issues": []},
 {"id": "D12", "lines": ["def is_exempt(line):", "    return line['vat_code'] == 'VAT-0X'"], "issues": []},
 {"id": "D13", "lines": ["counter = cache.get(store, 0)", "cache[store] = counter + 1"], "issues": [(2, "concurrency")]},
 {"id": "D14", "lines": ["def new_branch(doc):", "    if doc['document_type'] == 'CREDIT':", "        return negate(doc)"],
  "issues": [(2, "tests")]},
 {"id": "D15", "lines": ["for no in pending:", "    doc = build(db, no)", "    deliver(db, no, transport, sleep)"], "issues": []},
 {"id": "D16", "lines": ["requests.post(url, json=doc)"], "issues": [(1, "errors")]},
 {"id": "D17", "lines": ["name = store_name.encode('ascii', 'ignore').decode()"], "issues": [(1, "domain")]},
 {"id": "D18", "lines": ["def money(v):", "    return f'{v.quantize(POISHA, rounding=ROUND_HALF_UP):.2f}'"], "issues": []},
 {"id": "D19", "lines": ["def parse_date(s):", "    return datetime.strptime(s, '%d/%m/%Y').date()"], "issues": [(2, "domain")]},
 {"id": "D20", "lines": ["def held(db):", "    return db.execute('SELECT invoice_no FROM deliveries WHERE status = ?', ('held',)).fetchall()"],
  "issues": []},
]

# The generalist assistant's review of the same diffs, as recorded: (diff, line, category, comment).
GENERALIST = [
 ("D01", 2, "money", "float for money loses poisha"), ("D01", 1, "style", "add a docstring"),
 ("D02", 2, "time", "naive datetime"), ("D02", 1, "style", "function name could be clearer"),
 ("D03", 2, "security", "SQL built with an f-string"), ("D03", 1, "style", "type hints missing"),
 ("D04", 1, "style", "line too long"), ("D04", 4, "errors", "insert may fail if the table is missing"),
 ("D05", 1, "style", "use a constant for 202"),
 ("D06", 1, "security", "secret in source"),
 ("D07", 1, "style", "use f-strings in logging"),
 ("D08", 2, "money", "sum may lose precision"), ("D08", 1, "style", "add a docstring"),
 ("D09", 3, "errors", "exception swallowed"),
 ("D10", 1, "style", "magic number 1000"),
 ("D11", 1, "style", "import at top of module"), ("D11", 3, "security", "json.dumps may leak data"),
 ("D12", 2, "style", "consider an enum for VAT codes"),
 ("D13", 1, "style", "variable name 'counter' is vague"),
 ("D14", 1, "style", "function name is vague"),
 ("D15", 3, "performance", "consider async delivery"), ("D15", 2, "style", "build is called in a loop"),
 ("D16", 1, "errors", "no timeout on the request"),
 ("D17", 1, "style", "chain of calls is hard to read"),
 ("D18", 2, "style", "f-string inside a function"),
 ("D19", 2, "style", "date format string could be a constant"),
 ("D20", 2, "performance", "fetchall may load many rows"), ("D20", 1, "style", "add a docstring"),
 ("D04", 6, "concurrency", "lock released before commit"),   # line 6 does not exist in D04
 ("D12", 4, "domain", "exempt lines need a reason code"),    # line 4 does not exist in D12
]

# Ten more diffs, labelled the same way, kept out of sight while the specialists' rules were written.
HELD_OUT = [
 {"id": "H01", "lines": ["price = float(row['unit_price'])"], "issues": [(1, "money")]},
 {"id": "H02", "lines": ["total = net * 1.15"], "issues": [(1, "money")]},
 {"id": "H03", "lines": ["sent = datetime.utcnow()"], "issues": [(1, "time")]},
 {"id": "H04", "lines": ["q = 'SELECT * FROM lines WHERE invoice_no = {}'.format(no)"], "issues": [(1, "security")]},
 {"id": "H05", "lines": ["TOKEN = 'mg_test_99be01'"], "issues": [(1, "security")]},
 {"id": "H06", "lines": ["try:", "    sync_stores()", "except:", "    log.warning('sync failed')"], "issues": [(3, "errors")]},
 {"id": "H07", "lines": ["percent = round(done / total * 100)"], "issues": []},
 {"id": "H08", "lines": ["PHONE_COLUMN = 'customer_phone'"], "issues": []},
 {"id": "H09", "lines": ["if code in (500, 502, 503, 409):", "    schedule_retry(doc)"], "issues": [(1, "domain")]},
 {"id": "H10", "lines": ["if not db.execute('SELECT 1 FROM stores WHERE store_code = ?', (c,)).fetchone():",
                         "    db.execute('INSERT INTO stores VALUES (?, ?)', (c, name))"], "issues": []},
]
