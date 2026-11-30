"use client";

export type Speciality = "Batsman" | "Bowler" | "All-rounder" | "Wicket-keeper";
export const SPECIALITIES: Speciality[] = ["Batsman", "Bowler", "All-rounder", "Wicket-keeper"];

export interface PlayerProfile {
  matches: number;
  runs: number;
  wickets: number;
  speciality: string | null;
}

// Map a players-info / user row to a PlayerProfile.
export const toProfile = (row: {
  matches_played?: number;
  runs_scored?: number;
  wickets_taken?: number;
  speciality?: string | null;
}): PlayerProfile => ({
  matches: row.matches_played ?? 0,
  runs: row.runs_scored ?? 0,
  wickets: row.wickets_taken ?? 0,
  speciality: row.speciality ?? null,
});

// Inline stat block shown under the player on the auction screens (not a popup).
export default function PlayerStats({
  profile,
  size = "md",
}: {
  profile?: PlayerProfile;
  size?: "md" | "lg";
}) {
  if (!profile) return null;
  const big = size === "lg";
  const items: [string, string | number][] = [
    ["Matches", profile.matches],
    ["Runs", profile.runs],
    ["Wickets", profile.wickets],
    ["Speciality", profile.speciality || "—"],
  ];
  return (
    <div className={`grid grid-cols-4 gap-2 ${big ? "mt-4" : "mt-3"}`}>
      {items.map(([label, value]) => (
        <div key={label} className="bg-gray-800/80 rounded-lg px-2 py-2 text-center">
          <p className={`text-gray-500 uppercase tracking-wider ${big ? "text-xs" : "text-[10px]"}`}>{label}</p>
          <p className={`font-bold text-white ${big ? "text-2xl" : "text-base"} truncate`}>{value}</p>
        </div>
      ))}
    </div>
  );
}
