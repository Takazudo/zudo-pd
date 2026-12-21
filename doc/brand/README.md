# zudo-pd docs brand

The docs site mark is the approved power-bolt plug: a rounded plug body with a
lightning bolt through the center. The SVG favicon uses `#111111`, or `#ffffff`
under `prefers-color-scheme: dark`. Raster favicons place the same mark in
`#000000` on a white `#ffffff` backing.

This identity belongs to the official docs site (`doc/`) only. Do not copy it
onto hardware artwork such as `boards/board-b/artwork/logo.svg`.

## Files

| File | Contents |
| --- | --- |
| `source/social-card.svg` | Approved 1200 × 630 path-only OGP source (`03-power-bolt-grid`) |
| `public/img/social-card.png` | Opaque 1200 × 630 PNG used as `og:image` / `twitter:image` |
| `public/favicon.svg` | Adaptive `#111111` / `#ffffff` SVG favicon |
| `public/favicon.ico` | Black mark on white, frames 16/32/48 |
| `public/favicon-16x16.png`, `public/favicon-32x32.png` | Black mark on white, exact sizes |

## Regenerating

Normal docs builds use the committed files and need none of these tools.

Use the repository Node version. From the repository root, install the optional
rendering tools into a temporary directory:

```sh
zwp_social_tools="$(mktemp -d)"
npm install --prefix "$zwp_social_tools" --no-save --package-lock=false \
  @resvg/resvg-js@2.6.2 sharp@0.35.6
NODE_PATH="$zwp_social_tools/node_modules" node doc/brand/source/render-social-card.cjs
NODE_PATH="$zwp_social_tools/node_modules" node doc/brand/source/render-favicons.cjs
```

The social-card renderer reads `source/social-card.svg`, rasterizes it at
3600 px wide with resvg, then uses sharp to remove the alpha channel, resize to
1200 px wide and encode the opaque PNG at compression level 9. Rendering writes
only `doc/public/img/social-card.png`. Regenerating the approved SVG should
match the committed PNG byte for byte.

The favicon renderer writes `favicon-16x16.png`, `favicon-32x32.png` and
`favicon.ico` from the same mark geometry as `public/favicon.svg`.
