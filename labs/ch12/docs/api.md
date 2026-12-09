# Status API

`GET /v1/documents/{supplier_invoice_no}` returns one document.

| Field | Type | Meaning |
|---|---|---|
| `supplier_invoice_no` | string | Ledgerline's invoice number |
| `store_code` | string | The Meghdut store, `MG-ddd` |
| `status` | string | One of `pending`, `accepted`, `duplicate`, `held` |
| `total` | string | Document total in BDT, two decimals |
| `attempts` | integer | Delivery attempts so far |
