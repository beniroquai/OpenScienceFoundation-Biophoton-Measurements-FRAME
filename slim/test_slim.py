"""Checks of the slim protocol against the simulator. Run: python test_slim.py (or pytest).

Each test drives the real acquisition code (ProtocolAcquisition, run folders, environment log)
with `slim.Simulator` standing in for ImSwitch, the shutter, the pump and the beta light, then
checks that the analysis recovers what the simulator was told.
"""
import json
import tempfile
import threading
import time
from pathlib import Path

import numpy as np

import slim

QUIET = lambda *a, **k: None    # noqa: E731


def run_protocol(sim, camera, experiment, steps, root, shutter=None, fluidics=None,
                 operator=None, background=False, **config):
    run, env, detector, preset = slim.prepare(sim, camera, experiment, "test", dry_run=True,
                                              data_root=root, env_period_s=3600, **config)
    run.update_config(steps=steps)
    acq = slim.ProtocolAcquisition(run, sim, detector, steps,
                                   shutter or sim.shutter(log=QUIET),
                                   fluidics or sim.fluidics(log=QUIET),
                                   operator=operator or sim.operator,
                                   backend=preset["backend"], poll_s=0, settle_s=0)
    if background:
        return run, env, acq.start()
    acq.run()
    env.stop()
    assert acq.state["phase"] == "done", acq.state
    return run, env, acq


def expected_leaf_rates(sim, roi):
    """Electrons per pixel per second in `roi` without afterglow: (water, h2o2)."""
    x, y, w, h = roi
    m = sim.leaf_mask[y:y + h, x:x + w].astype(float)
    e = sim.leaf_edge[y:y + h, x:x + w].astype(float)
    f = sim.media["h2o2"]
    base = sim.leaf_e_s * m.mean()
    resp = sim.leaf_e_s * (m * (1 + (f - 1) * 0.5) + e * (f - 1) * 3).mean()
    return base, resp


def test_leaf_schedule():
    steps = slim.leaf_schedule(1200, 3, 6, dark_every=3)
    labels = [s["label"] for s in steps]
    assert labels[0] == "fill" and steps[0]["exchange"] == "water"
    assert sum(1 for s in steps if s.get("exchange") == "h2o2") == 1
    n = {}
    for s in steps:
        if s.get("exposure_ms"):
            n[s["label"]] = n.get(s["label"], 0) + s["n_frames"]
    assert n["baseline"] + n["response"] + n["dark"] == 9 + 18 + 4, n
    assert n["dark"] == 4 + 2 + 4, n           # 2 + 2 at the ends, 2 in baseline, 4 in response
    ends = slim.leaf_schedule(1200, 3, 6, darks="ends")
    assert sum(s["n_frames"] for s in ends if s["label"] == "dark") == 4
    print(slim.describe(steps))


def check_calibration(camera, exposures_ms, root):
    sim = slim.Simulator(camera, seed=1)
    steps = slim.calibration_schedule(exposures_ms, n_frames=8, n_bias=20, bias_ms=1,
                                      reference_ms=exposures_ms[-1])
    run, _, _ = run_protocol(sim, camera, "S1_calibration", steps, root,
                             kind="slim_calibration", optics={"name": "test", "magnification": 1},
                             analysis={"pixel_step": 1})
    s = slim.redraw(run.dir)
    m = sim.model
    assert abs(s["adu_per_e"] / m["adu_per_e"] - 1) < 0.05, (camera, s["adu_per_e"])
    assert abs(s["read_noise_adu"] / m["read_adu"] - 1) < 0.1, (camera, s["read_noise_adu"])
    assert abs(s["offset_adu"] - m["offset"]) < 0.05 * m["read_adu"] + 2, s["offset_adu"]
    assert s["linearity_max_residual_pct"] < 3, s["linearity_max_residual_pct"]
    expect = (sim.ref * sim.beta_e_s * 0.05).sum()
    assert abs(s["ref_total_e_s"] / expect - 1) < 0.08, (s["ref_total_e_s"], expect)
    print(f"{camera}: {s['adu_per_e']:.1f} ADU/e- (true {m['adu_per_e']}), read noise "
          f"{s['read_noise_adu']:.1f} ADU, linearity {s['linearity_max_residual_pct']:.2f} %, "
          f"reference {s['ref_total_e_s']:.0f} e-/s (true {expect:.0f})")
    return s


def test_calibration():
    with tempfile.TemporaryDirectory() as tmp:
        check_calibration("toupcam", [2, 5, 10, 20, 25], tmp)
        check_calibration("andor", [5, 10, 20, 50, 100], tmp)


def test_leaf_run_interleaved_darks_with_drift():
    """The dark level drifts by 20 ADU/h; interleaved darks still give the right ratio."""
    with tempfile.TemporaryDirectory() as tmp:
        sim = slim.Simulator("toupcam", seed=2, afterglow=0, offset_drift_adu_h=20)
        steps = slim.leaf_schedule(1200, 3, 4, dark_every=3)
        run, _, _ = run_protocol(sim, "toupcam", "S2_leaf_water_h2o2", steps, tmp,
                                 kind="slim_leaf", condition="leaf",
                                 optics={"name": "test", "magnification": 1},
                                 analysis={"e_per_adu": 1 / sim.model["adu_per_e"]})
        slim.bp.set_rois(run.dir, sim.rois)
        s = slim.redraw(run.dir)
        base, resp = expected_leaf_rates(sim, sim.rois["sample"])
        assert abs(s["sample_baseline_e"] / base - 1) < 0.1, (s["sample_baseline_e"], base)
        assert abs(s["sample_ratio"] / (resp / base) - 1) < 0.1, (s["sample_ratio"], resp / base)
        assert abs(s["background_baseline_e"]) < 0.1 * base, s["background_baseline_e"]
        proto = slim.read_protocol(run.dir)
        assert list(proto["value"][proto["action"].astype(str) == "exchange_done"]) == ["water", "h2o2"]
        print(f"leaf: ratio {s['sample_ratio']:.2f} (true {resp / base:.2f}), baseline "
              f"{s['sample_baseline_e']:.4f} e-/px/s (true {base:.4f}), dark drift "
              f"{s['dark_drift_adu']:.0f} ADU")
        return s


def test_controls_and_summary():
    with tempfile.TemporaryDirectory() as tmp:
        cal_sim = slim.Simulator("toupcam", seed=3)
        cal_steps = slim.calibration_schedule([2, 5, 10, 20, 25], n_frames=8, reference_ms=25)
        run_protocol(cal_sim, "toupcam", "S1_calibration", cal_steps, tmp,
                     kind="slim_calibration", optics={"name": "4x/0.20 pair", "magnification": 1})
        ratios = {}
        for cond, leaf, seed in (("leaf", True, 4), ("leaf", True, 5), ("water_control", True, 6),
                                 ("no_leaf", False, 7)):
            c = slim.CONDITIONS[cond]
            sim = slim.Simulator("toupcam", seed=seed, afterglow=0, leaf=leaf)
            steps = slim.leaf_schedule(1200, 2, 2, c["baseline"], c["response"], dark_every=3)
            run, _, _ = run_protocol(sim, "toupcam", "S2_leaf_water_h2o2", steps, tmp,
                                     kind="slim_leaf", condition=cond,
                                     sample={"id": f"leaf{seed}"},
                                     optics={"name": "4x/0.20 pair", "magnification": 1})
            slim.bp.set_rois(run.dir, sim.rois)
            ratios[(cond, seed)] = slim.redraw(run.dir).get("sample_ratio")
            time.sleep(1.1)                # run folders are named by the second
        assert abs(ratios[("water_control", 6)] - 1) < 0.1, ratios
        cal, leaves = slim.collect(tmp, include_dry=True)
        assert len(cal) == 1 and len(leaves) == 4
        assert all(r["calibration"] == cal[0]["run"] for r in leaves)
        no_leaf = next(r for r in leaves if r["condition"] == "no_leaf")
        leaf = next(r for r in leaves if r["condition"] == "leaf")
        assert abs(no_leaf["baseline_e_mm2_s"]) < 0.1 * leaf["baseline_e_mm2_s"], (no_leaf, leaf)
        dark_true = cal_sim.model["dark_e_s"] * cal_sim.dsnu[20:60, 20:60].mean()  # roughly the ROI
        assert 0.5 < leaf["dark_signal_e_px_s"] / dark_true < 1.5, (leaf["dark_signal_e_px_s"], dark_true)
        stats = slim.group_stats(leaves)
        assert next(s for s in stats if s["condition"] == "leaf")["n"] == 2
        out = Path(tmp) / "slim_summary"
        fig = slim.fig_paired(leaves)
        out.joinpath("figures").mkdir(parents=True)
        fig.savefig(out / "figures" / "paired.png")
        slim.write_summary(out, cal, leaves, stats)
        assert (out / "README.md").read_text().count("| toupcam |") == 3
        print("controls:", {k[0]: round(v, 2) for k, v in ratios.items() if v})


def test_operator_in_background():
    """Darks at the ends with a shutter the operator moves, while the acquisition runs in the
    background thread: the run waits for confirm() each time."""
    with tempfile.TemporaryDirectory() as tmp:
        sim = slim.Simulator("toupcam", seed=8, afterglow=0)
        asked = []
        op = slim.Operator(log=asked.append)
        shutter = slim.Shutter("prompt", operator=op, log=QUIET)
        steps = slim.leaf_schedule(600, 0.5, 0.5, darks="ends", start_darks=1, end_darks=1)
        run, env, acq = run_protocol(sim, "toupcam", "S2_leaf_water_h2o2", steps, tmp,
                                     shutter=shutter, operator=op, background=True,
                                     kind="slim_leaf", condition="leaf")
        confirmed, t_end = 0, time.time() + 60
        while acq.running and time.time() < t_end:
            if op.pending and op.asked > confirmed:     # a new request
                confirmed += 1
                op.confirm()
            time.sleep(0.05)
        env.stop()
        assert acq.state["phase"] == "done", acq.state
        assert confirmed == 3, (confirmed, asked)       # close, open, close
        print(f"operator confirmed {confirmed} shutter moves in the background")


class SerialRecorder:
    """Stands in for ImSwitch's UC2ConfigController/writeSerial: records (channel, value)."""

    base_uri = "http://test"

    def __init__(self):
        self.sent = []

    def get_json(self, url, payload=None):
        assert url.endswith("/UC2ConfigController/writeSerial"), url
        cmd = json.loads(payload["payload"])
        assert cmd["task"] == "/laser_act", cmd
        self.sent.append((cmd["LASERid"], cmd["LASERval"]))
        return 1


def test_slider_and_pumps():
    """Dark slider on channels 1/2 and pumps on 3/4: the /laser_act sequence ImSwitch sends."""
    esp = SerialRecorder()
    slider = slim.bp.DarkSlider(esp, travel_s=0, middle_s=0, log=QUIET)
    slider.beta()
    assert esp.sent == [(2, 0), (1, 1023), (1, 0)], esp.sent
    esp.sent.clear()
    slider.dark()          # to the open stop, then back towards the beta light for middle_s
    assert esp.sent == [(1, 0), (2, 1023), (2, 0), (2, 0), (1, 1023), (1, 0)], esp.sent
    assert slider.position == "dark"

    esp.sent.clear()
    pumps = slim.bp.Pumps(esp, {"water": 3, "h2o2": 4}, log=QUIET)
    hooks = pumps.hooks()
    fluidics = slim.Fluidics("callable", hooks["select"], hooks["pump_on"], hooks["pump_off"],
                             flush_s=0, settle_s=0, log=QUIET)
    fluidics.exchange("h2o2")
    assert esp.sent == [(3, 0), (4, 0), (4, 1023), (3, 0), (4, 0)], esp.sent
    try:
        fluidics.exchange("ethanol")
    except KeyError:
        pass
    else:
        raise AssertionError("unknown reservoir accepted")

    steps = slim.calibration_schedule([10, 20], n_frames=2, beta_on_slider=True)
    assert not any(s.get("prompt") for s in steps), steps
    try:
        slim.calibration_schedule([10], reference_ms=10, beta_on_slider=True)
    except ValueError:
        pass
    else:
        raise AssertionError("sample-plane reference accepted with the beta light on the slider")


def auto_settings(camera, **extra):
    return {"full_scale_adu": slim.CAMERAS[camera]["full_scale_adu"], "start_ms": 100, **extra}


def test_turret_auto_ladder():
    """Beta light in the turret, longest exposure found by the camera, ladder spread evenly:
    the top of the beta light lands near 70 % of the range and the PTC still gives the gain."""
    with tempfile.TemporaryDirectory() as tmp:
        for camera in ("toupcam", "andor"):
            sim = slim.Simulator(camera, seed=11)
            steps = slim.calibration_schedule(None, n_frames=8, n_bias=20,
                                              beta_in_shutter=True, auto=auto_settings(camera))
            assert not any(s.get("prompt") for s in steps), steps
            run, _, _ = run_protocol(sim, camera, "S1_calibration", steps, tmp,
                                     kind="slim_calibration", analysis={"pixel_step": 1})
            cfg = slim.bp.load_config(run.dir)
            ae = cfg["auto_exposure"]
            assert ae["converged"] and abs(ae["fraction"] - 0.7) < 0.08, ae
            frames = slim.bp.read_table(run.dir / "frames.csv")
            labels = frames["label"].astype(str)
            light = sorted(set(frames["exposure_ms"][labels == "ptc_light"]))
            dark = sorted(set(frames["exposure_ms"][labels == "ptc_dark"]))
            assert light == dark and len(light) == 6, (light, dark)
            steps_ms = np.diff([0] + light)          # linear: equal steps from zero
            assert np.ptp(steps_ms) <= 0.02 * light[-1], light
            assert light[-1] == ae["exposure_ms"], (light, ae)
            proto = slim.read_protocol(run.dir)
            assert "beta" in set(proto["value"].astype(str)), "light frames not at the beta slot"
            s = slim.redraw(run.dir)
            assert abs(s["adu_per_e"] / sim.model["adu_per_e"] - 1) < 0.05, (camera, s["adu_per_e"])
            print(f"{camera}: longest {ae['exposure_ms']:g} ms at {ae['fraction']:.0%} after "
                  f"{len(ae['iterations'])} frames, ladder {light}, {s['adu_per_e']:.1f} ADU/e- "
                  f"(true {sim.model['adu_per_e']})")
            time.sleep(1.1)


MODES = {"low_power_off": {"low_power": False}, "low_power_on": {"low_power": True}}


def test_dark_ladder_low_power():
    """S1 on the ToupTek ends with a dark ladder in both camera modes: their dark currents come out
    in e-/px/s with the run's own gain, and the camera goes back to the mode it was in."""
    with tempfile.TemporaryDirectory() as tmp:
        sim = slim.Simulator("toupcam", shape=(192, 192), seed=13)
        detector = slim.detector_of(sim, "toupcam")
        assert slim.bp.available_modes(sim, detector, MODES, QUIET) == MODES
        steps = slim.calibration_schedule(None, n_frames=8, n_bias=10, beta_in_shutter=True,
                                          auto=auto_settings("toupcam"))
        steps += slim.dark_ladder_schedule([1, 10, 60, 300, 900], 4, MODES,
                                           slim.CAMERAS["toupcam"]["dark_limit_adu_s"])
        print(slim.describe(steps))
        run, _, _ = run_protocol(sim, "toupcam", "S1_calibration", steps, tmp,
                                 kind="slim_calibration", analysis={"pixel_step": 1})
        assert sim.params["low_power"] is False
        s = slim.redraw(run.dir)
        off, on = s["dark_ladders"]
        true_off = sim.model["dark_e_s"] * np.median(sim.dsnu)       # the median pixel
        for row, truth in ((off, true_off), (on, true_off * sim.model["low_power_dark"])):
            for how in ("mean", "variance"):
                value, error = row[f"dark_current_e_px_s_from_{how}"], row[f"error_from_{how}"]
                assert abs(value - truth) < 0.15 * truth + 3 * error, (row["mode"], how, value, truth)
        assert abs(on["times_first_from_mean"] - sim.model["low_power_dark"]) < 0.08, on
        assert s["e_per_adu_used"] == s["e_per_adu"] and not s["warnings"], s
        assert abs(s["adu_per_e"] / sim.model["adu_per_e"] - 1) < 0.05, s["adu_per_e"]
        assert (run.dir / "figures" / "dark_ladder.png").exists()
        assert "| low_power_on |" in (run.dir / "README.md").read_text(encoding="utf-8")
        assert "dark_check" in set(slim.read_protocol(run.dir)["action"].astype(str))
        print(f"dark current off {off['dark_current_e_px_s_from_mean']:.2g}, on "
              f"{on['dark_current_e_px_s_from_mean']:.2g} e-/px/s (true {true_off:.2g}, "
              f"{true_off * sim.model['low_power_dark']:.2g})")


def test_dark_ladder_stops_at_light():
    """Light at the closed shutter ends the run before the long frames, weak light as well as light
    that saturates them; what was taken stays."""
    for leak_e_s in (0.5, 5000):
        with tempfile.TemporaryDirectory() as tmp:
            sim = slim.Simulator("toupcam", seed=14, shut_leak_e_s=leak_e_s)
            steps = slim.calibration_schedule([2, 5, 10], n_frames=4, n_bias=4, beta_in_shutter=True)
            steps += slim.dark_ladder_schedule([1, 10, 60], 2, MODES, limit_adu_s=5)
            run, env, acq = run_protocol(sim, "toupcam", "S1_calibration", steps, tmp,
                                         background=True, kind="slim_calibration",
                                         analysis={"pixel_step": 1})
            while acq.running:
                time.sleep(0.05)
            env.stop()
            assert acq.state["phase"] == "error", acq.state
            assert "light reaches the sensor" in acq.state["error"], acq.state
            labels = list(slim.bp.read_table(run.dir / "frames.csv")["label"])
            assert len(labels) == 4 + 3 * 8 and not any(v.startswith("dark_") for v in labels), labels
            assert slim.redraw(run.dir)["bias_frames"] == 4        # what there is can be analysed


def test_dark_ladder_without_low_power():
    """An ImSwitch that does not know the setting: one ladder with the camera as it is."""
    with tempfile.TemporaryDirectory() as tmp:
        sim, said = slim.Simulator("toupcam", seed=15), []
        del sim.params["low_power"]
        modes = slim.bp.available_modes(sim, slim.detector_of(sim, "toupcam"), MODES, said.append)
        assert modes is None and "low_power" in said[0], said
        steps = slim.dark_ladder_schedule([1, 60, 300], 2, modes, limit_adu_s=5)
        run, _, _ = run_protocol(sim, "toupcam", "S1_calibration", steps, tmp,
                                 kind="slim_calibration", analysis={"pixel_step": 1})
        s = slim.redraw(run.dir)
        assert "dark_ladders" not in s and s["dark_slope_adu_per_s"] > 0, s


def test_leaf_run_calibrates_itself():
    """S2 with the turret: shut (bias) -> beta ladder -> the leaf run. The run's own ladder gives
    e-/ADU, the leaf analysis ignores the calibration frames, S3 uses the run's gain."""
    with tempfile.TemporaryDirectory() as tmp:
        sim = slim.Simulator("toupcam", seed=12, afterglow=0)
        cal = slim.calibration_schedule(None, n_frames=8, n_bias=10, beta_in_shutter=True,
                                        auto=auto_settings("toupcam"))
        steps = slim.leaf_schedule(1200, 2, 2, dark_every=3, calibration=cal)
        assert steps[0]["label"] == "fill" and steps[1]["label"] == "bias", steps[:2]
        run, _, _ = run_protocol(sim, "toupcam", "S2_leaf_water_h2o2", steps, tmp,
                                 kind="slim_leaf", condition="leaf", sample={"id": "self_cal"},
                                 optics={"name": "test", "magnification": 1},
                                 analysis={"e_per_adu": None, "pixel_step": 1})
        slim.bp.set_rois(run.dir, sim.rois)
        s = slim.redraw(run.dir)
        true_e = 1 / sim.model["adu_per_e"]
        assert abs(s["calibration_e_per_adu"] / true_e - 1) < 0.05, s["calibration_e_per_adu"]
        assert s["frames_dark"] == 2 + 2 + 2, s          # only the leaf darks, not ptc_dark/bias
        base, resp = expected_leaf_rates(sim, sim.rois["sample"])
        assert abs(s["sample_baseline_e"] / base - 1) < 0.12, (s["sample_baseline_e"], base)
        assert abs(s["sample_ratio"] / (resp / base) - 1) < 0.1, (s["sample_ratio"], resp / base)
        _, leaves = slim.collect(tmp, include_dry=True)
        assert leaves[0]["calibration"] == "in-run beta ladder", leaves[0]
        assert (run.dir / "figures" / "calibration_ptc.png").exists()
        print(f"self-calibrated leaf run: {1 / s['calibration_e_per_adu']:.1f} ADU/e- (true "
              f"{sim.model['adu_per_e']}), ratio {s['sample_ratio']:.2f} (true {resp / base:.2f})")


def test_snap_stops_live_view():
    """With the live view on, ImSwitch snaps stale frames: it must be off before every snap."""
    calls = []

    class Client:
        base_uri = "http://test/imswitch/api"
        live = True

        def __init__(self):
            self.settingsManager = self.recordingManager = self

        def getDetectorNames(self):
            return ["Andor", "ObservationCamera"]

        def get_json(self, url, payload=None):
            if url.endswith("/getLiveViewActive"):
                return self.live
            assert url.endswith("/stopLiveView"), url
            calls.append(payload["detectorName"])
            self.live = False

        def snapAndWait(self, name, **kwargs):
            assert not self.live, "snapped from the live stream"
            return {"relativeFilePath": name}

    client = Client()
    assert slim.bp.snap_recording(client, "a") == "a" == slim.bp.snap_recording(client, "a")
    assert calls == ["Andor", "ObservationCamera"], calls


class AufgabenServer:
    """Stands in for ImSwitch's AufgabenController: one turret macro, records every run."""

    base_uri = "http://test/imswitch/api"
    MACRO = {"name": "Shutter_turret", "title": "Shutter turret", "parameters": {
        "position": {"type": "choice", "default": "shut", "choices": ["open", "beta", "shut"]}}}

    def __init__(self, fail_first=0):
        self.runs, self.fail_first, self.n = [], fail_first, 0

    def post_json(self, url, payload=None, **kwargs):
        assert url.endswith("/AufgabenController/runAufgabenMacro"), url
        self.n += 1
        if self.n <= self.fail_first:
            raise RuntimeError("409 A job is already running")
        self.runs.append(payload)
        return {"run_id": f"r{len(self.runs)}", "folder": None}

    def get_json(self, url, payload=None, **kwargs):
        if url.endswith("/listAufgabenMacros"):
            return [self.MACRO]
        assert url.endswith("/getAufgabenStatus"), url
        return {"run_id": f"r{len(self.runs)}", "state": "finished", "elapsed_s": 2.1}


def test_turret_macro():
    """ShutterTurret runs the ImSwitch macro with the slot name (REST, no aufgabenManager) and
    tries again after a refusal; check() catches a missing macro before a run starts."""
    server = AufgabenServer(fail_first=1)
    turret = slim.bp.ShutterTurret(server, log=QUIET).check()
    shutter = slim.turret_shutter(turret, settle_s=0, log=QUIET)
    for state in ("closed", "beta", "open", "open"):
        shutter.set(state)
    assert [r["parameters"] for r in server.runs] == [{"position": p} for p in
                                                      ("shut", "beta", "open")], server.runs
    assert turret.position == "open" and server.n == 4      # one refused, three moves
    for bad in (slim.bp.ShutterTurret(server, macro="Shutter", log=QUIET),
                slim.bp.ShutterTurret(server, parameter="slot", log=QUIET)):
        try:
            bad.check()
        except ValueError as e:
            print("check:", e)
        else:
            raise AssertionError("check() accepted a missing macro or parameter")
    try:
        slim.Shutter("callable", turret.open, turret.dark, log=QUIET).set("beta")
    except ValueError:
        pass
    else:
        raise AssertionError("a shutter without beta_fn moved to beta")


if __name__ == "__main__":
    import matplotlib
    matplotlib.use("Agg")
    tests = [test_leaf_schedule, test_calibration, test_leaf_run_interleaved_darks_with_drift,
             test_controls_and_summary, test_operator_in_background, test_slider_and_pumps,
             test_turret_auto_ladder, test_dark_ladder_low_power, test_dark_ladder_stops_at_light,
             test_dark_ladder_without_low_power, test_leaf_run_calibrates_itself, test_turret_macro,
             test_snap_stops_live_view]
    failed = 0
    for t in tests:
        try:
            t()
            print(f"ok   {t.__name__}\n")
        except Exception as e:                   # report all, not only the first
            failed += 1
            print(f"FAIL {t.__name__}: {type(e).__name__}: {e}\n")
    print(f"{len(tests) - failed}/{len(tests)} passed")
    raise SystemExit(1 if failed else 0)
