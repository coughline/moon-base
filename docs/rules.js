// The study choices the page applies. Eric owns these; see DECISIONS.md.

// An hour counts as dark when less than this share of the Sun's disc is showing at the panel.
const DARK_BELOW = 0.5;

// Panels need ground gentler than this many degrees, averaged over a 20 m square.
const MAX_SLOPE = 10;

// Which of two sites is the better place for solar panels? Return true if a beats b.
// Each site has: sun (share of the month's sunlight, 0 to 1), dark (longest run of dark hours),
// slope (degrees) and hits (how many of its 16 five-metre squares hold a real laser reading).
function better(a, b) {
  // TODO(human): decide what "best" means. This stand-in takes the shortest dark run, then most sun.
  if (a.dark !== b.dark) return a.dark < b.dark;
  return a.sun > b.sun;
}
