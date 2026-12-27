# Custom Hollow-Shaft BLDC/QDD Motor Fabrication & Assembly SOP

> **Safety Notice:** Strong NdFeB N45UH magnets and Hi-Pot tests pose pinch and high-voltage hazards. Use PPE, non-magnetic tooling, and insulated benches.

## Selected Reference Configuration
- **Joint Bearing:** `THK_RU42` (`L10h = 300.9 h`, `S0 = 1.22`)
- **Motor / Driver Pair:** `cubemars_ri70` + `custom_stm32g474_drv8353` (`compatible = True`, `PWM ripple = 9.2%`)

## Step-by-Step Assembly Sequence
1. **Stator Lamination & Slot Insulation:** Stack `NO20/M270-35A` sheets; line slots with `Nomex 410`.
2. **FSCW Winding & Thermistor:** Wind Class H copper coils; embed `NTC 10k/PT1000` into end-turns.
3. **VPI Varnish & Cure:** Vacuum-pressure impregnate stator and oven-cure per varnish datasheet.
4. **Rotor Magnet Bonding:** Clean `4140` back-iron; bond alternating `N-S-N-S` `N45UH` magnets with `DP460/EA 9460` using a non-magnetic jig.
5. **Dynamic Balance:** Balance rotor assembly to `ISO 1940 G2.5`.
6. **Bearing Press-Fit:** Press ONLY on the fitted ring (never through balls/rollers). Check smooth rotation.
7. **Non-Magnetic Airgap Shim Insertion:** Place `0.5-0.8 mm` brass/Mylar **non-magnetic feeler shims** around circumference before lowering rotor into stator; withdraw shims only after endcap bolts seat.
8. **Encoder & Holding Brake:** Mount hollow-shaft absolute encoder (`<= 0.05 mm` runout) and `24 V` spring-applied holding brake.
9. **EOL QC Gate:**
   - Phase resistance/inductance balance `<= +/-3%`
   - Back-EMF constant `K_e` and unpowered backdrive torque check
   - **Hi-Pot dielectric test:** `500-1500 VAC`, 1 min, leakage `< 1 mA` (winding to housing)
