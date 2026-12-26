/**
 * TypeScript / Bun bridge connecting gait-analysis sagittal kinematics
 * (e.g., GaitLab frames) to virtual exoskeleton control mode selection,
 * Assist-as-Needed (AAN) torque recommendations, and IEC 80601-2-78 safety flags.
 *
 * Zero external dependencies. Run self-tests via:
 *   bun run gait_control_bridge.ts --test
 */

export type GaitProfile =
  | "normal"
  | "complete_sci"
  | "hemiparesis"
  | "foot_drop"
  | "parkinsons";

export type RanchoPhase =
  | "IC"
  | "LR"
  | "MSt"
  | "TSt"
  | "PSw"
  | "ISw"
  | "MSw"
  | "TSw";

export type ControlMode =
  | "transparent"
  | "full_trajectory_mpc"
  | "asymmetric_aan"
  | "ankle_pulse_exosuit"
  | "fog_cueing_impedance";

export interface GaitSample {
  timeS: number;
  hipDeg: number;
  kneeDeg: number;
  ankleDeg: number;
  mtcCm: number;
  ranchoPhase: RanchoPhase;
  profile: GaitProfile;
  freezeIndex?: number;
  hipVelDegS?: number;
  kneeVelDegS?: number;
  ankleVelDegS?: number;
}

export interface JointTargetDeg {
  hipDeg: number;
  kneeDeg: number;
  ankleDeg: number;
}

export interface AanState {
  kpHip: number;
  kpKnee: number;
  kpAnkle: number;
  prevTorqueNm: { hip: number; knee: number; ankle: number };
}

export interface BridgeOutput {
  mode: ControlMode;
  recommendedTorqueNm: { hip: number; knee: number; ankle: number };
  updatedAanState: AanState;
  safetyFlags: string[];
  clinicalAlerts: string[];
}

const DEG_TO_RAD = Math.PI / 180;

const DEFAULT_LIMITS = {
  maxTorqueNm: { hip: 45, knee: 40, ankle: 35 },
  maxRateNmS: 250,
  romRad: {
    hip: [-0.45, 1.2],
    knee: [-0.08, 1.65],
    ankle: [-0.55, 0.45],
  } as Record<"hip" | "knee" | "ankle", [number, number]>,
  softMarginRad: 0.08,
  softWallKp: 80,
};

export function selectControlMode(profile: GaitProfile): ControlMode {
  switch (profile) {
    case "normal":
      return "transparent";
    case "complete_sci":
      return "full_trajectory_mpc";
    case "hemiparesis":
      return "asymmetric_aan";
    case "foot_drop":
      return "ankle_pulse_exosuit";
    case "parkinsons":
      return "fog_cueing_impedance";
  }
}

export function stepAanStiffness(
  currentKp: number,
  errorRad: number,
  kpMin = 2,
  kpMax = 80,
  gamma = 0.995,
  alphaErr = 0.8,
  deadzoneRad = 0.04,
): number {
  const excess = Math.max(0, Math.abs(errorRad) - deadzoneRad);
  const next = gamma * currentKp + alphaErr * excess;
  return Math.max(kpMin, Math.min(kpMax, next));
}

export function applySafetyEnvelope(
  joint: "hip" | "knee" | "ankle",
  cmdTorqueNm: number,
  prevTorqueNm: number,
  angleRad: number,
  dt: number,
): { torqueNm: number; flags: string[] } {
  const flags: string[] = [];
  let tau = cmdTorqueNm;

  const [minRom, maxRom] = DEFAULT_LIMITS.romRad[joint];
  const lowWall = minRom + DEFAULT_LIMITS.softMarginRad;
  const highWall = maxRom - DEFAULT_LIMITS.softMarginRad;
  if (angleRad < lowWall) {
    flags.push(`SOFT_ROM_WALL_LOW_${joint.toUpperCase()}`);
    tau += DEFAULT_LIMITS.softWallKp * (lowWall - angleRad);
  } else if (angleRad > highWall) {
    flags.push(`SOFT_ROM_WALL_HIGH_${joint.toUpperCase()}`);
    tau -= DEFAULT_LIMITS.softWallKp * (angleRad - highWall);
  }

  const maxStep = DEFAULT_LIMITS.maxRateNmS * dt;
  const delta = tau - prevTorqueNm;
  if (Math.abs(delta) > maxStep) {
    flags.push(`SLEW_RATE_LIMITED_${joint.toUpperCase()}`);
    tau = prevTorqueNm + Math.sign(delta) * maxStep;
  }

  const maxTau = DEFAULT_LIMITS.maxTorqueNm[joint];
  const clamped = Math.max(-maxTau, Math.min(maxTau, tau));
  if (clamped !== tau) {
    flags.push(`TORQUE_CLAMPED_${joint.toUpperCase()}`);
  }

  return { torqueNm: clamped, flags };
}

export function evaluateFrame(
  sample: GaitSample,
  target: JointTargetDeg,
  aanState: AanState,
  dt = 0.01,
): BridgeOutput {
  const mode = selectControlMode(sample.profile);
  const safetyFlags: string[] = [];
  const clinicalAlerts: string[] = [];

  const hipErr = (target.hipDeg - sample.hipDeg) * DEG_TO_RAD;
  const kneeErr = (target.kneeDeg - sample.kneeDeg) * DEG_TO_RAD;
  const ankleErr = (target.ankleDeg - sample.ankleDeg) * DEG_TO_RAD;

  let kpHip = aanState.kpHip;
  let kpKnee = aanState.kpKnee;
  let kpAnkle = aanState.kpAnkle;

  let rawHip = 0;
  let rawKnee = 0;
  let rawAnkle = 0;

  if (mode === "transparent") {
    kpHip = 2;
    kpKnee = 2;
    kpAnkle = 2;
  } else if (mode === "full_trajectory_mpc") {
    kpHip = 70;
    kpKnee = 65;
    kpAnkle = 50;
    rawHip = kpHip * hipErr;
    rawKnee = kpKnee * kneeErr;
    rawAnkle = kpAnkle * ankleErr;
  } else if (mode === "asymmetric_aan") {
    kpHip = stepAanStiffness(kpHip, hipErr);
    kpKnee = stepAanStiffness(kpKnee, kneeErr);
    kpAnkle = stepAanStiffness(kpAnkle, ankleErr);
    rawHip = kpHip * hipErr;
    rawKnee = kpKnee * kneeErr;
    rawAnkle = kpAnkle * ankleErr;
  } else if (mode === "ankle_pulse_exosuit") {
    kpAnkle = stepAanStiffness(kpAnkle, ankleErr, 2, 60);
    if (sample.ranchoPhase === "MSw" || sample.ranchoPhase === "ISw") {
      rawAnkle = kpAnkle * ankleErr + 4.0; // Dorsiflexion clearance boost
    } else if (sample.ranchoPhase === "PSw") {
      rawAnkle = kpAnkle * ankleErr - 12.0; // Plantarflexion push-off pulse
    } else {
      rawAnkle = kpAnkle * ankleErr;
    }
  } else if (mode === "fog_cueing_impedance") {
    const fi = sample.freezeIndex ?? 0;
    if (fi >= 2.5) {
      clinicalAlerts.push("FOG_DETECTED_TRIGGER_CUEING");
      rawHip = 2.0 * Math.sign(hipErr || 1); // Gentle rhythmic cueing nudge
      rawAnkle = 1.5;
    } else {
      rawHip = 6.0 * hipErr;
      rawAnkle = 4.0 * ankleErr;
    }
  }

  if (
    (sample.ranchoPhase === "MSw" || sample.ranchoPhase === "ISw") &&
    sample.mtcCm < 1.5
  ) {
    clinicalAlerts.push("LOW_MTC_FOOT_DROP_RISK");
    if (mode !== "transparent") {
      rawAnkle += 3.5; // Extra dorsiflexion boost (positive in ISB)
    }
  }

  const hipSafe = applySafetyEnvelope(
    "hip",
    rawHip,
    aanState.prevTorqueNm.hip,
    sample.hipDeg * DEG_TO_RAD,
    dt,
  );
  const kneeSafe = applySafetyEnvelope(
    "knee",
    rawKnee,
    aanState.prevTorqueNm.knee,
    sample.kneeDeg * DEG_TO_RAD,
    dt,
  );
  const ankleSafe = applySafetyEnvelope(
    "ankle",
    rawAnkle,
    aanState.prevTorqueNm.ankle,
    sample.ankleDeg * DEG_TO_RAD,
    dt,
  );

  safetyFlags.push(...hipSafe.flags, ...kneeSafe.flags, ...ankleSafe.flags);

  return {
    mode,
    recommendedTorqueNm: {
      hip: Number(hipSafe.torqueNm.toFixed(4)),
      knee: Number(kneeSafe.torqueNm.toFixed(4)),
      ankle: Number(ankleSafe.torqueNm.toFixed(4)),
    },
    updatedAanState: {
      kpHip,
      kpKnee,
      kpAnkle,
      prevTorqueNm: {
        hip: hipSafe.torqueNm,
        knee: kneeSafe.torqueNm,
        ankle: ankleSafe.torqueNm,
      },
    },
    safetyFlags,
    clinicalAlerts,
  };
}

function assert(cond: boolean, msg: string): void {
  if (!cond) {
    throw new Error(`ASSERTION FAILED: ${msg}`);
  }
}

function runSelfTests(): void {
  const initState: AanState = {
    kpHip: 20,
    kpKnee: 20,
    kpAnkle: 20,
    prevTorqueNm: { hip: 0, knee: 0, ankle: 0 },
  };
  const target: JointTargetDeg = { hipDeg: 25, kneeDeg: 55, ankleDeg: 5 };

  // 1. All 5 profile mode mappings
  assert(selectControlMode("normal") === "transparent", "normal -> transparent");
  assert(
    selectControlMode("complete_sci") === "full_trajectory_mpc",
    "complete_sci -> full_trajectory_mpc",
  );
  assert(
    selectControlMode("hemiparesis") === "asymmetric_aan",
    "hemiparesis -> asymmetric_aan",
  );
  assert(
    selectControlMode("foot_drop") === "ankle_pulse_exosuit",
    "foot_drop -> ankle_pulse_exosuit",
  );
  assert(
    selectControlMode("parkinsons") === "fog_cueing_impedance",
    "parkinsons -> fog_cueing_impedance",
  );

  // 2. Normal transparent mode outputs zero torque
  const normalOut = evaluateFrame(
    {
      timeS: 0.5,
      hipDeg: 20,
      kneeDeg: 45,
      ankleDeg: 2,
      mtcCm: 2.1,
      ranchoPhase: "MSw",
      profile: "normal",
    },
    target,
    initState,
  );
  assert(normalOut.recommendedTorqueNm.hip === 0, "transparent hip torque 0");
  assert(normalOut.clinicalAlerts.length === 0, "normal no alerts");

  // 3. Foot drop triggers MTC alert and dorsiflexion boost
  const fdOut = evaluateFrame(
    {
      timeS: 0.78,
      hipDeg: 22,
      kneeDeg: 40,
      ankleDeg: -10,
      mtcCm: 0.9,
      ranchoPhase: "MSw",
      profile: "foot_drop",
    },
    target,
    initState,
    0.1,
  );
  assert(
    fdOut.clinicalAlerts.includes("LOW_MTC_FOOT_DROP_RISK"),
    "foot drop triggers LOW_MTC alert",
  );
  assert(fdOut.recommendedTorqueNm.ankle > 0, "foot drop gives +DF boost");

  // 4. Complete SCI slew-rate limit & high torque clamp
  const sciOut = evaluateFrame(
    {
      timeS: 0.2,
      hipDeg: -10,
      kneeDeg: 0,
      ankleDeg: -20,
      mtcCm: 2.0,
      ranchoPhase: "ISw",
      profile: "complete_sci",
    },
    target,
    initState,
    0.01,
  );
  assert(
    sciOut.safetyFlags.some((f) => f.startsWith("SLEW_RATE_LIMITED_")),
    "complete_sci triggers slew-rate limit",
  );
  assert(
    Math.abs(sciOut.recommendedTorqueNm.hip) <= 2.5 + 1e-6,
    "hip torque obeys dt=0.01 slew cap (2.5 Nm)",
  );

  // 5. Parkinson's FOG alert
  const pdOut = evaluateFrame(
    {
      timeS: 1.5,
      hipDeg: 10,
      kneeDeg: 15,
      ankleDeg: 0,
      mtcCm: 1.8,
      ranchoPhase: "MSt",
      profile: "parkinsons",
      freezeIndex: 3.4,
    },
    target,
    initState,
    0.05,
  );
  assert(
    pdOut.clinicalAlerts.includes("FOG_DETECTED_TRIGGER_CUEING"),
    "parkinsons triggers FOG alert",
  );

  // 6. Soft ROM wall triggers near upper knee limit
  const romRes = applySafetyEnvelope("knee", 0, 0, 1.65, 0.1);
  assert(
    romRes.flags.includes("SOFT_ROM_WALL_HIGH_KNEE"),
    "soft ROM wall triggers at knee upper bound",
  );
  assert(romRes.torqueNm < 0, "soft ROM wall applies restoring negative torque");

  console.log("PASS: gait_control_bridge.ts (6/6 checks passed)");
}

if (import.meta.main && process.argv.includes("--test")) {
  runSelfTests();
}
