<div class="capture-overview" markdown="1">

<!-- MAC_PAIRED_LIVE_APP_SHOT -->

<div class="capture-release-summary" markdown="1">

## Releases

The first download and release notes will appear on
[GitHub Releases](https://github.com/ferazambuja/capture-control-app/releases).

<span id="availability"></span>

### Requirements

Capture Control targets **macOS 14+**, **iOS 17+**, and **iPadOS 17+**. Current
Mac verification is on Apple silicon. HDR viewing requires macOS 15+ and a
supported rendition.

</div>

</div>

<nav class="tool-actions capture-section-links" aria-label="Capture Control sections">
  <a href="#capture">Capture ↓</a>
  <a href="#analyze-on-mac">Analyze on Mac ↓</a>
  <a href="#example-workflow">Test workflow ↓</a>
  <a href="#example-results">Example results ↓</a>
</nav>

<span id="camerapilot-for-iphone-and-ipad"></span>
<span id="iphone-and-ipad"></span>

## Capture

- **Wireless capture from Mac.** Frame a target in Live View, choose a lens
  and output format, and adjust focus, exposure, and white balance. Trigger
  the shutter from Mac and save the originals from the paired iPhone or iPad.
- **Standalone capture on iPhone and iPad.** Set shutter speed and ISO, use
  focus peaking, and review RAW and processed variants in **Saved**. File
  formats and controls depend on the device and lens.
- **Repeatable sequences.** Save exposure brackets and ISO sweeps with repeats
  and operator pauses. Share plans as JSON.
- **AE/AWB/AF response.** Record asynchronous samples of exposure, white-balance
  gains, and lens position from a paired device. Align traces from repeated
  tests to an event marker such as a lighting change.

<!-- IPHONE_CAMERA_APP_SHOT -->

<!-- CAPTURE_SEQUENCE_APP_SHOT -->

<span id="camera-and-image-tests"></span>

## Analyze on Mac

- **Inspect originals.** Probe native Bayer CFA, LinearRAW, ProRAW, and decoded
  RGB. Measure regions, channel statistics, histograms, and strip profiles.
- **Compare outputs.** Compare RAW developments or processed images with
  linked A/B, Blink, and Wipe views. Measure signed differences and RMSE over
  corresponding pixels with an optional common-validity mask.
- **Characterize sensors.** Measure Bayer temporal noise, dark signal, flat-field
  uniformity, photon transfer, and exposure or ISO response. See the
  [photon transfer workflow](#bayer-photon-transfer).
- **Measure targets.** Compare chart patches with CIEDE2000, measure tonal
  response and noise on supported processed series, and check sharpness with
  slanted-edge SFR and MTF50.
- **Export and automate.** Save reusable setups and export CSV, JSON, plots,
  and supported PDF reports. Reopen results with their source, region, and
  units. Run workflows in the Mac app or from the command line.

<!-- REGIONS_APP_SHOT -->

## Example workflow

Working with professional cameras made me appreciate what the iPhone can
capture and want to test how its settings and processing shape the finished
photo.

### Bayer photon transfer

1. **Capture a series.** At a fixed ISO, capture repeated Bayer RAW frames at
   several exposures on a uniformly lit target. Take matching dark frames.
2. **Measure on Mac.** Open **Response / PTC** and plot variance against
   dark-subtracted signal for each of the four Bayer sites.
3. **Export the result.** Save the plot and the numerical result table for
   comparison across capture settings.

The example below uses **40 camera originals** at five levels, including
matching dark frames. Dashed lines show the descriptive fits.

<!-- PHOTON_TRANSFER_APP_SHOT -->

## Example results

### Strip profile

Across the card edge, the normalized red channel rises from about **0.23**
on the black card to **0.88** on the ivory card. The plot and CSV use source-pixel
coordinates from the synthetic still life.

<!-- PROFILE_APP_SHOT -->

<a href="/assets/camera-control/still-life-profile.csv" download>Download the red-channel CSV excerpt</a>.

### Signed luminance difference

Two renders of the same HDR+ scene have a **0.0180** mean absolute luminance
difference and a **0.00070** signed mean across **262,144** matching pixels
in normalized linear units.

<!-- DIFFERENCE_APP_SHOT -->

Adapted from an HDR+ dataset photograph by Samuel W. Hasinoff and colleagues.
The illustration is shared under CC BY-SA 4.0.
[Dataset](https://hdrplusdata.org/dataset.html) ·
[License](https://creativecommons.org/licenses/by-sa/4.0/)

### PDF report and CSV

**Report + Data** exports plots and numerical results. This page shows native
RGB histograms and channel statistics for two regions in the synthetic still life.

<div class="capture-report" markdown="1">

<!-- CHANNEL_REPORT_APP_SHOT -->

<div class="capture-report-data" markdown="1">

<!-- CHANNEL_STATISTICS_TABLES -->

RGB values are rounded to four decimals here. The CSV contains the original precision.

<a href="/assets/camera-control/still-life-channel-statistics.csv" download>Download the channel statistics CSV</a>.

</div>

</div>

The Mac app also includes **Slanted Edge** and **Recording Comparison** examples
under **Help → Open Example**.
