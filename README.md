# Fernando Voltolini de Azambuja — portfolio site

Source for [ferazambuja.github.io](https://ferazambuja.github.io), a portfolio
of imaging engineering, color science, photography, and research-tool work.

[Building a camera test system](https://ferazambuja.github.io/camera-test-system/)
documents browser and scripted IMX708 capture, C++ exposure validation, and RAW
measurements. The self-contained case study and its homepage thumbnail live in
`site/camera-test-system/`.

[Capture Control](https://ferazambuja.github.io/camera-control/) presents the
Mac toolkit for camera testing and image-quality analysis, with standalone
capture on iPhone and iPad and optional Mac pairing. See the
[official project page](https://github.com/ferazambuja/capture-control-app) for
release information.

[HDR Research App](https://github.com/ferazambuja/hdr-research),
[HDR Video Tools](https://github.com/ferazambuja/hdr-video-tools), and
[Color Measurement for MATLAB](https://github.com/ferazambuja/colormeasure-matlab)
maintain their own project pages. The portfolio links to them for current
features and releases. The HDR Research and MATLAB lead images come from
those projects' public screenshot galleries.

The site presents technical studies from
[imaging-color-measurement](https://github.com/ferazambuja/imaging-color-measurement),
the interactive [CAM16 and Hellwig–Fairchild comparator](https://github.com/ferazambuja/cam16-hellwig-comparator),
the MATLAB [Color Atlas](https://github.com/ferazambuja/color-atlas),
and selected owner-authored photography from the public profile repository.

## Build locally

```sh
python3 -m venv .venv
./.venv/bin/pip install -r requirements.txt

git clone https://github.com/ferazambuja/imaging-color-measurement ../imaging-color-measurement
git clone https://github.com/ferazambuja/cam16-hellwig-comparator ../cam16-hellwig-comparator

./.venv/bin/python tools/build_site.py \
  --imaging ../imaging-color-measurement \
  --profile ../ferazambuja \
  --comparator ../cam16-hellwig-comparator \
  --output _site
./.venv/bin/python tools/test_site.py \
  --site _site \
  --imaging ../imaging-color-measurement \
  --profile ../ferazambuja \
  --comparator ../cam16-hellwig-comparator
```

Serve the result with `./.venv/bin/python tools/serve_site.py --site _site --port 8000` and open
<http://localhost:8000>.
