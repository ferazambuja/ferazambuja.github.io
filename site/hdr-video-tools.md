In development · Apple silicon · macOS 26 or later

<figure class="hdr-shot">
  <a href="/assets/hdr-video-tools/hdr-viewer.avif"><img src="/assets/hdr-video-tools/hdr-viewer-preview.avif" width="2880" height="1904" alt="Night Harbor in HDR Video Tools with RGB Parade, an RGB histogram and the scan timeline. Opens the lossless image."></a>
  <figcaption>Synthetic Night Harbor demo at 00:03.500. Decoded luminance (Y) peaks at 1,732 nits and the scan covers 144 frames.</figcaption>
</figure>

## Features

- **Inspect the decoded signal.** Use scopes, pixel probes and region measurements to see where highlights and colors land.
- **Compare versions.** Use linked A/B views to examine luminance differences and ΔEITP maps across compatible still images or matched paused video frames.
- **Scan and revisit findings.** Measure a whole file or a selected interval, save your findings, and jump back to measured frames.

## Image quality roadmap

**Up next.** I’m making RGB histogram overlap and paused 10-bit signal range easier to read, and clarifying how to preview a finding, locate it on the timeline, or reopen its exact frame.

**Planned.** I plan to extend the Dolby Vision and HDR10+ histories so you can compare metadata with decoded picture measurements when the method, area and time span match.

**In exploration.** I’m testing whether a banding cue can reliably point to affected areas in HDR still images and paused frames. I’m also studying how HDR metadata affects highlights and color in matched reference renders.

[See the full image quality roadmap on GitHub](https://github.com/ferazambuja/hdr-video-tools#image-quality-roadmap)

## App views

<figure class="hdr-shot">
  <a href="/assets/hdr-video-tools/hdr-scope-panels.avif"><img src="/assets/hdr-video-tools/hdr-scope-panels-preview.avif" width="1784" height="1461" loading="lazy" alt="False Color and Gamut Classes with legends, RGB Parade, histogram and CIE 1931 xy density. Opens the lossless image."></a>
  <figcaption>Signal scopes and color diagnostics.</figcaption>
</figure>
<figure class="hdr-shot">
  <a href="/assets/hdr-video-tools/hdr-comparison-panels.avif"><img src="/assets/hdr-video-tools/hdr-comparison-panels-preview.avif" width="1784" height="2013" loading="lazy" alt="HDR reference and candidate stills, a Delta E ITP map, Scan Findings and a P010 Code Parade. Opens the lossless image."></a>
  <figcaption>A/B comparison, saved findings and native 10-bit Y′CbCr codes.</figcaption>
</figure>
