// A small WebP of an image file for tiles and galleries (the server makes it, ~20 KB instead of a multi-megabyte
// screenshot PNG). A format the server cannot shrink (GIF, SVG...) falls back to the file itself once.
export const thumbProps = (fullUrl) => ({
  src: `${fullUrl}&thumbnail=true&fit=true`,
  "data-full": fullUrl,
  onError: (e) => {
    const el = e.currentTarget;
    if (!el.dataset.tried) { el.dataset.tried = "1"; el.src = el.dataset.full; }
  },
});
