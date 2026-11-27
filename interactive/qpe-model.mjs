// SPDX-License-Identifier: MIT
// Ideal textbook QPE on an eigenstate, with the positive-sign QFT convention.
const MAX_BITS = 8;

function validateBits(bits) {
  if (typeof bits !== "number" || !Number.isInteger(bits) || bits < 1 || bits > MAX_BITS) {
    throw new RangeError("Phase bits must be an integer from 1 to 8.");
  }
  return bits;
}

export function normalizePhase(phase) {
  if (typeof phase !== "number" || !Number.isFinite(phase)) {
    throw new TypeError("The eigenphase must be a finite number.");
  }
  const value = phase - Math.floor(phase);
  // A tiny negative input can round to one during subtraction. Canonicalize
  // that unrepresentable boundary to zero, keeping every returned phase in
  // [0, 1). This also removes signed zero.
  return value === 0 || value === 1 ? 0 : value;
}

function sinc(value) {
  if (Math.abs(value) < 1e-4) {
    const square = value * value;
    return 1 - square / 6 + square * square / 120 - square * square * square / 5040;
  }
  return Math.sin(value) / value;
}

export function qpeDistribution(phase, bits) {
  const phi = normalizePhase(phase);
  const size = 2 ** validateBits(bits);
  // Removing an integer before sin avoids residual off-bin probabilities when
  // phi is exactly on the binary grid. Multiplication by size is an exact
  // binary exponent shift over this bounded domain.
  const offset = size * phi - Math.round(size * phi);
  const numerator = Math.sin(Math.PI * offset);
  return Array.from({ length: size }, (_, bin) => {
    let delta = phi - bin / size;
    delta -= Math.round(delta);
    if (delta === 0) return 1;
    if (Math.abs(delta) < 1e-7) {
      return (sinc(Math.PI * size * delta) / sinc(Math.PI * delta)) ** 2;
    }
    return (numerator / (size * Math.sin(Math.PI * delta))) ** 2;
  });
}

export function accessSchedule(bits) {
  return Array.from({ length: validateBits(bits) }, (_, wire) => ({ wire, power: 2 ** wire }));
}

export function qpeStatistics(phase, bits) {
  const phi = normalizePhase(phase);
  const probabilities = qpeDistribution(phi, bits);
  const size = probabilities.length;
  const schedule = accessSchedule(bits);
  const nearest = Math.round(size * phi) % size;
  const largest = Math.max(...probabilities);
  const tieTolerance = 16 * Number.EPSILON;
  const modeIndex = probabilities[nearest] >= largest - tieTolerance
    ? nearest : probabilities.findIndex(value => value >= largest - tieTolerance);
  const lower = Math.floor(size * phi) % size;
  const upper = Math.ceil(size * phi) % size;
  const adjacentIndices = lower === upper ? [lower] : [lower, upper];
  const modeEstimate = modeIndex / size;
  const directError = Math.abs(modeEstimate - phi);
  return {
    phase: phi,
    bits,
    size,
    probabilities,
    resolution: 1 / size,
    modeIndex,
    modeEstimate,
    modeBinary: `0.${modeIndex.toString(2).padStart(bits, "0")}`,
    modeProbability: probabilities[modeIndex],
    circularError: Math.min(directError, 1 - directError),
    adjacentIndices,
    adjacentProbability: adjacentIndices.reduce((total, bin) => total + probabilities[bin], 0),
    totalQueries: schedule.reduce((total, item) => total + item.power, 0),
    maxPower: schedule[schedule.length - 1].power,
    schedule,
  };
}
