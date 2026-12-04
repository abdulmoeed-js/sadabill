# Hand labels for the training bills

Expected Level 1 JSON written by eye from the 5 training bills (4 Dec 2026). KESC_0008 follows the
challenge's worked example; the others are our reading and contain judgement calls:

- KESC_0004 and LESCO_0005 are net-metering, multi-meter bills: readings are null because no single
  total reading is printed. LESCO_0005 also prints no single units total, so units_consumed is null.
- KESC_0004 "Amount Due Rs. 0": payable amounts are 0 (the net metering credit covers the bill).
- IESCO_0004 and LESCO bills print only a summary box: "Total Electricity Charges" is one energy line,
  "Net Electricity Charges" is total_charges, taxes are a combined amount ([] + total_taxes).
  IESCO "Total FPA" is included as an fpa charge line.
- LESCO_0005 "NOT TO BE PAID" after the due date: payable_after_due_date is null.

`python eval_training.py` compares the model's extraction against these files field by field.
