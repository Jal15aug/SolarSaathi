export const CHART_COLORS = {
  navy: "#102A43",
  deepNavy: "#0B1F33",
  amber: "#F5A623",
  warmYellow: "#FFC857",
  green: "#16865B",
  teal: "#148A8A",
  info: "#3478C4",
  error: "#D64545",
  muted: "#8190A5",
} as const;

export const CHART_SERIES = [
  "#16865B",
  "#148A8A",
  "#102A43",
  "#F5A623",
  "#3478C4",
  "#C27B13",
];

export function getChartAxis(dark: boolean) {
  return {
    grid: dark ? "#22314A" : "#E3E9F0",
    tick: dark ? "#94A3B8" : "#52647A",
    tooltipBg: dark ? "#111C2E" : "#FFFFFF",
    tooltipBorder: dark ? "#22314A" : "#E3E9F0",
    tooltipText: dark ? "#F1F5F9" : "#172B4D",
  };
}

export function tooltipStyle(dark: boolean) {
  const c = getChartAxis(dark);
  return {
    backgroundColor: c.tooltipBg,
    border: `1px solid ${c.tooltipBorder}`,
    borderRadius: 10,
    fontSize: 12,
    color: c.tooltipText,
    boxShadow: "0 4px 14px rgba(16,42,67,0.08)",
  };
}
