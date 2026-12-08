It gives colorists, QC teams, and imaging engineers a workspace to examine decoded signal values, check HDR metadata, and quantify differences between versions, from a single pixel to a full sequence. Every finding should identify the source, the exact frame or interval, what was measured, and the coverage behind it so someone can revisit and verify the result.

Apple silicon · macOS 26 or later

[Features](#features) · [App views](#app-views) · [Official release page](https://github.com/ferazambuja/hdr-video-tools-showcase)

<figure class="hdr-shot">
  <img src="/assets/hdr-video-tools/hdr-viewer.avif" width="2972" height="1996" alt="Night Harbor in HDR Video Tools with RGB Parade, the All RGB histogram, and the scan timeline.">
  <figcaption><strong>1,732 nits peak luminance Y</strong> · <strong>71 pixels above 1,000 nits</strong> · <strong>144 pictures scanned</strong>. Night Harbor at 00:03.500.</figcaption>
</figure>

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

Panels from the native macOS app using synthetic Night Harbor media. The viewer capture above includes the matching HDR source picture.

<figure class="hdr-shot">
  <img src="/assets/hdr-video-tools/hdr-scope-panels.avif" width="1824" height="1528" alt="False Color with its nit scale, Gamut Classes with its legend, RGB Parade with an All RGB histogram, and CIE 1931 xy density.">
  <figcaption>False Color, Gamut Classes, RGB Parade, All RGB histogram, and CIE 1931 xy chromaticity.</figcaption>
</figure>

<figure class="hdr-shot">
  <img src="/assets/hdr-video-tools/hdr-comparison-panels.avif" width="1824" height="2056" alt="HDR reference and candidate stills above a Delta E ITP map, the selected threshold result in Scan Findings, and the native 10-bit P010 Code Parade.">
  <figcaption>HDR A/B stills, ΔEITP difference map, Scan Findings, and the 10-bit P010 Code Parade.</figcaption>
</figure>

## Availability

For public availability, macOS downloads, and release notes, see the [official HDR Video Tools release page](https://github.com/ferazambuja/hdr-video-tools-showcase).
