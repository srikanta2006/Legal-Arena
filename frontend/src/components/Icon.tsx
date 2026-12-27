const paths = {
  scales: "M12 2v19M7 22h10M4 6l8-2 8 2M4 6l-3 9h6L4 6m16 0-3 9h6l-3-9M1 15q3 5 6 0m10 0q3 5 6 0",
  file: "M2 6V4h8l2 2h10v14H2V6h20M6 11h12M6 15h8",
  book: "M12 6Q7 3 2 5v15q5-2 10 1 5-3 10-1V5q-5-2-10 1v15",
  layers: "M2 7l10-5 10 5-10 5zM2 12l10 5 10-5M2 17l10 5 10-5",
  note: "M5 2h10l4 4v16H5zM14 2v5h5M8 11h8M8 15h8M8 19h5",
  score: "M3 11h3v10H3zM10 3h3v18h-3zM17 7h3v14h-3z",
  left: "M12 5l-7 7 7 7m7-14-7 7 7 7",
  right: "M5 5l7 7-7 7m7-14 7 7-7 7",
  expand: "M3 9V3h6m6 0h6v6m0 6v6h-6m-6 0H3v-6",
  shrink: "M3 9h6V3m6 0v6h6m0 6h-6v6m-6 0v-6H3",
  transcript: "M3 5h1m4 0h13M3 12h1m4 0h13M3 19h1m4 0h13",
  check: "M4 13l5 5L20 6", close: "M5 5l14 14M19 5L5 19",
  play: "M6 4v16l13-8z", pause: "M7 5v14M17 5v14", plus:"M12 4v16M4 12h16",
};
export default function Icon({name}: {name: keyof typeof paths}) {
  return <svg aria-hidden="true" viewBox="0 0 24 24" width="1em" height="1em" fill="none" stroke="currentColor" strokeWidth={1.8} strokeLinejoin="round" strokeLinecap="round"><path d={paths[name]} /></svg>;
}
