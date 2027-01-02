// Illustrative FX, turnover and participation. The tender uses a rounded gross spread.
export function capacity(weight) {
  const position = 1_000_000 * 7 * weight / 100;
  return {position, stake: position / 1_000_000_000 * 100, days: Math.ceil(position / (2_000_000 * .05))};
}

export function tender(accepted, residualMove) {
  return accepted / 100 * 16.58 + (1 - accepted / 100) * residualMove;
}
