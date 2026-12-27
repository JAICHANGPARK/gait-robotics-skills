# OpenFOAM `chtMultiRegionFoam` Case — Pelvic Cooling Duct

Exported by `gait-robot-thermal-stress-testing/scripts/airflow_cfd_heatsink_simulator.py`.

- **Selected Fan:** `Sunon 40x40x10 mm 12V Radial Blower (MF40101V2-B)`
- **IP54 Intake Mesh:** `True`
- **Analytic P-Q Operating Point:** `3.58 CFM` (`1.69 L/s`) @ `10.6 Pa` (`v_fin = 1.42 m/s`, `Re = 607`)
- **Ambient Temp:** `25.0 °C` (`298.15 K`)
- **Total Heat Load:** `42.0 W` (MOSFET `16.0 W`, Regen `22.0 W`, MCU `4.0 W`)
- **Key Files:** `0/air/p_rgh` contains the exact OpenFOAM `fan` `jumpTable` boundary condition derived from the fan P-Q curve; `constant/solid/pcb_housing/fvOptions` defines the localized volumetric heat sources.
