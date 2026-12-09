<?php
// The legacy monolith's credit-note preview (Laravel), as it runs in production. Read-only reference for the lab:
// the lab replays recordings of this endpoint, so PHP is not needed to run it.

namespace App\Http\Controllers;

use App\Models\Invoice;
use Illuminate\Http\Request;

class CreditNoteController extends Controller
{
    public function preview(Request $request)
    {
        $invoice = Invoice::where('invoice_no', $request->invoice_no)->first();
        if (!$invoice) {
            return response()->json(['error' => 'Invoice not found'], 404);
        }
        $out = [];
        $vatTotal = 0;
        $total = 0;
        foreach ($request->lines as $l) {
            $line = $invoice->lines->firstWhere('line_no', $l['line_no']);
            if ($l['qty'] > $line->quantity) {
                return response()->json(['error' => 'Quantity exceeds invoiced'], 422);
            }
            $net = -$l['qty'] * $line->unit_price;
            $vat = floor($net * $line->rate * 100 + 0.5) / 100;
            $out[] = ['line_no' => $l['line_no'], 'qty' => -$l['qty'], 'net' => $net, 'vat' => $vat];
            $vatTotal += $vat;
            $total += $net + $vat;
        }
        return response()->json([
            'invoice_no' => $invoice->invoice_no,
            'store_code' => $invoice->store_code,
            'date' => now()->format('d/m/Y'),
            'lines' => $out,
            'vat_total' => $vatTotal,
            'total' => $total,
        ]);
    }
}
