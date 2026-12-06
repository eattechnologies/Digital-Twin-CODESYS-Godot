# -*- coding: utf-8 -*-
"""Metrics of the digital twin experiments from the CSV logs written by Scripts/ExperimentLog.cs.

Usage:
    python -I analysis/analyze_experiments.py [runs folder] [results folder]
    (defaults: data/runs and data/results)

Inputs: T{t}_P{ms}_R{nn}_*.csv (matrix) and LONG_T{t}_P{ms}_*.csv (long run).
Outputs in the results folder:
    per_run.csv                 one line per run
    tabela1_rtt.csv             RTT per trajectory x period (pooled samples)
    tabela2_erro_angular.csv    angular error per trajectory x period x joint (state "em ciclo" only)
    tabela3_estados_falhas.csv  state fidelity, gaps, disconnections
    latencia_comandos.csv       command sent -> state shown by Godot (Godot clock)
    resumo.md                   the same tables in Markdown

Column meaning (see TCP_Communication in the experiment PLC project):
    RX f1..f6 joints, f7 state, f8 last echo seq, f9 RTT ms, f10..f15 joint error, f16 echo count,
       f17 trajectory, f18 period ms, f19 last transition latency ms (-1 waiting), f20 transitions
    TX f1 presence, f2..f7 joints applied, f8 state shown
Only the Python standard library is used.
"""
import csv
import math
import os
import re
import statistics
import sys
from collections import defaultdict

STATE_NAMES = {0: "ocioso", 1: "em ciclo", 2: "falha", 3: "emergencia"}
CMD_NAMES = {1: "partida", 2: "parada", 3: "emergencia", 4: "reset", 5: "falha injetada"}
CMD_EXPECTED_STATE = {1: 1, 2: 0, 3: 3, 4: 0, 5: 2}
DEFAULT_FRAME_MS = 1000.0 / 60.0
NAME_RE = re.compile(r"^(?:(LONG)_)?T(\d+)_P(\d+)(?:_R(\d+))?_.*\.csv$")


def percentile(sorted_values, p):
    """Linear interpolation between closest ranks (same as numpy's default)."""
    if not sorted_values:
        return float("nan")
    k = (len(sorted_values) - 1) * p / 100.0
    lo = math.floor(k)
    hi = math.ceil(k)
    if lo == hi:
        return sorted_values[lo]
    return sorted_values[lo] + (sorted_values[hi] - sorted_values[lo]) * (k - lo)


def describe(values):
    v = sorted(values)
    n = len(v)
    if n == 0:
        return dict(n=0, mean=float("nan"), median=float("nan"), sd=float("nan"),
                    min=float("nan"), max=float("nan"), p95=float("nan"), p99=float("nan"))
    return dict(n=n, mean=statistics.fmean(v), median=percentile(v, 50),
                sd=statistics.stdev(v) if n > 1 else 0.0, min=v[0], max=v[-1],
                p95=percentile(v, 95), p99=percentile(v, 99))


def fnum(s):
    return float(s) if s not in ("", None) else None


def read_run(path):
    rx, tx, cmd, marks = [], [], [], []
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.reader(f)
        next(reader)
        for row in reader:
            if len(row) < 5:
                continue
            t = int(row[0])
            d = row[1]
            if d == "RX":
                rx.append((t, int(row[2]), int(row[3]), [fnum(x) for x in row[5:27]]))
            elif d == "TX":
                tx.append((t, int(row[2]), int(row[3]), [fnum(x) for x in row[5:27]]))
            elif d == "CMD":
                cmd.append((t, int(row[4]), fnum(row[5])))
            elif d == "MARK":
                marks.append((t, row[4]))
    return rx, tx, cmd, marks


def analyze_run(path, trajectory, period_ms):
    rx, tx, cmd, marks = read_run(path)
    res = dict(file=os.path.basename(path), trajectory=trajectory, period_ms=period_ms)
    if len(rx) < 2:
        res["error"] = "sem frames RX"
        return res, [], [[] for _ in range(6)], [], []

    fps = [float(m[1].split("=", 1)[1]) for m in marks if m[1].startswith("fps=")]
    fps = [x for x in fps if x > 0]
    frame_ms = 1000.0 / statistics.fmean(fps) if fps else DEFAULT_FRAME_MS
    tolerance_ms = 3 * period_ms + frame_ms

    # RTT and joint error: one sample per echo the PLC processed (f16 changes)
    rtt = []
    err_cycle = [[] for _ in range(6)]
    last_echo_count = None
    for t, seq, ts, f in rx:
        if f[15] is None:
            continue
        if last_echo_count is not None and f[15] != last_echo_count and f[7] and f[7] > 0:
            rtt.append(f[8])
            if int(f[6]) == 1:
                for j in range(6):
                    err_cycle[j].append(f[9 + j])
        last_echo_count = f[15]

    # State transitions confirmed by the PLC (f20 counts, f19 latency once Godot echoed the new state)
    transitions = []          # (new state, latency ms or None)
    last_count = rx[0][3][19]
    pending = None
    for t, seq, ts, f in rx[1:]:
        count, latency, state = f[19], f[18], int(f[6])
        if count != last_count:
            if pending is not None:
                transitions.append((pending, None))
            for _ in range(int(count - last_count) - 1):
                transitions.append((None, None))      # transition not seen in any frame
            pending = state
            last_count = count
        if pending is not None and latency is not None and latency >= 0:
            transitions.append((pending, latency))
            pending = None
    if pending is not None:
        transitions.append((pending, None))

    confirmed = [lat for _, lat in transitions if lat is not None]
    within = sum(1 for lat in confirmed if lat <= tolerance_ms)

    # Gaps: arrival interval on the Godot clock and send interval on the PLC clock
    arrivals = [(rx[i][0] - rx[i - 1][0]) / 1000.0 for i in range(1, len(rx))]
    sends = [((rx[i][2] - rx[i - 1][2]) % 2 ** 32) / 1000.0 for i in range(1, len(rx))]
    seq_jumps = sum(1 for i in range(1, len(rx)) if (rx[i][1] - rx[i - 1][1]) % 2 ** 32 != 1)
    gaps = sum(1 for a in arrivals if a > 3 * period_ms)
    disconnects = sum(1 for _, m in marks if m.startswith("disconnect "))

    # Command -> state shown by Godot (TX f8), Godot clock
    cmd_latency = []
    for t_cmd, cid, _ in cmd:
        expected = CMD_EXPECTED_STATE.get(cid)
        if expected is None:
            continue
        lat = None
        for t, seq, ts, f in tx:
            if t > t_cmd and f[7] is not None and int(f[7]) == expected:
                lat = (t - t_cmd) / 1000.0
                break
        cmd_latency.append((cid, lat))

    a = describe(arrivals)
    s = describe(sends)
    r = describe(rtt)
    res.update(
        duration_s=(rx[-1][0] - rx[0][0]) / 1e6,
        rx_frames=len(rx), tx_frames=len(tx),
        applied_fraction=len(tx) / len(rx),
        frame_ms=frame_ms, tolerance_ms=tolerance_ms,
        rtt_n=r["n"], rtt_mean=r["mean"], rtt_p99=r["p99"],
        transitions=len(transitions), transitions_confirmed=len(confirmed), transitions_within_tol=within,
        state_fidelity=within / len(transitions) if transitions else float("nan"),
        transition_latency_mean=statistics.fmean(confirmed) if confirmed else float("nan"),
        transition_latency_max=max(confirmed) if confirmed else float("nan"),
        arrival_mean_ms=a["mean"], arrival_sd_ms=a["sd"], arrival_max_ms=a["max"], arrival_p99_ms=a["p99"],
        send_mean_ms=s["mean"], send_sd_ms=s["sd"], send_max_ms=s["max"],
        gaps_over_3T=gaps, seq_jumps=seq_jumps, disconnections=disconnects,
    )
    return res, rtt, err_cycle, transitions, cmd_latency


def fmt(x, d=3):
    if isinstance(x, float):
        return "nan" if math.isnan(x) else f"{x:.{d}f}"
    return str(x)


def write_csv(path, header, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for row in rows:
            w.writerow([fmt(x, 4) for x in row])


def md_table(header, rows):
    out = ["| " + " | ".join(header) + " |", "|" + "---|" * len(header)]
    out += ["| " + " | ".join(fmt(x) for x in row) + " |" for row in rows]
    return "\n".join(out)


def main():
    runs_dir = sys.argv[1] if len(sys.argv) > 1 else os.path.join("data", "runs")
    out_dir = sys.argv[2] if len(sys.argv) > 2 else os.path.join("data", "results")
    os.makedirs(out_dir, exist_ok=True)

    groups = defaultdict(lambda: dict(runs=[], rtt=[], err=[[] for _ in range(6)], tr=[], cmd=[]))
    per_run = []
    for name in sorted(os.listdir(runs_dir)):
        m = NAME_RE.match(name)
        if not m:
            continue
        kind = "longa" if m.group(1) else "matriz"
        trajectory, period = int(m.group(2)), int(m.group(3))
        res, rtt, err, tr, cl = analyze_run(os.path.join(runs_dir, name), trajectory, period)
        res["kind"] = kind
        per_run.append(res)
        if "error" in res:
            print("AVISO", name, res["error"])
            continue
        g = groups[(kind, trajectory, period)]
        g["runs"].append(res)
        g["rtt"] += rtt
        for j in range(6):
            g["err"][j] += err[j]
        g["tr"] += tr
        g["cmd"] += cl
        print(f"OK {name}: {res['rx_frames']} RX, RTT medio {fmt(res['rtt_mean'])} ms, "
              f"fidelidade {fmt(res['state_fidelity'])}")

    if not per_run:
        print("Nenhum arquivo em", runs_dir)
        return

    keys = sorted(groups)
    cols = sorted({k for r in per_run for k in r}, key=lambda k: (k not in ("file", "kind", "trajectory", "period_ms"), k))
    write_csv(os.path.join(out_dir, "per_run.csv"), cols, [[r.get(c, "") for c in cols] for r in per_run])

    def label(k):
        return ("Longa " if k[0] == "longa" else "") + f"T{k[1]}", k[2]

    # Tabela 1: RTT
    t1h = ["Trajetoria", "Periodo (ms)", "Execucoes", "Amostras", "Media", "Mediana", "DP", "Min", "Max", "P95", "P99"]
    t1 = []
    for k in keys:
        d = describe(groups[k]["rtt"])
        t1.append([*label(k), len(groups[k]["runs"]), d["n"], d["mean"], d["median"], d["sd"], d["min"], d["max"], d["p95"], d["p99"]])
    write_csv(os.path.join(out_dir, "tabela1_rtt.csv"), t1h, t1)

    # Tabela 2: angular error, state "em ciclo"
    t2h = ["Trajetoria", "Periodo (ms)", "Junta", "Amostras", "MAE (graus)", "Erro max (graus)", "RMSE (graus)"]
    t2 = []
    for k in keys:
        for j in range(6):
            e = groups[k]["err"][j]
            if e:
                mae = statistics.fmean(abs(x) for x in e)
                emax = max(abs(x) for x in e)
                rmse = math.sqrt(statistics.fmean(x * x for x in e))
            else:
                mae = emax = rmse = float("nan")
            t2.append([*label(k), f"A{j + 1}", len(e), mae, emax, rmse])
    write_csv(os.path.join(out_dir, "tabela2_erro_angular.csv"), t2h, t2)

    # Tabela 3: states and failures
    t3h = ["Trajetoria", "Periodo (ms)", "Tolerancia (ms)", "Transicoes", "Confirmadas", "Dentro da tolerancia",
           "Fidelidade (%)", "Latencia media (ms)", "Latencia max (ms)", "Intervalo max chegada (ms)",
           "Lacunas > 3T", "Saltos de seq", "Desconexoes", "Frames aplicados (%)"]
    t3 = []
    for k in keys:
        g = groups[k]
        conf = [lat for _, lat in g["tr"] if lat is not None]
        tol = statistics.fmean(r["tolerance_ms"] for r in g["runs"])
        within = sum(r["transitions_within_tol"] for r in g["runs"])
        n_tr = len(g["tr"])
        t3.append([*label(k), tol, n_tr, len(conf), within,
                   100.0 * within / n_tr if n_tr else float("nan"),
                   statistics.fmean(conf) if conf else float("nan"), max(conf) if conf else float("nan"),
                   max(r["arrival_max_ms"] for r in g["runs"]),
                   sum(r["gaps_over_3T"] for r in g["runs"]), sum(r["seq_jumps"] for r in g["runs"]),
                   sum(r["disconnections"] for r in g["runs"]),
                   100.0 * sum(r["tx_frames"] for r in g["runs"]) / sum(r["rx_frames"] for r in g["runs"])])
    write_csv(os.path.join(out_dir, "tabela3_estados_falhas.csv"), t3h, t3)

    # Command -> state shown
    tch = ["Trajetoria", "Periodo (ms)", "Comando", "Enviados", "Exibidos", "Media (ms)", "Mediana (ms)", "Max (ms)"]
    tc = []
    for k in keys:
        by = defaultdict(list)
        for cid, lat in groups[k]["cmd"]:
            by[cid].append(lat)
        for cid in sorted(by):
            ok = sorted(x for x in by[cid] if x is not None)
            d = describe(ok)
            tc.append([*label(k), CMD_NAMES.get(cid, str(cid)), len(by[cid]), len(ok), d["mean"], d["median"], d["max"]])
    write_csv(os.path.join(out_dir, "latencia_comandos.csv"), tch, tc)

    with open(os.path.join(out_dir, "resumo.md"), "w", encoding="utf-8") as f:
        f.write("# Resultados dos experimentos\n\n")
        f.write(f"Arquivos analisados: {len(per_run)} (pasta {runs_dir}).\n\n")
        f.write("## Tabela 1. RTT (ms, relogio do CLP)\n\n" + md_table(t1h, t1) + "\n\n")
        f.write("## Tabela 2. Erro angular por junta (estado em ciclo)\n\n" + md_table(t2h, t2) + "\n\n")
        f.write("## Tabela 3. Fidelidade de estados e falhas de comunicacao\n\n" + md_table(t3h, t3) + "\n\n")
        f.write("## Latencia comando -> estado exibido (ms, relogio do Godot)\n\n" + md_table(tch, tc) + "\n")
    print("Resultados em", out_dir)


if __name__ == "__main__":
    main()
