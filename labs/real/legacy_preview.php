<?php
// CreditNoteController::preview's body, run by real PHP on plain objects instead of Eloquent models.
// The arithmetic lines are copied from labs/ch14/CreditNoteController.php unchanged. Laravel turns every PHP
// warning into an exception and answers 500; the handler below does the same, and LARAVEL=0 turns it off.
$data = json_decode(stream_get_contents(STDIN), false);
if (getenv('LARAVEL') !== '0') {
    set_error_handler(function ($no, $msg) { throw new ErrorException($msg, 0, $no); });
}
function first_where($lines, $no) {
    foreach ($lines as $line) { if ($line->line_no == $no) { return $line; } }
    return null;
}
$results = [];
foreach ($data->requests as $req) {
    try {
        $invoice = $data->invoices->{$req->invoice_no} ?? null;
        if (!$invoice) { $results[] = [404, ['error' => 'Invoice not found']]; continue; }
        $out = []; $vatTotal = 0; $total = 0; $status = 200;
        foreach ($req->lines as $l) {
            $l = (array) $l;
            $line = first_where($invoice->lines, $l['line_no']);
            if ($l['qty'] > $line->quantity) { $status = 422; break; }
            $net = -$l['qty'] * $line->unit_price;
            $vat = floor($net * $line->rate * 100 + 0.5) / 100;
            $out[] = ['line_no' => $l['line_no'], 'qty' => -$l['qty'], 'net' => $net, 'vat' => $vat];
            $vatTotal += $vat;
            $total += $net + $vat;
        }
        $results[] = $status == 422 ? [422, ['error' => 'Quantity exceeds invoiced']]
            : [200, ['invoice_no' => $req->invoice_no, 'store_code' => $invoice->store_code, 'date' => $req->today,
                     'lines' => $out, 'vat_total' => $vatTotal, 'total' => $total]];
    } catch (ErrorException $e) {
        $results[] = [500, ['message' => 'Server Error']];
    }
}
echo json_encode($results);
