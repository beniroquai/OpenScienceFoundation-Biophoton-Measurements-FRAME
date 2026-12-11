# S1 - calibration, Andor iXon Ultra 888 EMCCD

Bias, photon transfer and linearity with the beta light in the infinity space (auto-exposed ladder from the turret's beta slot), dark current over the ladder, beta light at the sample plane.

| | |
|---|---|
| Run | `2026-12-09_23-14-08_andor_calibration` |
| Experiment | S1_calibration |
| Server / detector | http://100.64.247.11:80/imswitch/api / Andor |
| Frames | 116 |
| First / last frame | 2026-12-09T23:15:52 / 2026-12-09T23:27:49 |

## Summary

- **excess_noise_sq:** 2
- **pixel_step:** 1
- **offset_adu:** 590
- **read_noise_adu:** 109.8
- **bias_frames:** 20
- **adu_per_e:** 76.91
- **e_per_adu:** 0.013
- **ptc_slope_adu:** 153.8
- **ptc_intercept_adu2:** -2.746e+04
- **ptc_rel_residual_rms:** 0.1296
- **ptc_signal_range_adu:** [200.22592202455263, 33660.16432511187]
- **read_noise_e:** 1.427
- **linearity_slope_adu_s:** 5.997e+05
- **linearity_max_residual_pct:** 25.22
- **linearity_exposures_s:** [0.00763, 0.015300000000000001, 0.0229, 0.0305, 0.038200000000000005, 0.0458]
- **dark_current_adu_px_s:** 1.094e+04
- **dark_current_e_px_s:** 142.3
- **dark_note:** from the short ladder; S2 dark frames give it at the run exposure
- **camera_temperature_c_min_max:** [-60.11, -60.11]
- **enclosure_temperature_c_min_max:** [24.397, 24.567]
- **humidity_pct_min_max:** [33.502, 33.704]

## Figures

![environment](figures/environment.png)
![linearity](figures/linearity.png)
![ptc](figures/ptc.png)

## Settings

```json
{
  "experiment": "S1_calibration",
  "server": "http://100.64.247.11:80/imswitch/api",
  "detector": "Andor",
  "camera": "andor",
  "camera_preset": {
    "label": "Andor iXon Ultra 888 EMCCD",
    "detector": "Andor",
    "backend": "recording",
    "settings": {
      "output_amplifier": "Electron Multiplying",
      "readout_rate": "1 MHz",
      "gain": 300,
      "binning": 4,
      "cooler": true,
      "target_temperature": -60
    },
    "cooldown": {
      "tolerance_c": 1.0,
      "timeout_s": 2700
    },
    "settle_s": 60,
    "excess_noise_sq": 2.0,
    "pixel_um": 13.0,
    "readout_binning": 4,
    "image_binning": 1,
    "full_scale_adu": 65535,
    "transient_dilate": [
      1,
      15
    ]
  },
  "camera_readback": {
    "output_amplifier": "Electron Multiplying",
    "readout_rate": "1 MHz",
    "gain": 300,
    "binning": 4,
    "cooler": true,
    "target_temperature": -60
  },
  "dry_run": false,
  "software": {
    "python": "3.12.13",
    "numpy": "2.4.2",
    "imswitchclient": "v0.3.0",
    "imswitch": "v26.1.0-beta.0-28-ge18aa84-t20261207094006-pr344"
  },
  "kind": "slim_calibration",
  "optics": {
    "name": "4x/0.20 pair",
    "magnification": 1.0
  },
  "steps": [
    {
      "label": "bias",
      "shutter": "closed",
      "exposure_ms": 1,
      "n_frames": 20
    },
    {
      "label": "autoexposure",
      "auto_exposure": {
        "target": 0.7,
        "percentile": 99.5,
        "start_ms": 10,
        "full_scale_adu": 65535
      }
    },
    {
      "label": "ptc_light",
      "shutter": "beta",
      "exposure_rel": 0.16666666666666666,
      "n_frames": 8
    },
    {
      "label": "ptc_dark",
      "shutter": "closed",
      "exposure_rel": 0.16666666666666666,
      "n_frames": 8
    },
    {
      "label": "ptc_light",
      "shutter": "beta",
      "exposure_rel": 0.3333333333333333,
      "n_frames": 8
    },
    {
      "label": "ptc_dark",
      "shutter": "closed",
      "exposure_rel": 0.3333333333333333,
      "n_frames": 8
    },
    {
      "label": "ptc_light",
      "shutter": "beta",
      "exposure_rel": 0.5,
      "n_frames": 8
    },
    {
      "label": "ptc_dark",
      "shutter": "closed",
      "exposure_rel": 0.5,
      "n_frames": 8
    },
    {
      "label": "ptc_light",
      "shutter": "beta",
      "exposure_rel": 0.6666666666666666,
      "n_frames": 8
    },
    {
      "label": "ptc_dark",
      "shutter": "closed",
      "exposure_rel": 0.6666666666666666,
      "n_frames": 8
    },
    {
      "label": "ptc_light",
      "shutter": "beta",
      "exposure_rel": 0.8333333333333334,
      "n_frames": 8
    },
    {
      "label": "ptc_dark",
      "shutter": "closed",
      "exposure_rel": 0.8333333333333334,
      "n_frames": 8
    },
    {
      "label": "ptc_light",
      "shutter": "beta",
      "exposure_rel": 1.0,
      "n_frames": 8
    },
    {
      "label": "ptc_dark",
      "shutter": "closed",
      "exposure_rel": 1.0,
      "n_frames": 8
    }
  ],
  "turret_macro": "Shutter_turret",
  "analysis": {
    "pixel_step": 1
  },
  "auto_exposure": {
    "exposure_ms": 45.8,
    "offset_adu": 650.0,
    "signal_adu": 44818.3,
    "fraction": 0.6907,
    "target": 0.7,
    "percentile": 99.5,
    "converged": true,
    "iterations": [
      {
        "exposure_ms": 10.0,
        "signal_adu": 11754.3,
        "fraction": 0.1812
      },
      {
        "exposure_ms": 38.6,
        "signal_adu": 38321.0,
        "fraction": 0.5906
      },
      {
        "exposure_ms": 45.8,
        "signal_adu": 44818.3,
        "fraction": 0.6907
      }
    ]
  }
}
```

## Files

- `config.json` settings, `events.log` timeline, `frames.csv` one row per frame
- `environment.csv` camera and enclosure log, `analysis.csv` per-frame results
- `raw/` 116 full bit-depth TIFFs
- `report.ipynb` redraws every figure from this folder (run all cells)
