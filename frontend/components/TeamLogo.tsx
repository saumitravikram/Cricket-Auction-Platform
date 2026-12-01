"use client";

// Team logo, or the team's initials on its colour when no logo is uploaded.
export default function TeamLogo({
  name,
  logo,
  color = "#3B82F6",
  size = 32,
}: {
  name: string;
  logo?: string | null;
  color?: string;
  size?: number;
}) {
  const initials = (name || "?")
    .split(/\s+/)
    .filter(Boolean)
    .slice(0, 2)
    .map((w) => w[0]?.toUpperCase())
    .join("");
  const style = { width: size, height: size, minWidth: size };
  if (logo) {
    return (
      <img
        src={logo}
        alt={`${name} logo`}
        style={style}
        className="rounded-full object-cover bg-gray-800 ring-1 ring-white/10"
      />
    );
  }
  return (
    <div
      style={{ ...style, backgroundColor: color, fontSize: Math.max(10, size * 0.38) }}
      className="rounded-full flex items-center justify-center font-bold text-white ring-1 ring-white/10"
    >
      {initials}
    </div>
  );
}
