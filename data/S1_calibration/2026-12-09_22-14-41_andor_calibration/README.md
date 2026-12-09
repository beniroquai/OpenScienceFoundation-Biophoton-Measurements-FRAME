# S1 - calibration, Andor iXon Ultra 888 EMCCD

Bias, photon transfer and linearity with the beta light in the infinity space (auto-exposed ladder from the turret's beta slot), dark current over the ladder, beta light at the sample plane.

| | |
|---|---|
| Run | `2026-12-09_22-14-41_andor_calibration` |
| Experiment | S1_calibration |
| Server / detector | http://100.64.247.11:80/imswitch/api / Andor |
| Frames | 116 |
| First / last frame | 2026-12-09T22:17:58 / 2026-12-09T22:29:51 |

## Summary

- **excess_noise_sq:** 2
- **pixel_step:** 1
- **offset_adu:** 589.7
- **read_noise_adu:** 109.2
- **bias_frames:** 20
- **adu_per_e:** 76.42
- **e_per_adu:** 0.01308
- **ptc_slope_adu:** 152.8
- **ptc_intercept_adu2:** -2.625e+04
- **ptc_rel_residual_rms:** 0.1118
- **ptc_signal_range_adu:** [196.8852339561755, 32807.01252408478]
- **read_noise_e:** 1.429
- **linearity_slope_adu_s:** 5.299e+05
- **linearity_max_residual_pct:** 21.27
- **linearity_exposures_s:** [0.00868, 0.0174, 0.0261, 0.0347, 0.0434, 0.0521]
- **dark_current_adu_px_s:** 1.098e+04
- **dark_current_e_px_s:** 143.7
- **dark_note:** from the short ladder; S2 dark frames give it at the run exposure
- **camera_temperature_c_min_max:** [-79.81, -58.85]
- **enclosure_temperature_c_min_max:** [25.051, 25.363]
- **humidity_pct_min_max:** [32.254, 32.764]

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
    "exposure_ms": 52.1,
    "offset_adu": 652.0,
    "signal_adu": 45079.5,
    "fraction": 0.6948,
    "target": 0.7,
    "percentile": 99.5,
    "converged": true,
    "iterations": [
      {
        "exposure_ms": 10.0,
        "signal_adu": 10526.6,
        "fraction": 0.1622
      },
      {
        "exposure_ms": 43.1,
        "signal_adu": 37584.0,
        "fraction": 0.5793
      },
      {
        "exposure_ms": 52.1,
        "signal_adu": 45079.5,
        "fraction": 0.6948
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
