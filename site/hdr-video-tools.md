It gives colorists, QC teams, and imaging engineers a workspace to examine decoded signal values, check HDR metadata, and quantify differences between versions, from a single pixel to a full sequence. Every finding should identify the source, the exact frame or interval, what was measured, and the coverage behind it so someone can revisit and verify the result.

Apple silicon · macOS 26 or later

[Features](#features) · [App views](#app-views) · [Official release page](https://github.com/ferazambuja/hdr-video-tools-showcase)

## Features

### Picture modes and scopes

- **Viewer modes.** HDR Source, False Color, Gamut Classes, Zebra, Histogram Band Mask, and R/G/B Channel Solo.
- **Waveforms and histograms.** Luminance Y, maxRGB, RGB Parade, RGB Overlay, channel histograms, numeric bands, and near-black zoom. Applicable nits, PQ-equivalent codes, exposure guides, and HDR reference-white stops.
- **Color.** CIE 1931 xy density, Rec.709, P3-D65 and BT.2020 boundaries, applicable mastering guides, gamut maps, and pixel counts.

### Pixel and signal inspection

- **Probes and regions.** Hover and pinned source samples, active areas, pixel grid, line and segment profiles, brightest-pixel navigation, and connected Bright Regions.
- **Paused native P010.** Y′CbCr Code Parade with range counts, vectorscope with 75% and 100% references, and reconstructed RGB excursion measurements.
- **Media and rendering.** Searchable container and stream fields, HDR10 declarations and available HDR10+ and Dolby Vision frame metadata. Linked source and result views for paused tone mapping.

### A/B comparison

- **Inputs and modes.** Compatible stills, matched paused video frames, and qualified reference sequences. Side by Side, Wipe, Blink, and Map.
- **Differences.** Linked areas, probes, line profiles and supported scopes. Signed luminance differences, ΔEITP, difference distributions and regions, and matched video range findings.

### Scan and report

- **Analysis.** Full-file and interval scans, peak and mean timelines, threshold and gamut findings, and exact-picture restores where coverage supports them. Pixel traces and repeated-picture checks on verified sources.
- **Exports.** Indexed Findings, checkpoint recovery, JSON measurements, CSV tables, PDFs, PQ frame PNGs, and SDR diagnostic PNGs.

Mode availability depends on the source, playback state, and measurement coverage. Pixel measurements describe the decoded signal.

## App views

Native macOS captures using synthetic Night Harbor media.

<figure class="hdr-shot">
  <picture>
    <source media="(dynamic-range: high)" type="image/avif" srcset="/assets/hdr-video-tools/01-workspace-hdr.avif">
    <img src="/assets/hdr-video-tools/01-workspace.png" width="2100" height="1410" alt="HDR Source with a luminance waveform, histogram, and completed measurement timeline." loading="lazy">
  </picture>
  <figcaption>HDR Source, luminance waveform, histogram, and timeline. <a class="hdr-asset-link" href="/assets/hdr-video-tools/01-workspace-hdr.avif">Open HDR image</a></figcaption>
</figure>

<details class="hdr-detail">
<summary>RGB scopes, gamut, native code values, and Findings</summary>
<figure class="hdr-shot"><img src="/assets/hdr-video-tools/06-rgb-scopes.png" width="2972" height="1996" alt="RGB Parade and All RGB histogram next to the HDR picture." loading="lazy"><figcaption>RGB Parade and All RGB histogram.</figcaption></figure>
<figure class="hdr-shot"><img src="/assets/hdr-video-tools/03-gamut.png" width="2972" height="1996" alt="Gamut Classes with a labeled key and an expanded CIE 1931 xy plot." loading="lazy"><figcaption>Gamut Classes and CIE 1931 xy.</figcaption></figure>
<figure class="hdr-shot"><img src="/assets/hdr-video-tools/07-native-code-parade.png" width="1644" height="1348" alt="Measured P010 Code Parade with separate Y′, Cb and Cr plots and nominal and out-of-range counts." loading="lazy"><figcaption>Decoded 10-bit Y′, Cb and Cr with per-plane counts.</figcaption></figure>
<figure class="hdr-shot"><img src="/assets/hdr-video-tools/05-scan-findings.png" width="1584" height="1224" alt="Scan Findings with the selected peak picture at 3.500 seconds and above-threshold pixel counts." loading="lazy"><figcaption>Scan Findings with exact picture navigation.</figcaption></figure>
</details>

<figure class="hdr-shot">
  <picture>
    <source media="(dynamic-range: high)" type="image/avif" srcset="/assets/hdr-video-tools/04-side-by-side-hdr.avif">
    <img src="/assets/hdr-video-tools/04-side-by-side.png" width="2100" height="1457" alt="Two HDR stills side by side. The reference has a cyan beacon and the candidate an amber beacon." loading="lazy">
  </picture>
  <figcaption>Compare Stills in Side by Side mode. <a class="hdr-asset-link" href="/assets/hdr-video-tools/04-side-by-side-hdr.avif">Open HDR image</a></figcaption>
</figure>

<details class="hdr-detail">
<summary>ΔEITP difference map</summary>
<figure class="hdr-shot"><img src="/assets/hdr-video-tools/04-compare.png" width="2100" height="1457" alt="Delta E ITP map showing changes around the beacon, its reflection, and the moon." loading="lazy"><figcaption>ΔEITP map for the same A/B pair.</figcaption></figure>
</details>

## Availability

For public availability, macOS downloads, and release notes, see the [official HDR Video Tools release page](https://github.com/ferazambuja/hdr-video-tools-showcase).
