/* PD-to-score transformation using Good/Bad odds. */
(function (global) {
  "use strict";
  function scoreFromPd(pd, config) {
    const baseScore = Number(config.baseScore);
    const baseOdds = Number(config.baseOdds);
    const pdo = Number(config.pdo);
    if (![baseScore, baseOdds, pdo].every(Number.isFinite) || baseOdds <= 0 || pdo <= 0) {
      throw new Error("Base Score must be finite; Base Odds and PDO must be positive.");
    }
    const value = Number(pd);
    if (!Number.isFinite(value) || value < 0 || value > 1) throw new Error("PD must be between 0 and 1.");
    const clipped = Math.min(1 - 1e-6, Math.max(1e-6, value));
    const factor = pdo / Math.log(2);
    const odds = (1 - clipped) / clipped;
    return baseScore + factor * Math.log(odds / baseOdds);
  }
  function referencePd(baseOdds) { return 1 / (1 + Number(baseOdds)); }
  global.CreditScoring = { scoreFromPd, referencePd };
})(window);