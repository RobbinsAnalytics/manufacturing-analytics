"""
Cascadia Medical Devices — Synthetic MES Production Event Generator
====================================================================
Generates a realistic MES-style dataset for a fictional 3-line medical
device / electronics factory. Designed to natively support:

  - Takt time vs. cycle time by line/station
  - Throughput / units per hour
  - OEE (availability x performance x quality)
  - First Pass Yield (FPY) + Open QN-style nonconformance records
  - Downtime events with reason codes (Pareto)
  - On-time delivery (OTIF)

Embedded data stories (discoverable, not labeled):
  STORY 1 (primary): Line 2 station L2-ST02 (SMT Placement 2) develops
    progressive placement-head wear starting 2025-08-01. Cycle times creep
    up, placement/solder defects rise, unplanned equipment downtime
    increases. Net effect: Line 2 FPY erodes ~96% -> ~89% and OTIF slips.
  STORY 2 (secondary): Line 3 changeover downtime spikes in Q4 each year
    (seasonal demand mix), visible in the downtime Pareto.

All data is synthetic. Vocabulary (FPY, QN, OTIF, takt) mirrors common
manufacturing KPI language. No real company data is used.

Usage:
  python generate_mes_data.py                          # full run (~7M events)
  python generate_mes_data.py --scale 0.1              # 10% volume smoke test
  python generate_mes_data.py --start 2024-01 --end 2026-05
  python generate_mes_data.py --outdir C:/PortfolioData/mes

Output: CSVs (dims once, facts chunked by month) ready for BULK INSERT.
Deterministic: fixed RNG seed -> identical data on every run.
"""

import argparse
import csv
import os
from datetime import date, datetime, timedelta

import numpy as np

SEED = 42

# ---------------------------------------------------------------- reference data

LINES = [
    # line_id, line_code, line_name, product_code, shifts/day, base units/day
    (1, "L1", "Line 1 - Patient Monitor Assembly", "PM-4000", 3, 760),
    (2, "L2", "Line 2 - Ultrasound Probe Assembly", "UP-220", 3, 420),
    (3, "L3", "Line 3 - Ventilator Module Assembly", "VM-310", 2, 210),
]

# station_seq, code_suffix, station_name, ideal_cycle_s, fail_rate
STATION_TEMPLATE = [
    (1, "ST01", "SMT Placement 1",        62.0, 0.004),
    (2, "ST02", "SMT Placement 2",        58.0, 0.005),
    (3, "ST03", "Reflow & AOI Inspection",75.0, 0.010),
    (4, "ST04", "Final Assembly",         96.0, 0.006),
    (5, "ST05", "Functional Test",        88.0, 0.011),
    (6, "ST06", "Pack-Out & Label",       45.0, 0.002),
]

PRODUCTS = [
    ("PM-4000", "VitalView Patient Monitor 4000", "Patient Monitoring", 412.50),
    ("UP-220",  "ClaritySon Ultrasound Probe 220", "Imaging Accessories", 1185.00),
    ("VM-310",  "AeroFlow Ventilator Module 310",  "Respiratory Care", 920.00),
]

DEFECT_CODES = [
    # code, description, station_seq it concentrates on, weight
    ("DEF-SOLD", "Solder bridge / insufficient solder", 3, 30),
    ("DEF-PLACE", "Component misplacement / tombstone", 2, 22),
    ("DEF-COMP", "Damaged or wrong component", 1, 12),
    ("DEF-CONN", "Connector seating failure", 4, 14),
    ("DEF-FUNC", "Functional test failure - electrical", 5, 16),
    ("DEF-CAL", "Calibration out of tolerance", 5, 9),
    ("DEF-COSM", "Cosmetic / housing damage", 4, 7),
    ("DEF-LABEL", "Label or DHR documentation error", 6, 4),
]

DOWNTIME_REASONS = [
    # code, description, category, weight
    ("DT-EQUIP", "Unplanned equipment failure", "Unplanned", 18),
    ("DT-CHANGE", "Product changeover / setup", "Planned", 22),
    ("DT-MAT", "Material shortage / kitting delay", "Unplanned", 16),
    ("DT-QUAL", "Quality hold / containment", "Unplanned", 9),
    ("DT-PM", "Scheduled preventive maintenance", "Planned", 12),
    ("DT-CLEAN", "Line clearance & cleaning", "Planned", 8),
    ("DT-OPER", "No operator / break coverage", "Unplanned", 7),
    ("DT-CAL", "Test station calibration", "Planned", 6),
    ("DT-IT", "MES / network outage", "Unplanned", 2),
]

CUSTOMERS = [
    (1, "Northwest Health Network", "Distributor", "US-West"),
    (2, "Cascade Hospital Group", "IDN", "US-West"),
    (3, "Meridian Medical Supply", "Distributor", "US-Central"),
    (4, "Atlantic Care Partners", "IDN", "US-East"),
    (5, "EuroMed Distribution GmbH", "Distributor", "EMEA"),
    (6, "Pacifica Clinics", "Direct", "US-West"),
    (7, "Gulf Coast Medical", "Distributor", "US-South"),
    (8, "Lakeshore Health Systems", "IDN", "US-Central"),
]

SHIFTS = [
    (1, "Shift 1 (Day)",   6, 14),
    (2, "Shift 2 (Swing)", 14, 22),
    (3, "Shift 3 (Night)", 22, 6),
]

SCHED_MINUTES_PER_SHIFT = 450  # 8h minus breaks/meetings

# ---------------------------------------------------------------- story dials

STORY1_START = date(2025, 8, 1)     # L2-ST02 degradation onset
STORY1_RAMP_DAYS = 240              # full severity ~8 months later
STORY1_CYCLE_INFLATION = 0.22       # +22% cycle time at full severity
STORY1_DEFECT_MULT = 5.0            # placement/solder defects x5 at full severity
STORY1_DT_MULT = 2.6                # unplanned equip downtime x2.6 at full severity


def story1_severity(d: date) -> float:
    """0.0 before onset, ramps linearly to 1.0 over STORY1_RAMP_DAYS."""
    if d < STORY1_START:
        return 0.0
    return min(1.0, (d - STORY1_START).days / STORY1_RAMP_DAYS)


def seasonality(d: date) -> float:
    """Demand multiplier: Q4 push, summer dip, mild weekly rhythm."""
    m = d.month
    monthly = {1: 0.96, 2: 0.97, 3: 1.00, 4: 1.01, 5: 1.02, 6: 0.94,
               7: 0.90, 8: 0.93, 9: 1.03, 10: 1.10, 11: 1.14, 12: 1.08}[m]
    weekday = [1.02, 1.04, 1.03, 1.01, 0.97, 0.55, 0.0][d.weekday()]  # Sat partial, Sun off
    return monthly * weekday


# ---------------------------------------------------------------- generator

class MesGenerator:
    def __init__(self, start: date, end: date, scale: float, outdir: str):
        self.start, self.end, self.scale, self.outdir = start, end, scale, outdir
        self.rng = np.random.default_rng(SEED)
        os.makedirs(outdir, exist_ok=True)
        self.serial_counter = {code: 1 for _, _, _, code, _, _ in LINES}
        self.qn_counter = 1
        self.dt_counter = 1
        self.order_counter = 1

    # ---------- dimensions ----------
    def write_dims(self):
        w = lambda name, header, rows: self._write_csv(name, header, rows)
        w("dim_line", ["line_id", "line_code", "line_name", "product_code", "shifts_per_day"],
          [(i, c, n, p, s) for i, c, n, p, s, _ in LINES])
        stations = []
        sid = 1
        for line_id, lcode, _, _, _, _ in LINES:
            for seq, suf, sname, ideal, _ in STATION_TEMPLATE:
                stations.append((sid, f"{lcode}-{suf}", sname, line_id, seq, ideal))
                sid += 1
        w("dim_station", ["station_id", "station_code", "station_name", "line_id",
                          "station_seq", "ideal_cycle_time_s"], stations)
        w("dim_product", ["product_code", "product_name", "product_family", "std_cost_usd"], PRODUCTS)
        w("dim_defect_code", ["defect_code", "defect_description", "primary_station_seq"],
          [(c, d, s) for c, d, s, _ in DEFECT_CODES])
        w("dim_downtime_reason", ["reason_code", "reason_description", "category"],
          [(c, d, cat) for c, d, cat, _ in DOWNTIME_REASONS])
        w("dim_customer", ["customer_id", "customer_name", "customer_type", "region"], CUSTOMERS)
        w("dim_shift", ["shift_id", "shift_name", "start_hour", "end_hour"], SHIFTS)

    # ---------- facts, one month at a time ----------
    def run(self):
        self.write_dims()
        d = self.start
        while d <= self.end:
            month_end = (d.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
            chunk_end = min(month_end, self.end)
            self._generate_month(d, chunk_end)
            d = chunk_end + timedelta(days=1)
        print("Done. Output in:", os.path.abspath(self.outdir))

    def _generate_month(self, mstart: date, mend: date):
        tag = mstart.strftime("%Y_%m")
        prod_rows, qn_rows, dt_rows = [], [], []
        daily_good = {}  # (date, product) -> good units, feeds OTIF

        d = mstart
        while d <= mend:
            sev = story1_severity(d)
            season = seasonality(d)
            if season > 0:
                for line in LINES:
                    self._gen_line_day(d, line, sev, season, prod_rows, qn_rows, dt_rows, daily_good)
            d += timedelta(days=1)

        self._write_csv(f"fact_production_event_{tag}",
                        ["event_id", "serial_number", "line_id", "station_id", "product_code",
                         "shift_id", "event_start", "event_end", "cycle_time_s",
                         "pass_flag", "is_rework", "event_date"], prod_rows, facts=True)
        self._write_csv(f"fact_quality_qn_{tag}",
                        ["qn_id", "serial_number", "line_id", "station_id", "defect_code",
                         "qn_open_ts", "qn_close_ts", "disposition", "event_date"], qn_rows, facts=True)
        self._write_csv(f"fact_downtime_event_{tag}",
                        ["downtime_id", "line_id", "station_id", "reason_code", "shift_id",
                         "downtime_start", "downtime_end", "duration_min", "event_date"], dt_rows, facts=True)
        self._gen_orders_month(mstart, mend, daily_good)
        print(f"  {tag}: {len(prod_rows):,} events / {len(qn_rows):,} QNs / {len(dt_rows):,} downtime")

    def _gen_line_day(self, d, line, sev, season, prod_rows, qn_rows, dt_rows, daily_good):
        line_id, lcode, _, pcode, shifts_per_day, base_units = line
        rng = self.rng
        units = int(base_units * season * self.scale * rng.normal(1.0, 0.04))
        if units <= 0:
            return
        # Story 1 throughput drag on Line 2 (capacity loss from slow station + rework)
        if line_id == 2 and sev > 0:
            units = int(units * (1 - 0.10 * sev))

        station_ids = {seq: (line_id - 1) * len(STATION_TEMPLATE) + seq for seq, *_ in STATION_TEMPLATE}
        n_def = len(DEFECT_CODES)
        def_weights_base = np.array([w for *_, w in DEFECT_CODES], dtype=float)

        serial_start = self.serial_counter[pcode]
        self.serial_counter[pcode] += units
        serials = [f"{pcode}-{d.year}{d.month:02d}{d.day:02d}-{serial_start + i:06d}" for i in range(units)]

        shift_choices = [s for s in range(1, shifts_per_day + 1)]
        unit_shift = rng.choice(shift_choices, size=units)

        good_units = units
        for seq, suf, sname, ideal, fail_rate in STATION_TEMPLATE:
            st_id = station_ids[seq]
            cyc_mean, fr = ideal, fail_rate
            # STORY 1: L2-ST02 degradation
            if line_id == 2 and seq == 2 and sev > 0:
                cyc_mean = ideal * (1 + STORY1_CYCLE_INFLATION * sev)
            cycles = rng.normal(cyc_mean, cyc_mean * 0.07, units).clip(min=ideal * 0.75)

            # fail probability; story shifts defect mix downstream too (AOI catches ST02 damage)
            if line_id == 2 and seq in (2, 3) and sev > 0:
                fr = fail_rate * (1 + (STORY1_DEFECT_MULT - 1) * sev)
            fails = rng.random(units) < fr

            # timestamps: spread units across shift windows
            hours = np.array([SHIFTS[s - 1][2] for s in unit_shift], dtype=float)
            offset_min = rng.uniform(0, SCHED_MINUTES_PER_SHIFT, units)
            start_ts = [datetime(d.year, d.month, d.day, int(h) % 24, 0)
                        + timedelta(minutes=float(o), seconds=float(seq * 90))
                        for h, o in zip(hours, offset_min)]

            for i in range(units):
                st = start_ts[i]
                et = st + timedelta(seconds=float(cycles[i]))
                prod_rows.append((len(prod_rows) + 1, serials[i], line_id, st_id, pcode,
                                  int(unit_shift[i]), st.isoformat(sep=" "), et.isoformat(sep=" "),
                                  round(float(cycles[i]), 1), int(not fails[i]), 0, d.isoformat()))
                if fails[i]:
                    # defect code weighted toward this station; story boosts DEF-PLACE/DEF-SOLD
                    w = def_weights_base.copy()
                    for j, (_, _, pstn, _) in enumerate(DEFECT_CODES):
                        if pstn == seq:
                            w[j] *= 6
                    if line_id == 2 and seq in (2, 3) and sev > 0:
                        w[1] *= 1 + 2.5 * sev   # DEF-PLACE
                        w[0] *= 1 + 1.5 * sev   # DEF-SOLD
                    dc = DEFECT_CODES[int(rng.choice(n_def, p=w / w.sum()))][0]
                    scrap = rng.random() < 0.12
                    close = st + timedelta(hours=float(rng.gamma(2.0, 16.0)))
                    qn_rows.append((self.qn_counter, serials[i], line_id, st_id, dc,
                                    st.isoformat(sep=" "), close.isoformat(sep=" "),
                                    "Scrap" if scrap else "Rework", d.isoformat()))
                    self.qn_counter += 1
                    if scrap:
                        good_units -= 1
                    else:
                        # rework pass-through event (counts against FPY, keeps unit alive)
                        rst = et + timedelta(minutes=float(rng.uniform(20, 90)))
                        ret = rst + timedelta(seconds=float(cycles[i] * 1.15))
                        prod_rows.append((len(prod_rows) + 1, serials[i], line_id, st_id, pcode,
                                          int(unit_shift[i]), rst.isoformat(sep=" "), ret.isoformat(sep=" "),
                                          round(float(cycles[i] * 1.15), 1), 1, 1, d.isoformat()))

        daily_good[(d, pcode)] = daily_good.get((d, pcode), 0) + max(good_units, 0)

        # ---------- downtime events ----------
        base_events = 3.2 if shifts_per_day == 3 else 2.2
        n_dt = rng.poisson(base_events)
        dt_w = np.array([w for *_, w in DOWNTIME_REASONS], dtype=float)
        # STORY 2: Line 3 Q4 changeover spike
        if line_id == 3 and d.month in (10, 11, 12):
            dt_w[1] *= 2.4
        for _ in range(n_dt):
            w = dt_w.copy()
            st_seq = int(rng.integers(1, len(STATION_TEMPLATE) + 1))
            # STORY 1: L2-ST02 unplanned equipment failures climb
            if line_id == 2 and sev > 0 and rng.random() < 0.45 * sev:
                st_seq, w = 2, w.copy()
                w[0] *= STORY1_DT_MULT * (1 + sev)
            rc = DOWNTIME_REASONS[int(rng.choice(len(w), p=w / w.sum()))][0]
            dur = float(np.clip(rng.lognormal(2.9, 0.7), 4, 240))
            if rc == "DT-PM":
                dur = float(rng.uniform(45, 120))
            sh = int(rng.choice(shift_choices))
            st = datetime(d.year, d.month, d.day, SHIFTS[sh - 1][2] % 24, 0) + timedelta(
                minutes=float(rng.uniform(0, SCHED_MINUTES_PER_SHIFT)))
            dt_rows.append((self.dt_counter, line_id, (line_id - 1) * len(STATION_TEMPLATE) + st_seq,
                            rc, sh, st.isoformat(sep=" "),
                            (st + timedelta(minutes=dur)).isoformat(sep=" "),
                            round(dur, 1), d.isoformat()))
            self.dt_counter += 1

    # ---------- orders & shipments (OTIF) ----------
    def _gen_orders_month(self, mstart, mend, daily_good):
        rng = self.rng
        rows = []
        # weekly orders per customer/product; fulfillment lateness rises when
        # production underdelivers (notably L2/UP-220 during story window)
        d = mstart
        while d <= mend:
            if d.weekday() == 0:  # Monday order drop
                for cust_id, *_ in CUSTOMERS:
                    for pcode, *_ in PRODUCTS:
                        if rng.random() < 0.85:
                            qty = int(rng.uniform(40, 320) * self.scale * seasonality(d) / 0.9 + 1)
                            promised = d + timedelta(days=int(rng.uniform(7, 18)))
                            sev = story1_severity(d) if pcode == "UP-220" else 0.0
                            late_p = 0.05 + 0.15 * sev
                            late_days = int(rng.gamma(2.0, 2.2)) + 1 if rng.random() < late_p else 0
                            short_p = 0.03 + 0.07 * sev
                            ship_qty = qty if rng.random() > short_p else int(qty * rng.uniform(0.55, 0.95))
                            actual = promised + timedelta(days=late_days)
                            rows.append((self.order_counter, cust_id, pcode, d.isoformat(),
                                         qty, promised.isoformat(), actual.isoformat(), ship_qty,
                                         int(late_days == 0 and ship_qty == qty)))
                            self.order_counter += 1
            d += timedelta(days=1)
        self._write_csv(f"fact_order_fulfillment_{mstart.strftime('%Y_%m')}",
                        ["order_id", "customer_id", "product_code", "order_date", "order_qty",
                         "promised_date", "actual_ship_date", "shipped_qty", "otif_flag"],
                        rows, facts=True)

    # ---------- io ----------
    def _write_csv(self, name, header, rows, facts=False):
        sub = "facts" if facts else "dims"
        path = os.path.join(self.outdir, sub)
        os.makedirs(path, exist_ok=True)
        with open(os.path.join(path, f"{name}.csv"), "w", newline="") as f:
            wr = csv.writer(f)
            wr.writerow(header)
            wr.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--start", default="2024-01", help="YYYY-MM")
    ap.add_argument("--end", default="2026-05", help="YYYY-MM inclusive")
    ap.add_argument("--scale", type=float, default=1.0, help="volume multiplier")
    ap.add_argument("--outdir", default="./mes_output")
    a = ap.parse_args()
    start = datetime.strptime(a.start, "%Y-%m").date()
    e = datetime.strptime(a.end, "%Y-%m").date()
    end = (e.replace(day=28) + timedelta(days=4)).replace(day=1) - timedelta(days=1)
    print(f"Generating MES data {start} -> {end} at scale {a.scale}")
    MesGenerator(start, end, a.scale, a.outdir).run()


if __name__ == "__main__":
    main()
