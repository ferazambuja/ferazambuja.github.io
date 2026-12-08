## Engineering case study

I began building HDR Research App as an instrument for my master's thesis in
color science. It now lets researchers create their own studies and trace each
response back to the stimulus and interval. The engineering challenge is to
preserve what the researcher requested, what the app presented, and what the
participant reported in one session record.

## Authoring a stimulus in physical units

Start with a blank canvas or reuse a template. Arrange shapes, text, images,
and video, then choose which properties stay fixed and which vary by condition.
For example, sweep a Gabor's contrast while holding its orientation, spatial
frequency, and authored mean luminance fixed.

- **Color and luminance.** Specify luminance in cd/m² and work in spaces such as
  CIE xyY, CIELAB, ICtCp, or JzAzBz.
- **Size and viewing distance.** Size an object relative to the canvas, in
  millimetres on the screen, or in degrees of visual angle. The app uses the
  display's calibrated physical scale and the observer's eye-to-screen
  distance to convert angular sizes to pixels. At a viewing distance of 60 cm,
  a centered target spanning 2° is about 21 mm wide.

## Design and repeat a trial sequence

In **Color in Context**, the two centers have identical authored CIELAB values.
The study changes the surrounds and their positions, with a brief neutral
adaptation field before each group. The researcher can inspect the generated
conditions, run order, and response steps in **Trial Storyboard**, then rehearse
the session in **Pilot**. A saved schedule keeps the generated order and seed
with the response record.

<!-- STUDY_AUTHORING -->

The same workflow can compare image or video treatments. Group originals by
scene, set clip trims where applicable, and generate pairs in both presentation
orders to check for a side or order preference.

<!-- MEDIA_COMPARISON -->

## From authored units to pixels

For procedural stimuli, Swift converts the authored color into the working
space and passes color and luminance separately to Metal, which combines them
during composition. The HDR presentation surface uses extended-linear Display
P3 and disables adaptive system tone mapping on that path. Available display
headroom can still limit the output. A rendered pixel value alone cannot
establish how much light left the screen.

## Check stimulus calibration before a study

Use a **Colorimetry Research CR-250 spectroradiometer** to check luminance and
color on supported targets. When luminance correction is available, the app
adjusts the renderer setting and measures again until the reading meets your
tolerance or the app reports why it stopped. The record shows three values for
the same target.

<dl class="hdr-measurement-flow">
  <div><dt>Requested</dt><dd>The luminance or color specified in the study.</dd></div>
  <div><dt>Applied</dt><dd>The renderer setting used after any adjustment.</dd></div>
  <div><dt>Measured</dt><dd>The meter reading and how it compares with the study tolerance.</dd></div>
</dl>

The app distinguishes pre-run measurements from readings taken during a trial.
Test/demo uses simulated readings to rehearse the workflow. Measuring a selected
region of an image or clip is planned. Studies with media can already use a
separate uniform measurement target.

## Review responses and export results

Return to a saved session to see the condition and alternatives behind a
response. Choose an analysis suited to the task, such as a psychometric fit
for forced-choice data or sensitivity estimates for yes/no detection. Export
trial and result tables to CSV and supported analyses to JSON. A completed
Formal run can also package its frozen design, responses, and applicable
measurements.

<!-- ANALYSIS -->

HDR Research App is in development for macOS 26 and later. Display timing and
physical measurement qualification are ongoing. The screenshots here are SDR
interface previews. See the [official project page](https://github.com/ferazambuja/hdr-research)
for the current task list, examples, and release status.
