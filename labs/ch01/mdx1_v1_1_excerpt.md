# MDX-1: Meghdut Document Exchange, Version 1.1 (excerpt)

## 2.1 Documents
Each document is one JSON object encoded in UTF-8. A document is an invoice (`document_type` INVOICE) or a credit note (`document_type` CREDIT). One document covers one store.

## 2.3 Text
Text fields are Unicode, normalized to NFC. Store and item names may be in Bangla or English.

## 3.1 Identifiers
`supplier_invoice_no` carries the supplier's own invoice number unchanged. `store_code` is the Meghdut store code: the letters MG, a hyphen, and three digits. A credit note carries `original_invoice_no`, the supplier invoice number it corrects.

## 3.2 Dates
`invoice_date` is the calendar date of the invoice in Asia/Dhaka, written YYYY-MM-DD. Documents with an `invoice_date` on or after the go-live date must be sent in MDX-1.

## 4.1 Lines
A document has between 1 and 500 lines. Each line has `item_name`, `quantity`, `unit_price`, `vat_code`, and `amount`.

## 4.2 Amounts
All money is in BDT, written as a string with exactly two decimals. The amount of a line is its quantity times its unit price, before VAT. VAT is computed per line and rounded half away from zero to the poisha. Lines coded VAT-0X carry no VAT. Credit notes use negative quantities. The document total is the sum of line totals.

## 5.1 Delivery
Suppliers send each document by HTTPS POST. Meghdut answers 202 when it accepts a document and 409 when it already holds a document with the same `supplier_invoice_no`. Suppliers must retry a timed-out document at most three times within fifteen minutes, then stop and notify Meghdut.

## 5.2 Corrections
A document that was accepted is never changed. Suppliers correct it with a credit note and/or a new invoice.
