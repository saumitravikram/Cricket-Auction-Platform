// Bid increment rules. Amounts are in rupees.
// Keep in sync with backend/app/core/bidding.py.

export const LAKH = 100_000;
export const CRORE = 100 * LAKH;

export interface BidBracket {
  from: number; // bracket applies when the current bid is >= this amount
  step: number; // bid jump inside this bracket
}

// Default rule. From 10 lakh up: (whole crores + 1) * 10 lakh
//   10L to <1Cr -> 10L, 1Cr to <2Cr -> 20L, 2Cr to <3Cr -> 30L, ...
// Below 10 lakh: the original small tiers.
const defaultStep = (currentBid: number): number => {
  if (currentBid >= 10 * LAKH) return (Math.floor(currentBid / CRORE) + 1) * 10 * LAKH;
  if (currentBid >= LAKH) return 10_000;
  if (currentBid >= 10_000) return 1_000;
  if (currentBid >= 1_000) return 100;
  return 50;
};

// Step for the current bid, using the event's brackets when it has any.
export const getMinBidStep = (currentBid: number, brackets?: BidBracket[] | null): number => {
  if (!brackets || brackets.length === 0) return defaultStep(currentBid);
  const ordered = [...brackets].sort((a, b) => a.from - b.from);
  let step = ordered[0].step;
  for (const b of ordered) {
    if (currentBid >= b.from) step = b.step;
    else break;
  }
  return step;
};

// Starting point for the organizer's bracket editor (matches the default rule from 10 lakh up).
export const DEFAULT_BRACKETS: BidBracket[] = [
  { from: 0, step: 10 * LAKH },
  { from: CRORE, step: 20 * LAKH },
  { from: 2 * CRORE, step: 30 * LAKH },
  { from: 3 * CRORE, step: 40 * LAKH },
  { from: 4 * CRORE, step: 50 * LAKH },
];

export const formatMoney = (n: number): string => {
  if (n >= CRORE) return `${+(n / CRORE).toFixed(2)} Cr`;
  if (n >= LAKH) return `${+(n / LAKH).toFixed(2)} L`;
  return n.toLocaleString();
};
