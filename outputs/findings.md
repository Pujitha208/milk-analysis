# Task 3 — Milk Analyser Accuracy Audit
**Period reviewed:** 3 August–29 November 2026  
**Decision window:** last four weeks, 2–29 November 2026  
**Reference:** Shwetsar QC retest protocol v2

## Executive result
Of the 14 analysers, **11 PASS, 1 WATCH (A09), and 2 FAIL (A05 and A12)**. Difference is centre reading minus lab reading; negative means underpayment risk and positive means overpayment risk.

- **A05 / C05 — FAIL (fat):** last-four-week fat bias **−0.125 percentage points**, with **79.5%** inside ±0.30. The issue is concentrated in buffalo milk (fault-window mean **−0.253**); cow results are near zero. It begins after the **14 September v3.2 firmware update** and persists through 29 November. Estimated buffalo fat-payment impact for 14 Sep–29 Nov is **−₹189,086** (farmers underpaid).
- **A12 / C12 — FAIL (SNF):** last-four-week SNF bias **+0.304 percentage points**, with **76.7%** inside ±0.40. The upward drift is visible from mid-October. Calibration was postponed on 10 September, 8 October and 5 November. Estimated SNF-payment impact for 12 Oct–29 Nov is **+₹221,472** (farmers overpaid).
- **A09 / C09 — WATCH (spread):** fat and SNF variability exceeded spread limits in September and October, then recovered in November after the **24 October sensor-chamber cleaning**. The 5 September tubing replacement is a plausible start point. Average bias is close to zero, so its signed net impact (about **−₹66,438**) is indicative only; instability can over- and under-read individual pours.

## Data quality and lab-reference checks
The raw file contains 2,856 retests. Fat and SNF were validated independently using the 24-hour, 8.0 °C, technician/date control and impossible-value rules. Independent exclusions are in `exclusions.csv`; counts overlap and must not be added. This leaves **2,478 valid fat** and **2,689 valid SNF** results.

LT-3 had **17 failed fat controls** (1–19 October) and **1 failed SNF control** (27 November); the 4 November SNF value of 8.42 is exactly on the inclusive lower limit and therefore passes. Only the affected measure's results on failed technician-days were removed. LT-1 and LT-2 passed all controls. Six impossible fat values and two impossible SNF values above 15 were excluded as typing errors, not silently corrected.

## Member feedback
- **FB-01, C05:** supported for buffalo fat; investigate firmware v3.2 and review affected buffalo payouts.
- **FB-02, C09:** supported in part; spread/instability is real and consistent with service history. Mean bias is not a safe individual compensation basis.
- **FB-03, C03:** not supported by sampled QC; A03 passes all required periods.
- **FB-04, C10:** not supported; A10 passes, and sampled evening fat mean (+0.011) is not higher than morning (+0.027).
- **FB-05, C07:** not supported by available QC; A07 passes all required periods. Review individual transaction records if a specific payment is disputed.

## Recommended actions
1. Verify A05 firmware/calibration with cow and buffalo reference milk; reconstruct affected buffalo payments.
2. Recalibrate A12 urgently with certified reference milk; verify SNF on both shifts and review October–November payouts before any recovery.
3. Inspect A09 tubing/chamber, repeat same-can tests and keep enhanced weekly QC until spread passes.
4. Keep A03, A07 and A10 on routine monitoring; reply to complaints with sample-based evidence.
5. Continue daily technician controls and retain paper registers for lab-value corrections.

## Method and limitations
Bias is the mean of centre-minus-lab differences. The scorecard includes n, 95% CI (mean ± 1.96 × SD/√n), limits of agreement (mean ± 1.96 × SD), and share inside the protocol spread limit. Payment estimates use 1.030 kg/L, the applicable 10-day cycle rate and the fault-window mean percentage-point bias. A05 is estimated for buffalo only; A12 for both species; A09's mean-based figure is provisional because its fault is spread/instability. These are exposure estimates, not a farmer-level payout ledger or automatic compensation instruction.
