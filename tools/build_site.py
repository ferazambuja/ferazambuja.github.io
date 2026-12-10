#!/usr/bin/env python3
"""Build the account-level portfolio site from source Markdown.

Technical studies, reports and methods are rendered from their owning
repositories. Site-owned case studies and selected delivery assets live under
``site/``. Adding a technical study is a file drop in its content repository;
a standalone case study uses its own bounded delivery function.

Source excerpts are located in the tested sources by content marker and copied
verbatim, so a shown excerpt cannot drift from the code it represents. A
missing marker fails the build rather than emitting stale code.
"""

from __future__ import annotations

import argparse
import csv
import hashlib
import html
import json
import re
import shutil
import struct
import subprocess
import sys
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

import markdown
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import get_lexer_by_name

SITE_URL = "https://ferazambuja.github.io"
AUTHOR = "Fernando Voltolini de Azambuja"
COMPARATOR_REPO = "ferazambuja/cam16-hellwig-comparator"
COMPARATOR_URL = f"https://github.com/{COMPARATOR_REPO}"
HDR_ROUTE = "/hdr-platform/"
HDR_PROJECT_URL = "https://github.com/ferazambuja/hdr-research"
HDR_VIDEO_TOOLS_ROUTE = "/hdr-video-tools/"
HDR_VIDEO_PROJECT_URL = "https://github.com/ferazambuja/hdr-video-tools"
MATLAB_MEASUREMENT_URL = "https://github.com/ferazambuja/colormeasure-matlab"
MATLAB_MEASUREMENT_IMAGE = "assets/color-measurement-matlab/measurement-colorchecker.jpg"
CAMERA_CONTROL_ROUTE = "/camera-control/"
CAMERA_CONTROL_PROJECT_URL = "https://github.com/ferazambuja/capture-control-app"
CAMERA_CONTROL_STATISTICS_CSV = "still-life-channel-statistics.csv"
CAMERA_TEST_SYSTEM_ROUTE = "/camera-test-system/"
CAMERA_PIPELINE_ROUTE = "/camera-pipeline/"
ML_DENOISING_ROUTE = "/ml-denoising/"
CAMERA_CONTROL_FIGURES = {
    "MAC_PAIRED_LIVE_APP_SHOT": {
        "file": "mac-paired-live-view.jpg", "width": 2033, "height": 1440,
        "alt": "Capture Control on Mac showing a live color-chart view from the paired iPhone’s Main lens, with camera settings beside it.",
        "caption": "The Mac shows the paired iPhone’s automatic preview beside staged shutter speed, ISO, and Bayer RAW + HEIC settings for the next still.",
    },
    "REGIONS_APP_SHOT": {
        "file": "still-life-regions.jpg", "width": 2572, "height": 1716,
        "alt": "Capture Control showing selected regions on a generated still life with an orange, blue mug and a line across the black and ivory cards.",
        "caption": "Regions and a strip profile on a synthetic still life.",
    },
    "PROFILE_APP_SHOT": {
        "file": "still-life-profile.jpg", "width": 2572, "height": 1716,
        "alt": "The still-life card edge next to a red-channel line profile that rises sharply at the boundary, with source coordinates and values in a table.",
        "caption": "The red-channel profile steps from about 0.23 on the black card to 0.88 on the ivory card.",
    },
    "CAPTURE_SEQUENCE_APP_SHOT": {
        "file": "capture-sequences.webp", "width": 2704, "height": 1848,
        "alt": "Capture Sequences editor with a staged Bayer RAW and HEIC slanted-edge setup, lens choice, shutter speed, and ISO.",
        "caption": "A capture sequence stages a slanted-edge test with repeatable camera settings.",
    },
    "IPHONE_CAMERA_APP_SHOT": {
        "file": "iphone-camera-live.jpg", "width": 2868, "height": 1320,
        "alt": "Capture Control on iPhone in landscape, showing Main Lens, a live ColorChecker view, focus tools, and the shutter button.",
        "caption": "Standalone iPhone Camera with Main Lens, Live View, and focus tools.",
    },
    "DIFFERENCE_APP_SHOT": {
        "file": "compare-developments.jpg", "width": 1700, "height": 1095,
        "alt": "Signed luminance difference map with an orange-blue scale and per-channel statistics in Capture Control.",
        "caption": "Warm and cool colors show the direction of the luminance difference.",
    },
    "PHOTON_TRANSFER_APP_SHOT": {
        "file": "bayer-ptc.jpg", "width": 1500, "height": 967,
        "alt": "Bayer photon transfer curves showing measured variance, descriptive fits, and a per-site result table.",
        "caption": "Measured variance and descriptive fits for the four Bayer sites.",
    },
    "CHANNEL_REPORT_APP_SHOT": {
        "file": "still-life-report.webp", "width": 1148, "height": 1485,
        "alt": "Exported PDF page with native RGB histograms for ivory board and orange peel.",
        "caption": "The exported PDF shows native RGB histograms for two regions.",
    },
}
REFLECTIVE_ROUTE = "/reflective-color-display/"
COMPARATOR_ROUTE = "/imaging/cam16-hellwig-comparator/"
ATLAS_ROUTE = "/imaging/color-atlas/"
ATLAS_URL = "https://github.com/ferazambuja/color-atlas"
ATLAS_TITLE = "Color Atlas: Exploring Color Appearance"
ATLAS_PREVIEW = "/assets/color-atlas/02-cam16.png"
ATLAS_PREVIEW_ALT = (
    "Color Atlas showing a CAM16 constant-hue plane, with chroma increasing "
    "rightward and lightness increasing upward beside the viewing controls."
)
CALCULATOR_PREVIEW = "/assets/social/cam16-calculator.jpg"
CALCULATOR_PREVIEW_ALT = (
    "The calculator with stimulus and adopted-white inputs beside a results "
    "table of CAM16 and 2022-proposal appearance correlates."
)
COMPARATOR_LEGACY_ROUTE = "/imaging/methods/cam16-hellwig-comparator/"

# Inline and render-blocking on purpose. A stored theme has to be on the root
# element before the first paint, so a reader who chose dark is never shown a
# white page first. Deferring this to theme.js would move the work after paint
# and reintroduce exactly that flash.
THEME_BOOTSTRAP = (
    "<script>(function(){try{var t=localStorage.getItem(\"theme\");"
    'if(t==="dark"||t==="light")'
    'document.documentElement.setAttribute("data-theme",t)}catch(e){}})();</script>'
)


# --------------------------------------------------------------------------
# Project registry. One entry per technical area the site publishes.
# --------------------------------------------------------------------------


@dataclass(frozen=True)
class Section:
    key: str
    title: str
    blurb: str


@dataclass(frozen=True)
class Project:
    key: str
    title: str
    tagline: str
    repo: str
    sections: tuple[Section, ...]
    excerpts: dict[str, "Excerpt"] = field(default_factory=dict)
    method_excerpt: dict[str, str] = field(default_factory=dict)
    landing_excerpts: tuple[str, ...] = ()
    nav_titles: dict[str, str] = field(default_factory=dict)
    landing_figures: tuple[tuple[str, str, str, str], ...] = ()
    # Preview shown when this landing page is shared. A raster, because link
    # unfurlers do not render SVG, which is what every generated figure here
    # is -- so this is a photograph of the measurement rather than a chart.
    social_image: str = ""
    social_image_alt: str = ""

    @property
    def repo_url(self) -> str:
        return f"https://github.com/{self.repo}"


@dataclass(frozen=True)
class Excerpt:
    """A verbatim range of a tested C++ source, located by content marker."""

    source: str
    start_contains: str
    end_contains: str
    caption: str
    # Slug of the study whose published result this code produces. An excerpt
    # with no destination is a code sample; with one, it has practical context.
    study: str = ""
    after_heading: str = ""
    language: str = "cpp"
    start_offset: int = 0
    include_end: bool = True
    balance_braces: bool = False


@dataclass(frozen=True)
class HomeSelection:
    slug: str
    figure: str
    alt: str
    summary: str


@dataclass(frozen=True)
class HdrFigure:
    """One native-resolution screenshot and its caption."""

    filename: str
    width: int
    height: int
    alt: str
    caption: str

    @property
    def display(self) -> str:
        return f"/assets/hdr/{self.filename}"


@dataclass(frozen=True)
class ProfileAsset:
    source: str
    filename: str
    alt: str
    caption: str
    css_class: str


HOME_SELECTIONS = (
    HomeSelection(
        "sfr-aperture-and-field",
        "sfr-aperture-field.svg",
        "Line chart comparing Nikon D800 and D810 MTF50 across aperture, with center-to-corner margin bars.",
        "Across 299 accepted regions, a center-only score missed important field behavior in the D800 series.",
    ),
    HomeSelection(
        "gamut-mapping",
        "gamut-mapping.svg",
        "CIELAB color plane showing Display-P3 colors mapped toward sRGB, beside method-comparison plots.",
        "Local MINDE lowered mean CIEDE2000 to 2.323, but no method won across average error, worst case, and hue behavior.",
    ),
    HomeSelection(
        "spectral-sensitivity-and-color-fidelity",
        "spectral-color-fidelity.svg",
        "Dot plot comparing ISO-style color-fidelity scores for five cameras across three chart sets.",
        "Measured spectral sensitivities predicted four cameras' paired chart captures to 9.5–13.8% RMS per channel; the fifth lacked a paired capture.",
    ),
)


HDR_HERO = HdrFigure(
    "template-editor-pattern-gallery.jpg",
    3428,
    1980,
    "Dark Template Editor with the Add objects palette, a canvas of six "
    "patterns and shapes, and the color and layout inspector for a Gabor.",
    "The Template Editor combines drawn stimuli, patterns, text and media "
    "in a reusable layout.",
)


HDR_FIGURES = {
    "STUDY_AUTHORING": HdrFigure(
        "study-authoring.png",
        3456,
        2000,
        "Dark Study Authoring window. The sequence alternates neutral "
        "adaptation cards and comparison groups. The selected preview shows "
        "gray centers in teal and pink surrounds.",
        "Color in Context uses one reusable layout for four comparisons "
        "across two groups, each preceded by a neutral field.",
    ),
    "MEDIA_COMPARISON": HdrFigure(
        "media-comparison.png",
        3456,
        2000,
        "Dark Study Authoring window showing two grayscale ramps side by "
        "side above a gallery of six generated conditions.",
        "Three synthetic ramp images produce six ordered comparisons in "
        "the gallery.",
    ),
    "ANALYSIS": HdrFigure(
        "psychometric-fit-simulated.png",
        1360,
        1856,
        "Dark saved-results sheet showing a logistic response curve, "
        "a 95% threshold interval, and CSV and JSON export controls.",
        "A demonstration fit from 11,600 simulated responses estimates the "
        "75%-correct threshold at 48.03 cd/m² (95% interval 47.27–48.77 cd/m²).",
    ),
}


PROFILE_ASSETS = {
    "PIPELINE_ART": ProfileAsset(
        "assets/portfolio/imaging-systems/digital-camera-pipeline-composite.jpg",
        "digital-camera-pipeline-composite.jpg",
        "Composite portrait of a cellist layered with saturated color blocks, vertical scan lines, and enlarged hands on a string instrument.",
        "Original photograph and digital composite by Fernando",
        "profile-art profile-art-hero",
    ),
    "SPECTRAL_ART": ProfileAsset(
        "assets/portfolio/imaging-systems/spectral-resolution-composite.jpg",
        "spectral-resolution-composite.jpg",
        "Multiple-exposure cellist portrait over vertical bands shifting from blue and magenta through red, yellow, and green.",
        "Original photograph and digital composite by Fernando",
        "profile-art profile-art-wide",
    ),
    "SPATIAL_ART": ProfileAsset(
        "assets/portfolio/imaging-systems/spatial-resolution-cellist.jpg",
        "spatial-resolution-cellist.jpg",
        "Black-and-white portrait of a cellist leaning into the instrument against a plain dark background.",
        "Original monochrome photograph by Fernando",
        "profile-art profile-art-portrait",
    ),
}


IMAGING = Project(
    key="imaging",
    title="Imaging and color measurement",
    tagline=(
        "Camera image quality, spectral measurement and color-model calculations, "
        "using retained captures, instrument data and controlled synthetic inputs."
    ),
    repo="ferazambuja/imaging-color-measurement",
    sections=(
        Section(
            "studies",
            "Studies",
            "Investigations of camera and instrument measurements, alongside "
            "controlled software experiments with color models.",
        ),
        Section(
            "reports",
            "Reports",
            "Measurement and calculation results with their inputs, conditions, "
            "intermediate values and figures.",
        ),
        Section(
            "methods",
            "Methods",
            "Formulas, data flow, and the implementation that computes them.",
        ),
    ),
    excerpts={
        "sfr": Excerpt(
            source="code/src/sfr.cpp",
            start_contains="  std::vector<double> lsf;",
            end_contains="  if (result.mtf_frequency_cy_per_px.empty() ||",
            include_end=False,
            study="sfr-aperture-and-field",
            after_heading="The result",
            caption=(
                "Differentiating the oversampled edge into a line-spread "
                "function, then transforming it. This runs on sensor-linear "
                "green from the black-subtracted mosaic; a demosaic or gamma "
                "step here would be measured as part of the lens."
            ),
        ),
        "ccm": Excerpt(
            source="code/src/colorimetry.cpp",
            study="colorchecker-ccm",
            after_heading="The result the design was built to catch",
            start_contains="CcmFit fit_matrix_only(",
            end_contains="}",
            balance_braces=True,
            caption=(
                "The least-squares matrix fit, kept deliberately separate from "
                "evaluation so a fit can never be scored on the patches that "
                "produced it."
            ),
        ),
        "gamut": Excerpt(
            source="code/src/gamut_mapping.cpp",
            study="gamut-mapping",
            after_heading="What changed",
            start_contains=(
                "      channel_surface_crossings(lightness, hue_radians, space, options);"
            ),
            end_contains="            refinement_iterations, converged};",
            start_offset=-1,
            caption=(
                "Locating the first exit from the RGB gamut along the chosen "
                "color-coordinate path, then refining the boundary. The choice "
                "of coordinates affects the mapping's color displacement."
            ),
        ),
        "closure": Excerpt(
            source="code/src/spectral_closure.cpp",
            study="spectral-sensitivity-and-color-fidelity",
            after_heading="Results",
            start_contains=(
                "  // Per-patch raw prediction and the global-scale least-squares fit."
            ),
            end_contains="  SpectralClosureChannel* chans[3]",
            include_end=False,
            caption=(
                "One global exposure scale across every patch and channel. "
                "Fitting per patch would hide exactly the disagreement the "
                "closure test exists to expose."
            ),
        ),
        "cam16": Excerpt(
            source="code/src/cam16_equation_audit.cpp",
            study="color-model-equation-audit",
            after_heading="Results",
            start_contains="double cam16_relative_chroma_fixed_adapted_response(",
            end_contains="}",
            balance_braces=True,
            caption=(
                "The coupled CAM16 response combines the background, chroma, "
                "and lightness terms. Its range crosses the isolated 2.595× "
                "factor, so that factor is neither a bound nor the complete "
                "model response."
            ),
        ),
        "flat": Excerpt(
            source="code/src/shading.cpp",
            study="cfa-flat-field-response",
            after_heading="What the accepted frames show",
            start_contains="std::optional<ShadingGeometry> make_shading_geometry(",
            end_contains="}",
            balance_braces=True,
            caption=(
                "The geometry contract behind the equal-radius comparison. "
                "It accepts only even, CFA-balanced rectangles and refuses a "
                "layout that would break the symmetry requirement."
            ),
        ),
        "spectral_compare": Excerpt(
            source="code/src/spectral_compare.cpp",
            study="spectral-measurement-crosscheck",
            after_heading="What the spectra establish",
            start_contains="std::vector<SpectralComparisonBand> comparison_bands(",
            end_contains="}",
            balance_braces=True,
            caption=(
                "The residual is kept signed while each wavelength receives "
                "a normalized share of the squared error. That separation "
                "locates the two dominant bands without assigning them a cause."
            ),
        ),
        "spectro_group": Excerpt(
            source="code/src/spectro_analysis.cpp",
            study="spectroradiometer-recovery",
            after_heading="The result",
            start_contains="SpectroGroupAnalysis analyze_spectro_group(",
            end_contains="}",
            balance_braces=True,
            caption=(
                "Repeated readings are reduced along three separate axes: "
                "integrated level, normalized spectral shape, and recorded "
                "chromaticity. A level shift therefore cannot masquerade as "
                "a shape change."
            ),
        ),
    },
    method_excerpt={
        "cam16-equation-audit": "cam16",
        "slanted-edge-sfr": "sfr",
        "color-correction-matrix": "ccm",
        "flat-field-response": "flat",
        "gamut-mapping": "gamut",
        "spectral-comparison": "spectral_compare",
        "spectral-fidelity": "closure",
        "spectral-group-analysis": "spectro_group",
    },
    # One representative listing. The implementations themselves live on the
    # studies whose results they produce; the landing indexes all eight rather
    # than reprinting two of them.
    landing_excerpts=("sfr",),
    # Navigation labels. Study titles are questions, which make poor sidebar
    # entries; report and method titles are often too long. Anything absent
    # here falls back to the document's own H1, never to a prettified slug.
    nav_titles={
        "studies/cfa-flat-field-response": "CFA flat-field response",
        "studies/color-model-equation-audit": "CAM16 background coupling",
        "studies/colorchecker-ccm": "ColorChecker CCM validation",
        "studies/gamut-mapping": "Display-P3 to sRGB mapping",
        "studies/sfr-aperture-and-field": "SFR across aperture and field",
        "studies/spectral-measurement-crosscheck": "Spectral cross-check",
        "studies/spectral-sensitivity-and-color-fidelity": (
            "Spectral sensitivity and fidelity"
        ),
        "studies/spectroradiometer-recovery": "Spectroradiometer recovery",
        "reports/cam16-equation-audit": "CAM16 equation results",
        "reports/ccm-fit": "CCM fit and evaluation",
        "reports/flat-field-response": "CFA flat-field response",
        "reports/gamut-mapping": "Gamut-mapping comparison",
        "reports/patch-extraction": "Patch extraction",
        "reports/reference-provenance": "Reference provenance",
        "reports/sfr-mtf": "Slanted-edge SFR",
        "reports/spectral-measurement-crosscheck": "Spectral cross-check",
        "reports/spectral-sensitivity": "Spectral sensitivity",
        "reports/spectroradiometer-recovery": "Spectroradiometer recovery",
        "methods/cam16-equation-audit": "CAM16 equation calculation",
        "methods/color-correction-matrix": "Color-correction matrix",
        "methods/flat-field-response": "Flat-field response",
        "methods/gamut-mapping": "Gamut mapping",
        "methods/slanted-edge-sfr": "Slanted-edge SFR",
        "methods/spectral-comparison": "Spectral comparison",
        "methods/spectral-fidelity": "Spectral fidelity",
        "methods/spectral-group-analysis": "Spectral group analysis",
    },
    # Figures shown at full reading width on the landing page. Thumbnails of
    # dense multi-panel plots are decoration at card size, not useful previews.
    # The home page shows three selected findings. This page adds two other
    # figures at reading width rather than repeating that selection.
    social_image="/assets/figures/context/colorchecker-sg-patch-grid.jpg",
    social_image_alt=(
        "Grid of matte color patches on a dark ground from a ColorChecker "
        "Digital SG chart, including neutral ramps, skin-tone rows, and "
        "saturated primaries."
    ),
    landing_figures=(
        (
            "ccm-validation.svg",
            "colorchecker-ccm",
            "Per-patch color-difference chart comparing training and held-out "
            "error for the fitted matrix, beside a patch-selection comparison.",
            "Training against held-out error for the fitted matrix, and the "
            "patch-selection comparison that explains the better-looking "
            "headline.",
        ),
        (
            "spectroradiometer-group-variation.svg",
            "spectroradiometer-recovery",
            "Bar chart of level variation per measurement group beside a "
            "scatter of level against chromaticity separation.",
            "Level, spectral shape, and chromaticity variation across 37 "
            "repeated groups, kept on separate axes because their maxima fall "
            "on different groups.",
        ),
    ),
)

PROJECTS: tuple[Project, ...] = (IMAGING,)


# --------------------------------------------------------------------------
# Excerpt extraction
# --------------------------------------------------------------------------


def _find_line(lines: list[str], needle: str, begin: int = 0) -> int:
    for index in range(begin, len(lines)):
        if needle in lines[index]:
            return index
    raise SystemExit(f"excerpt marker not found: {needle!r}")


def _closing_brace(lines: list[str], start: int) -> int:
    depth = 0
    opened = False
    for index in range(start, len(lines)):
        depth += lines[index].count("{")
        if "{" in lines[index]:
            opened = True
        depth -= lines[index].count("}")
        if opened and depth == 0:
            return index
    raise SystemExit(f"unbalanced braces from line {start + 1}")


def extract_excerpt(
    content_root: Path,
    project: Project,
    name: str,
    study_index: dict[str, dict] | None = None,
) -> dict:
    spec = project.excerpts[name]
    lines = (content_root / spec.source).read_text(encoding="utf-8").splitlines()
    start = _find_line(lines, spec.start_contains) + spec.start_offset
    if start < 0:
        raise SystemExit(f"excerpt {name!r} starts before its source file")
    if spec.balance_braces:
        end = _closing_brace(lines, start)
    else:
        marker = _find_line(lines, spec.end_contains, start)
        end = marker if spec.include_end else marker - 1
    if end < start:
        raise SystemExit(f"excerpt {name!r} has an empty range")
    used_in = None
    if spec.study:
        if study_index is None or spec.study not in study_index:
            raise SystemExit(
                f"excerpt {name!r} names an unknown study: {spec.study!r}"
            )
        used_in = study_index[spec.study]
    return {
        "used_in": used_in,
        "code": "\n".join(lines[start : end + 1]),
        "source": spec.source,
        "first": start + 1,
        "last": end + 1,
        "caption": spec.caption,
        "language": spec.language,
        "url": f"{project.repo_url}/blob/main/{spec.source}#L{start + 1}-L{end + 1}",
    }


# --------------------------------------------------------------------------
# Markdown rendering and link rewriting
# --------------------------------------------------------------------------

MD_EXTENSIONS = ["extra", "codehilite", "sane_lists", "smarty", "toc"]
MD_CONFIG = {
    "codehilite": {"guess_lang": False, "css_class": "highlight"},
    "toc": {"permalink": False},
}

_ATTR = re.compile(r'(?P<attr>\bhref|\bsrc)="(?P<value>[^"]*)"')
_SECTION_KEYS = {"studies", "reports", "methods"}


def rewrite_target(raw: str, *, doc_dir: PurePosixPath, project: Project) -> str:
    """Map one repository-relative link onto a site route or a GitHub URL.

    Unknown shapes raise. A silent pass-through would ship a dead link, and a
    dead link on the page a resume points at costs more than a failed build.
    """

    if raw.startswith(("http://", "https://", "mailto:", "#", "/")):
        return raw
    path_part, sep, fragment = raw.partition("#")
    fragment = f"{sep}{fragment}" if sep else ""
    if not path_part:
        return raw

    trailing = path_part.endswith("/")
    resolved = PurePosixPath(*(doc_dir / path_part).parts)
    parts: list[str] = []
    for part in resolved.parts:
        if part == "..":
            if parts:
                parts.pop()
        elif part != ".":
            parts.append(part)
    target = "/".join(parts)

    if target.startswith("figures/"):
        return f"/assets/{target}{fragment}"

    head = parts[0] if parts else ""
    if head in _SECTION_KEYS and target.endswith(".md"):
        slug = parts[-1][: -len(".md")]
        # GitHub preserves the gap left by punctuation as repeated hyphens in
        # heading fragments; Python-Markdown collapses that gap. Normalize only
        # links that become local HTML routes. The verifier checks the resolved
        # heading, so a broader mismatch still fails closed.
        site_fragment = re.sub(r"-{2,}", "-", fragment)
        if slug == "README":
            return f"/{project.key}/{head}/{site_fragment}"
        return f"/{project.key}/{head}/{slug}/{site_fragment}"

    kind = "tree" if trailing else "blob"
    return f"{project.repo_url}/{kind}/main/{target}{fragment}"


_WHOLE_PARAGRAPH_EM = re.compile(r"<p><em>(.*?)</em></p>", re.S)


# Place the calculator after the result and method details, where a reader can
# move from the fixed equation sweep to their own XYZ values.
CALCULATOR_POINTERS = {
    ("studies", "color-model-equation-audit"): (
        "scope-of-the-result",
        "Try the complete forward models.",
    ),
    ("reports", "cam16-equation-audit"): (
        "scope-of-the-result",
        "Try the complete forward models.",
    ),
    ("methods", "cam16-equation-audit"): (
        "numerical-checks",
        "Move from equation terms to a full XYZ calculation.",
    ),
}


def calculator_pointer(lead: str) -> str:
    return (
        f'<aside class="related-tool"><strong>{lead}</strong> '
        f'<a href="{COMPARATOR_ROUTE}">Compare CAM16 and Hellwig\u2013Fairchild '
        "with your own XYZ values and viewing conditions</a>. "
        f'<a href="{ATLAS_ROUTE}">Explore the inverse calculation across a color '
        "plane in Color Atlas</a>.</aside>"
    )


def place_calculator_pointer(
    rendered: str, anchor: str, lead: str, where: str
) -> str:
    """Insert the pointer before a named heading, or fail loudly.

    Appending to the end needs no anchor and never breaks, which is exactly
    why it went unnoticed there. Anchoring means a renamed heading stops the
    build instead of silently sliding the pointer back to the bottom.
    """

    marker = f'<h2 id="{anchor}"'
    index = rendered.find(marker)
    if index < 0:
        raise SystemExit(
            f"calculator pointer for {where} has no heading {anchor!r}; "
            "the document's headings changed"
        )
    return rendered[:index] + calculator_pointer(lead) + rendered[index:]


def render_markdown(text: str, *, doc_dir: PurePosixPath, project: Project) -> str:
    converter = markdown.Markdown(
        extensions=MD_EXTENSIONS, extension_configs=MD_CONFIG
    )
    body = converter.convert(text)

    def replace(match: re.Match[str]) -> str:
        value = html.unescape(match.group("value"))
        new = rewrite_target(value, doc_dir=doc_dir, project=project)
        return f'{match.group("attr")}="{html.escape(new, quote=True)}"'

    body = _ATTR.sub(replace, body)
    # A whole-paragraph italic is a caption and is set as one. Marking it here
    # rather than in CSS is the difference that matters: ":only-child" ignores
    # text nodes, so "Material marked <em>Training</em> is excluded" also
    # matched, and a mid-sentence emphasis became a block that broke the
    # sentence across three lines.
    return _WHOLE_PARAGRAPH_EM.sub(r'<p class="caption"><em>\1</em></p>', body)


def strip_front_links(text: str) -> tuple[str, str]:
    """Split a document's title from its body.

    Study pages open with an H1 and, in some files, a navigation line of links
    to the report and method. The site puts both in furniture, so they are
    lifted out of the prose rather than rendered twice.
    """

    lines = text.splitlines()
    title = ""
    start = 0
    for index, line in enumerate(lines):
        if line.startswith("# "):
            title = line[2:].strip()
            start = index + 1
            break
    rest = lines[start:]
    while rest and not rest[0].strip():
        rest.pop(0)
    # Drop a leading link-only paragraph (the in-repo breadcrumb).
    block: list[str] = []
    cursor = 0
    while cursor < len(rest) and rest[cursor].strip():
        block.append(rest[cursor])
        cursor += 1
    joined = " ".join(block)
    if block and re.fullmatch(r"(?:\[[^\]]+\]\([^)]+\)|\s|·|\|)+", joined):
        rest = rest[cursor:]
        while rest and not rest[0].strip():
            rest.pop(0)
    return title, "\n".join(rest)


_MARKDOWN_LINK = re.compile(r"(?<!!)\[([^\]]+)\]\(([^)]+)\)")
_RESOURCE_KINDS = (
    ("../reports/", "Report"),
    ("../methods/", "Method"),
    ("../data/", "Data"),
    ("../code/", "Source"),
)


def split_study_intro(text: str) -> tuple[str, str]:
    """Keep the result-bearing lead separate from the long study body."""

    match = re.search(r"(?m)^##\s+", text)
    if match is None:
        raise SystemExit("study has no section after its opening result")
    return text[: match.start()].rstrip(), text[match.start() :].lstrip()


def split_after_heading(text: str, heading: str) -> tuple[str, str]:
    """Split after one complete H2 section chosen for code placement."""

    selected = re.search(
        rf"(?m)^##\s+{re.escape(heading)}\s*$",
        text,
    )
    if selected is None:
        raise SystemExit(f"study implementation heading disappeared: {heading!r}")
    following = re.search(r"(?m)^##\s+", text[selected.end() :])
    if following is None:
        return text.rstrip(), ""
    split = selected.end() + following.start()
    return text[:split].rstrip(), text[split:].lstrip()


def study_resource_bar(text: str, project: Project) -> str:
    """Lift the useful routes out of a study before the reader has to hunt."""

    found: list[tuple[str, str, str]] = []
    seen: set[tuple[str, str]] = set()
    kept_by_kind: dict[str, int] = {}
    for label, target in _MARKDOWN_LINK.findall(text):
        for prefix, kind in _RESOURCE_KINDS:
            if not target.startswith(prefix):
                continue
            # Keep every report because some studies have distinct extraction,
            # fit, and reference records. One method, data entry, and source
            # are enough for the early navigation bar; the full study retains
            # every source link later in the page.
            if kind != "Report" and kept_by_kind.get(kind, 0) >= 1:
                break
            route = rewrite_target(
                target, doc_dir=PurePosixPath("studies"), project=project
            )
            key = (kind, route)
            if key not in seen:
                found.append((kind, re.sub(r"[`*_]", "", label), route))
                seen.add(key)
                kept_by_kind[kind] = kept_by_kind.get(kind, 0) + 1
            break

    kinds = {kind for kind, _, _ in found}
    if "Method" not in kinds or "Source" not in kinds:
        raise SystemExit("study resource bar requires a method and source link")

    items = "".join(
        '<li><span class="resource-kind">'
        f"{html.escape(kind)}</span> "
        f'<a href="{html.escape(route, quote=True)}">{html.escape(label)}</a></li>'
        for kind, label, route in found
    )
    return (
        '<nav class="study-resources" aria-label="Study resources and implementation">'
        "<strong>Study resources</strong>"
        f"<ul>{items}</ul></nav>"
    )


# --------------------------------------------------------------------------
# Study card parsing (the imaging landing page)
# --------------------------------------------------------------------------


@dataclass
class Card:
    group: str
    title: str
    slug: str
    blurb: str = ""
    result: str = ""
    figure: str = ""
    links: str = ""


def parse_cards(readme: str) -> list[Card]:
    """Read the curated study index into structured cards.

    The prose stays in the content repository. Nothing here is a second copy;
    if a summary changes there, the landing page changes with it.
    """

    cards: list[Card] = []
    group = ""
    current: Card | None = None
    buffer: list[str] = []

    def flush() -> None:
        if current is None:
            return
        text = "\n".join(buffer).strip()
        if not text:
            return
        if text.startswith("!["):
            if not current.figure:
                match = re.search(r"\((\.\./figures/[^)]+)\)", text)
                if match:
                    current.figure = match.group(1)
        elif re.match(r"^\[(Study|study)\]", text):
            current.links = text
        elif text.startswith("*") and text.endswith("*"):
            pass  # figure caption; the landing page uses its own
        elif not current.blurb:
            current.blurb = text
        elif not current.result:
            current.result = text

    for line in readme.splitlines():
        if line.startswith("## "):
            flush()
            buffer = []
            group = line[3:].strip()
            continue
        if line.startswith("### "):
            flush()
            buffer = []
            match = re.match(r"###\s+\[(?P<title>.+?)\]\((?P<href>[^)]+)\)", line)
            if not match:
                raise SystemExit(f"unparsable study heading: {line!r}")
            current = Card(
                group=group,
                title=match.group("title"),
                slug=match.group("href").removesuffix(".md"),
            )
            cards.append(current)
            continue
        if not line.strip():
            flush()
            buffer = []
            continue
        buffer.append(line)
    flush()
    if not cards:
        raise SystemExit("no studies parsed from the index")
    return cards


# --------------------------------------------------------------------------
# HTML shell
# --------------------------------------------------------------------------


PORTFOLIO_CHROME = '<link rel="stylesheet" href="/assets/portfolio-chrome.css">'


def topbar(canonical: str, nav_active: str, sidebar: bool = False) -> str:
    nav_items = [
        ("/", "Home", "home"),
        (CAMERA_TEST_SYSTEM_ROUTE, "Camera test system", "camera-test-system"),
        (CAMERA_CONTROL_ROUTE, "Capture Control", "camera-control"),
        (f"/{IMAGING.key}/", "Imaging studies", "imaging"),
        (HDR_ROUTE, "HDR Research", "hdr"),
        (HDR_VIDEO_TOOLS_ROUTE, "HDR Video Tools", "hdr-video-tools"),
        (REFLECTIVE_ROUTE, "Reflective display", "reflective"),
    ]
    nav_links = []
    for href, label, key in nav_items:
        active = key == nav_active
        current = (
            ' aria-current="page"'
            if href == canonical and not sidebar
            else (' aria-current="location"' if active else "")
        )
        nav_links.append(
            f'<a href="{href}"{" class=\"active\"" if active else ""}'
            f"{current}>{label}</a>"
        )
    nav = "".join(nav_links)
    return (
        '<header class="topbar"><div class="topbar-inner">'
        f'<a class="wordmark" href="/">{AUTHOR}</a>'
        f'<nav class="topnav" aria-label="Portfolio">{nav}</nav>'
        '</div></header>'
    )


def standalone_page(source: Path, canonical: str, nav_active: str) -> str:
    text = source.read_text(encoding="utf-8")
    text = text.replace("<!-- PORTFOLIO_TOPBAR -->", topbar(canonical, nav_active), 1)
    return text.replace("</head>", f"{PORTFOLIO_CHROME}\n{THEME_BOOTSTRAP}\n</head>", 1)


def project_actions(
    *shortcuts: tuple[str, str], project_url: str = "", section_id: str = ""
) -> str:
    links = []
    if project_url:
        links.append(
            f'<a class="tool-button" href="{html.escape(project_url, quote=True)}">Official project page</a>'
        )
    for label, fragment in shortcuts:
        links.append(f'<a href="{html.escape(fragment, quote=True)}">{html.escape(label)} ↓</a>')
    anchor = f' id="{html.escape(section_id, quote=True)}"' if section_id else ""
    return f'<p class="tool-actions"{anchor}>{"".join(links)}</p>'


def image_processing_links() -> str:
    return (
        '<nav class="image-processing-links" aria-labelledby="image-processing-label">'
        '<span id="image-processing-label">Image processing studies</span>'
        '<ul>'
        f'<li><a href="{CAMERA_PIPELINE_ROUTE}">RAW burst fusion</a></li>'
        f'<li><a href="{ML_DENOISING_ROUTE}">Denoising and edge detail</a></li>'
        '</ul></nav>'
    )


def page(
    *,
    title: str,
    description: str,
    body: str,
    canonical: str,
    nav_active: str = "",
    sidebar: str = "",
    depth_class: str = "",
    social_image: str = "",
    social_image_alt: str = "",
) -> str:
    layout = "layout-with-sidebar" if sidebar else "layout-plain"
    aside = f'<aside class="sidebar">{sidebar}</aside>' if sidebar else ""
    social_meta = ""
    twitter_card = "summary"
    if social_image:
        if not social_image_alt.strip():
            raise ValueError("a social preview image needs descriptive alt text")
        image_url = f"{SITE_URL}{social_image}"
        image_alt = html.escape(social_image_alt, quote=True)
        social_meta = (
            f'<meta property="og:image" content="{image_url}">\n'
            f'<meta property="og:image:alt" content="{image_alt}">\n'
            f'<meta name="twitter:image" content="{image_url}">\n'
            f'<meta name="twitter:image:alt" content="{image_alt}">\n'
        )
        twitter_card = "summary_large_image"
    elif social_image_alt:
        raise ValueError("social preview alt text has no image")
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{html.escape(title)}</title>
<meta name="description" content="{html.escape(description)}">
<link rel="canonical" href="{SITE_URL}{canonical}">
<meta property="og:type" content="website">
<meta property="og:title" content="{html.escape(title)}">
<meta property="og:description" content="{html.escape(description)}">
<meta property="og:url" content="{SITE_URL}{canonical}">
{social_meta}<meta name="twitter:card" content="{twitter_card}">
{PORTFOLIO_CHROME}
<link rel="stylesheet" href="/assets/site.css">
<link rel="stylesheet" href="/assets/highlight.css">
<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">
{THEME_BOOTSTRAP}
<script src="/assets/theme.js" defer></script>
</head>
<body class="{depth_class}">
<a class="skip" href="#main">Skip to content</a>
{topbar(canonical, nav_active, bool(sidebar))}
<div class="{layout}">
{aside}
<main id="main">
{body}
</main>
</div>
<footer class="sitefoot">
  <p>{AUTHOR} · <a href="https://github.com/ferazambuja">GitHub</a> · <a href="https://www.linkedin.com/in/fernando-voltolini-de-azambuja">LinkedIn</a></p>
</footer>
</body>
</html>
"""


def redirect_page(*, title: str, target: str, canonical: str) -> str:
    """Keep a retired public URL useful without adding another content page."""

    body = (
        f"<h1>{html.escape(title)}</h1>"
        '<p class="lede">This page moved.</p>'
        f'<p><a href="{target}">Open the current calculator</a>.</p>'
    )
    rendered = page(
        title=f"{title} · {AUTHOR}",
        description="Redirect to the current CAM16 and Hellwig comparison.",
        body=body,
        canonical=canonical,
        nav_active="imaging",
        depth_class="redirect",
    )
    redirect_meta = (
        '<meta name="robots" content="noindex,follow">\n'
        f'<meta http-equiv="refresh" content="0; url={target}">\n'
        f'<script>location.replace("{target}");</script>\n'
    )
    return rendered.replace("</head>", f"{redirect_meta}</head>")


def sidebar_html(project: Project, docs: dict, active: str) -> str:
    blocks = [f'<p class="side-title">{html.escape(project.title)}</p>']
    overview_active = f"/{project.key}/" == active
    overview_class = ' class="active"' if overview_active else ""
    overview_current = ' aria-current="page"' if overview_active else ""
    blocks.append(
        f'<p class="side-overview"><a href="/{project.key}/"{overview_class}'
        f"{overview_current}>Overview</a></p>"
    )
    for section in project.sections:
        entries = docs[section.key]
        items = []
        for entry in entries:
            route = entry["route"]
            is_active = route == active
            cls = ' class="active"' if is_active else ""
            current = ' aria-current="page"' if is_active else ""
            items.append(
                f'<li><a href="{route}"{cls}{current}>'
                f'{html.escape(entry["nav_title"])}</a></li>'
            )
        section_route = f"/{project.key}/{section.key}/"
        index_active = section_route == active
        index_cls = ' class="active"' if index_active else ""
        index_current = ' aria-current="page"' if index_active else ""
        heading = (
            f'<a href="{section_route}"{index_cls}{index_current}>'
            f"{html.escape(section.title)}</a>"
        )
        if section.key == "studies":
            blocks.append(
                f'<p class="side-group">{heading}</p><ul>{"".join(items)}</ul>'
            )
        else:
            section_active = active.startswith(section_route)
            opened = " open" if section_active else ""
            blocks.append(
                f'<details class="side-details"{opened}>'
                f"<summary>{html.escape(section.title)}</summary>"
                f'<p class="side-index">{heading}</p><ul>{"".join(items)}</ul>'
                "</details>"
            )

    # The calculator is the one thing in this sidebar a reader can operate
    # rather than read, and it was sitting below a rule in the same style as
    # a repository link -- a list of documents with a tool filed among them.
    # It gets its own affordance and leaves the secondary list to references.
    on_calculator = active == COMPARATOR_ROUTE
    on_atlas = active == ATLAS_ROUTE
    blocks.append(
        '<p class="side-tool">'
        f'<a href="{COMPARATOR_ROUTE}"'
        f'{" class=\"active\"" if on_calculator else ""}'
        f'{" aria-current=\"page\"" if on_calculator else ""}>'
        "Open the CAM16 calculator</a></p>"
        '<p class="side-tool">'
        f'<a href="{ATLAS_ROUTE}"'
        f'{" class=\"active\"" if on_atlas else ""}'
        f'{" aria-current=\"page\"" if on_atlas else ""}>'
        "Explore Color Atlas</a></p>"
        '<div class="side-secondary">'
        f'<a href="{project.repo_url}">Technical repository</a>'
        "</div>"
    )
    return "".join(blocks)


# --------------------------------------------------------------------------
# Build
# --------------------------------------------------------------------------


def nav_title(project: Project, section: str, slug: str, title: str) -> str:
    """Sidebar label for one document.

    A curated label wins; otherwise the document's own title is used verbatim.
    A prettified slug is never produced -- "Sfr mtf" next to a real title reads
    as a build artifact, which is exactly what it is.
    """

    return project.nav_titles.get(f"{section}/{slug}", title)


def write(path: Path, text: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def build_reflective_color(site_dir: Path, output: Path) -> int:
    """Deliver only the reviewed case-study pages and assets in its snapshot."""
    source = site_dir / "reflective-color"
    files = json.loads((source / "snapshot.json").read_text())["files"]
    for name, record in files.items():
        path = source / name
        if not path.resolve().is_relative_to(source.resolve()):
            raise ValueError("snapshot path escapes the selected project")
        if hashlib.sha256(path.read_bytes()).hexdigest() != record["sha256"]:
            raise ValueError(f"selected project file changed: {name}")
    pages_written = 0
    for name in files:
        target = output / REFLECTIVE_ROUTE.strip("/") / name
        target.parent.mkdir(parents=True, exist_ok=True)
        if name.endswith(".html"):
            text = (source / name).read_text()
            stylesheet = f'{REFLECTIVE_ROUTE}story.css'
            if f'href="{stylesheet}"' in text:
                text = text.replace(
                    f'href="{stylesheet}"',
                    f'href="{stylesheet}?v={files["story.css"]["sha256"][:12]}"',
                )
            route = REFLECTIVE_ROUTE + name.removesuffix("index.html")
            # The delivery owns URL metadata. A selected source may have been
            # previewed elsewhere; never carry its old canonical into this site.
            text = re.sub(r'<link\b(?=[^>]*\brel=[\"\']canonical[\"\'])[^>]*>\s*', "", text, flags=re.I)
            text = re.sub(r'<meta\b(?=[^>]*\bproperty=[\"\']og:url[\"\'])[^>]*>\s*', "", text, flags=re.I)
            metadata = (
                f'<link rel="canonical" href="{SITE_URL}{route}">\n'
                f'<meta property="og:url" content="{SITE_URL}{route}">\n'
                '<link rel="stylesheet" href="/assets/reflective-shell.css">\n'
                + PORTFOLIO_CHROME
                + THEME_BOOTSTRAP
            )
            if 'name="twitter:card"' not in text:
                metadata += '<meta name="twitter:card" content="summary">'
            text = text.replace("</head>", metadata + "</head>", 1)
            skip_link = '<a class="skip-link" href="#main-content">Skip to content</a>'
            text = re.sub(r"(<body\b[^>]*>)", lambda m: m[0] + skip_link + topbar(route, "reflective"), text, count=1)
            write(target, text)
            pages_written += 1
        else:
            shutil.copyfile(source / name, target)
    (output / "assets").mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source / "shell.css", output / "assets/reflective-shell.css")
    return pages_written


def build(
    content_roots: dict[str, Path],
    profile_root: Path,
    comparator_root: Path,
    output: Path,
    site_dir: Path,
) -> int:
    if output.exists():
        shutil.rmtree(output)
    output.mkdir(parents=True)

    pages_written = 0
    cards_by_project: dict[str, list[Card]] = {}

    for project in PROJECTS:
        root = content_roots[project.key]
        if not (root / "studies").is_dir():
            raise SystemExit(f"content checkout missing studies/: {root}")

        # Collect documents per section.
        docs: dict[str, list[dict]] = {}
        for section in project.sections:
            entries = []
            for md_path in sorted((root / section.key).glob("*.md")):
                if md_path.name == "README.md":
                    continue
                raw = md_path.read_text(encoding="utf-8")
                title, body_md = strip_front_links(raw)
                slug = md_path.stem
                entries.append(
                    {
                        "slug": slug,
                        "title": title or slug,
                        "nav_title": nav_title(
                            project, section.key, slug, title or slug
                        ),
                        "raw_md": raw,
                        "body_md": body_md,
                        "route": f"/{project.key}/{section.key}/{slug}/",
                        "source": f"{section.key}/{md_path.name}",
                    }
                )
            docs[section.key] = entries

        # Where each excerpt's result is published. Built from the study pages
        # themselves, so an excerpt cannot point at a study that was not built.
        study_index = {
            entry["slug"]: {"label": entry["nav_title"], "route": entry["route"]}
            for entry in docs["studies"]
        }
        study_excerpts: dict[str, str] = {}
        for name, spec in project.excerpts.items():
            if not spec.study:
                continue
            if spec.study in study_excerpts:
                raise SystemExit(
                    f"study {spec.study!r} has more than one primary excerpt"
                )
            study_excerpts[spec.study] = name
        missing_study_excerpts = set(study_index) - set(study_excerpts)
        if missing_study_excerpts:
            raise SystemExit(
                "studies without a primary implementation excerpt: "
                + ", ".join(sorted(missing_study_excerpts))
            )

        # Document pages.
        for section in project.sections:
            for entry in docs[section.key]:
                doc_dir = PurePosixPath(section.key)
                if section.key == "studies":
                    intro_md, details_md = split_study_intro(entry["body_md"])
                    intro = render_markdown(
                        intro_md, doc_dir=doc_dir, project=project
                    )
                    excerpt_name = study_excerpts[entry["slug"]]
                    spec = project.excerpts[excerpt_name]
                    before_code_md, after_code_md = split_after_heading(
                        details_md, spec.after_heading
                    )
                    before_code = render_markdown(
                        before_code_md, doc_dir=doc_dir, project=project
                    )
                    after_code = render_markdown(
                        after_code_md, doc_dir=doc_dir, project=project
                    )
                    data = extract_excerpt(
                        root,
                        project,
                        excerpt_name,
                        study_index,
                    )
                    content_html = (
                        f'<div class="prose study-lead">{intro}</div>'
                        f'{study_resource_bar(entry["raw_md"], project)}'
                        f'<div class="prose">{before_code}</div>'
                        '<section class="study-implementation" id="implementation">'
                        "<h2>Reference implementation</h2>"
                        '<p class="study-code-intro">The relevant calculation '
                        "from the public C++ implementation.</p>"
                        f"{excerpt_block(data, show_destination=False)}</section>"
                        f'<div class="prose">{after_code}</div>'
                    )
                else:
                    rendered = render_markdown(
                        entry["body_md"], doc_dir=doc_dir, project=project
                    )
                    name = project.method_excerpt.get(entry["slug"])
                    if section.key == "methods" and name:
                        data = extract_excerpt(root, project, name, study_index)
                        if data.get("used_in"):
                            content_html = (
                                f"{method_excerpt_pointer(data)}"
                                f'<div class="prose">{rendered}</div>'
                            )
                        else:
                            content_html = (
                                f'<div class="prose">{rendered}</div>'
                                f"{excerpt_block(data)}"
                            )
                    else:
                        content_html = f'<div class="prose">{rendered}</div>'
                pointer = CALCULATOR_POINTERS.get((section.key, entry["slug"]))
                if pointer:
                    content_html = place_calculator_pointer(
                        content_html, *pointer, f"{section.key}/{entry['slug']}"
                    )
                source_url = (
                    f"{project.repo_url}/blob/main/{entry['source']}"
                )
                body = (
                    f'<p class="crumb"><a href="/{project.key}/">'
                    f"{html.escape(project.title)}</a> · "
                    f'<a href="/{project.key}/{section.key}/">'
                    f"{html.escape(section.title)}</a></p>"
                    f"<h1>{html.escape(entry['title'])}</h1>"
                    f"{content_html}"
                    f'<p class="docfoot">Source file: '
                    f'<a href="{source_url}">{html.escape(entry["source"])}</a></p>'
                )
                write(
                    output / entry["route"].strip("/") / "index.html",
                    page(
                        title=f"{entry['title']} · {AUTHOR}",
                        description=entry["title"],
                        body=body,
                        canonical=entry["route"],
                        nav_active=project.key,
                        sidebar=sidebar_html(project, docs, entry["route"]),
                        depth_class="doc",
                    ),
                )
                pages_written += 1

        # Section index pages.
        for section in project.sections:
            items = "".join(
                f'<li><a href="{e["route"]}"><span class="idx-title">'
                f"{html.escape(e['title'])}</span></a></li>"
                for e in docs[section.key]
            )
            route = f"/{project.key}/{section.key}/"
            body = (
                f'<p class="crumb"><a href="/{project.key}/">'
                f"{html.escape(project.title)}</a></p>"
                f"<h1>{html.escape(section.title)}</h1>"
                f'<p class="lede">{html.escape(section.blurb)}</p>'
                f'<ul class="indexlist">{items}</ul>'
            )
            write(
                output / route.strip("/") / "index.html",
                page(
                    title=f"{section.title} · {project.title}",
                    description=section.blurb,
                    body=body,
                    canonical=route,
                    nav_active=project.key,
                    sidebar=sidebar_html(project, docs, route),
                    depth_class="doc",
                ),
            )
            pages_written += 1

        # Project landing page.
        cards = parse_cards((root / "studies" / "README.md").read_text(encoding="utf-8"))
        cards_by_project[project.key] = cards
        excerpts = {
            name: extract_excerpt(root, project, name, study_index)
            for name in project.landing_excerpts
        }
        # Every study's implementation, indexed. A section headed "How it is
        # computed" that showed two of eight described a quarter of the work.
        implementations = sorted(
            (
                extract_excerpt(root, project, name, study_index)
                for name in study_excerpts.values()
            ),
            key=lambda data: data["used_in"]["label"],
        )
        write(
            output / project.key / "index.html",
            project_landing(
                project,
                cards,
                excerpts,
                implementations,
                docs,
                site_dir,
                comparator_root,
            ),
        )
        pages_written += 1
        if project.key == IMAGING.key:
            write(
                output / COMPARATOR_ROUTE.strip("/") / "index.html",
                comparator_page(comparator_root, docs),
            )
            pages_written += 1
            write(
                output / ATLAS_ROUTE.strip("/") / "index.html",
                atlas_page(site_dir, docs),
            )
            pages_written += 1

        # Figures.
        figures_src = root / "figures"
        if figures_src.is_dir():
            shutil.copytree(figures_src, output / "assets" / "figures")

    # Site-owned pages and profile assets.
    atlas_output = output / "assets" / "color-atlas"
    atlas_output.mkdir(parents=True, exist_ok=True)
    for name in ("02-cam16.png", "04-prophoto-preview.png"):
        shutil.copy2(site_dir / "color-atlas" / name, atlas_output / name)
    profile_output = output / "assets" / "profile"
    profile_output.mkdir(parents=True, exist_ok=True)
    for asset in PROFILE_ASSETS.values():
        source = profile_root / asset.source
        if not source.is_file():
            raise SystemExit(f"profile asset missing: {source}")
        shutil.copy2(source, profile_output / asset.filename)

    write(
        output / "index.html",
        home_page(site_dir, cards_by_project[IMAGING.key]),
    )
    pages_written += 1
    write(output / HDR_ROUTE.strip("/") / "index.html", hdr_page(site_dir))
    pages_written += 1
    write(output / HDR_VIDEO_TOOLS_ROUTE.strip("/") / "index.html", hdr_video_tools_page(site_dir))
    pages_written += 1
    shutil.copytree(site_dir / "assets" / "hdr-video-tools", output / "assets" / "hdr-video-tools")
    write(output / CAMERA_CONTROL_ROUTE.strip("/") / "index.html", camera_control_page(site_dir))
    pages_written += 1
    camera_test_system = CAMERA_TEST_SYSTEM_ROUTE.strip("/")
    case_source = site_dir / camera_test_system
    case_output = output / camera_test_system
    case_html = standalone_page(
        case_source / "index.html", CAMERA_TEST_SYSTEM_ROUTE, "camera-test-system"
    )
    case_html = case_html.replace(
        "<!-- PROJECT_ACTIONS -->",
        project_actions(
            ("Exposure recovery", "#exposure"), ("RAW response", "#raw"),
            ("Test method", "#remote-capture"),
        ),
        1,
    )
    write(case_output / "index.html", case_html)
    shutil.copyfile(case_source / "camera-remote.webp", case_output / "camera-remote.webp")
    pages_written += 1
    for route in (CAMERA_PIPELINE_ROUTE, ML_DENOISING_ROUTE):
        report_path = Path(route.strip("/")) / "index.html"
        write(output / report_path, standalone_page(site_dir / report_path, route, "imaging"))
        pages_written += 1
    burst_source = site_dir / CAMERA_PIPELINE_ROUTE.strip("/")
    burst_output = output / CAMERA_PIPELINE_ROUTE.strip("/")
    for name in ("bridge-single.png", "bridge-merged.png"):
        shutil.copyfile(burst_source / name, burst_output / name)
    camera_asset_source = site_dir / "assets" / "camera-control"
    camera_assets = output / "assets" / "camera-control"
    camera_assets.mkdir(parents=True)
    for figure in CAMERA_CONTROL_FIGURES.values():
        shutil.copy2(camera_asset_source / figure["file"], camera_assets)
    for name in ("still-life-profile.csv", CAMERA_CONTROL_STATISTICS_CSV):
        shutil.copy2(camera_asset_source / name, camera_assets)
    matlab_preview = output / MATLAB_MEASUREMENT_IMAGE
    matlab_preview.parent.mkdir(parents=True)
    shutil.copy2(site_dir / MATLAB_MEASUREMENT_IMAGE, matlab_preview)
    pages_written += build_reflective_color(site_dir, output)
    hdr_output = output / "assets" / "hdr"
    shutil.copytree(site_dir / "hdr", hdr_output)
    # The digest list controls the build and is not published as a site asset.
    (hdr_output / "manifest.sha256").unlink()
    write(
        output / COMPARATOR_LEGACY_ROUTE.strip("/") / "index.html",
        redirect_page(
            title="CAM16 and Hellwig–Fairchild comparator",
            target=COMPARATOR_ROUTE,
            canonical=COMPARATOR_ROUTE,
        ),
    )
    pages_written += 1
    shutil.copy2(site_dir / "site.css", output / "assets" / "site.css")
    shutil.copy2(site_dir / "imaging-report.css", output / "assets" / "imaging-report.css")
    shutil.copy2(site_dir / "portfolio-chrome.css", output / "assets" / "portfolio-chrome.css")
    shutil.copy2(site_dir / "theme.js", output / "assets" / "theme.js")
    shutil.copy2(site_dir / "photo-viewer.js", output / "assets" / "photo-viewer.js")
    shutil.copytree(site_dir / "social", output / "assets" / "social")
    shutil.copy2(site_dir / "favicon.svg", output / "assets" / "favicon.svg")
    shutil.copy2(
        comparator_root / "cam16_compare.mjs",
        output / "assets" / "cam16_compare.mjs",
    )
    shutil.copy2(
        site_dir / "cam16-calculator.mjs",
        output / "assets" / "cam16-calculator.mjs",
    )
    (output / "assets" / "highlight.css").write_text(
        pygments_css(), encoding="utf-8"
    )
    asset_versions = {
        f"/assets/{name}": hashlib.sha256((output / "assets" / name).read_bytes()).hexdigest()[:12]
        for name in (
            "site.css", "portfolio-chrome.css", "imaging-report.css", "photo-viewer.js",
            "camera-control/still-life-regions.jpg", "camera-control/still-life-profile.jpg",
            "hdr-video-tools/01-workspace.png", "hdr-video-tools/hdr-viewer.avif",
            "hdr-video-tools/hdr-scope-panels.avif", "hdr-video-tools/hdr-comparison-panels.avif",
            "hdr-video-tools/hdr-viewer-preview.avif", "hdr-video-tools/hdr-scope-panels-preview.avif",
            "hdr-video-tools/hdr-comparison-panels-preview.avif",
        )
    }
    for path in output.rglob("*.html"):
        text = path.read_text(encoding="utf-8")
        versioned = text
        for asset, version in asset_versions.items():
            versioned = versioned.replace(f'"{asset}"', f'"{asset}?v={version}"')
        if versioned != text:
            path.write_text(versioned, encoding="utf-8")
    (output / ".nojekyll").write_text("", encoding="utf-8")
    write(output / "robots.txt", f"User-agent: *\nAllow: /\nSitemap: {SITE_URL}/sitemap.xml\n")
    write(output / "sitemap.xml", sitemap(output))
    return pages_written


def excerpt_block(data: dict, *, show_destination: bool = True) -> str:
    code = highlight(
        data["code"],
        get_lexer_by_name(data["language"]),
        HtmlFormatter(nowrap=True),
    ).rstrip("\n")
    trailing_newlines = len(data["code"]) - len(data["code"].rstrip("\n"))
    code += "\n" * trailing_newlines
    used_in = data.get("used_in")
    destination = (
        '<p class="excerpt-use">Produces the result in '
        f'<a href="{used_in["route"]}">{html.escape(used_in["label"])}</a></p>'
        if used_in and show_destination
        else ""
    )
    return (
        '<figure class="excerpt">'
        f'<figcaption>{html.escape(data["caption"])}</figcaption>'
        f"{destination}"
        f'<pre class="code highlight"><code>{code}</code></pre>'
        f'<p class="excerpt-src"><a href="{data["url"]}">{html.escape(data["source"])}</a>'
        f' · lines {data["first"]}–{data["last"]}</p>'
        "</figure>"
    )


def method_excerpt_pointer(data: dict) -> str:
    used_in = data["used_in"]
    return (
        '<aside class="method-code-pointer">'
        "<strong>Reference implementation.</strong> "
        f'<a href="{used_in["route"]}#implementation">'
        f'{html.escape(used_in["label"])}</a> shows the source excerpt beside '
        f'its result. <a href="{data["url"]}">Open source lines '
        f'{data["first"]}–{data["last"]}</a>.</aside>'
    )


def pygments_css() -> str:
    """Emit the same three theme states the site stylesheet declares.

    Pygments prefixes each selector for us, so the dark rules are written flat
    rather than nested inside a wrapper block -- flat selectors need no CSS
    nesting support, and the longer prefix already outranks the light rules.
    """

    light = HtmlFormatter(style="default").get_style_defs(".highlight")
    dark = HtmlFormatter(style="github-dark")
    by_system = dark.get_style_defs(':root:not([data-theme="light"]) .highlight')
    by_choice = dark.get_style_defs(':root[data-theme="dark"] .highlight')
    return (
        f"{light}\n"
        f"@media (prefers-color-scheme: dark) {{\n{by_system}\n}}\n"
        f"{by_choice}\n"
    )


def implementation_index(implementations: list[dict]) -> str:
    """Name every study's implementation, with its exact source range.

    The landing page shows one listing in full. This says what the other seven
    are and where each is read in context, so the section covers the work
    instead of sampling it.
    """

    rows = "".join(
        '<li><a href="{route}#implementation">{label}</a>'
        '<span class="impl-src">{source} · lines {first}–{last}</span></li>'.format(
            route=data["used_in"]["route"],
            label=html.escape(data["used_in"]["label"]),
            source=html.escape(data["source"]),
            first=data["first"],
            last=data["last"],
        )
        for data in implementations
    )
    return (
        '<div class="impl-index"><h3>Every study\'s implementation</h3>'
        "<p>Each study carries the tested excerpt that produced its result, "
        "beside the result itself.</p>"
        f"<ul>{rows}</ul></div>"
    )


def comparator_payload(comparator_root: Path) -> dict:
    """Calculate the shared example with the released Python implementation."""

    script = comparator_root / "cam16_compare.py"
    module = comparator_root / "cam16_compare.mjs"
    readme = comparator_root / "README.md"
    if not script.is_file() or not module.is_file() or not readme.is_file():
        raise SystemExit(
            "CAM16/Hellwig checkout is missing its Python script, browser "
            "module, or README"
        )
    process = subprocess.run(
        [
            sys.executable,
            str(script),
            "--xyz",
            "45",
            "36",
            "12",
            "--white",
            "95.05",
            "100",
            "108.88",
            "--la",
            "318.31",
            "--yb",
            "20",
            "--format",
            "json",
        ],
        check=True,
        capture_output=True,
        text=True,
        # A build step that shells out should fail, not hang the deployment.
        timeout=120,
    )
    payload: dict = json.loads(process.stdout)
    result = payload["results"][0]
    cam16 = result["models"]["cam16"]
    hellwig = result["models"]["hellwig2022"]
    if cam16["J"] != hellwig["J"] or cam16["h"] != hellwig["h"]:
        raise SystemExit("comparator no longer shares J and h between the models")
    return payload


def comparator_table(payload: dict, *, interactive: bool = False) -> str:
    """Render the build-time reference result, optionally with live targets."""

    result = payload["results"][0]
    cam16 = result["models"]["cam16"]
    hellwig = result["models"]["hellwig2022"]

    def shown(value: float) -> str:
        return f"{value:.6g}"

    rows = []
    for name, label, status in (
        ("J", "Lightness", "shared"),
        ("Q", "Brightness", "changed"),
        ("C", "Chroma", "changed"),
        ("M", "Colorfulness", "changed"),
        ("s", "Saturation", "changed"),
        ("h", "Hue angle", "shared"),
    ):
        values = []
        for model, correlates in (("cam16", cam16), ("hellwig2022", hellwig)):
            value = shown(correlates[name])
            if interactive:
                values.append(
                    f'<td><span data-model="{model}" data-correlate="{name}" '
                    f'data-reference="{value}">{value}</span></td>'
                )
            else:
                values.append(f"<td>{value}</td>")
        rows.append(
            f'<tr class="model-{status}">'
            f'<th scope="row">{label} <code>{name}</code></th>'
            f'{"".join(values)}</tr>'
        )
    return (
        '<div class="model-table"><table><thead><tr><th>Correlate</th>'
        '<th>CAM16</th><th>2022 proposal</th></tr></thead>'
        f'<tbody>{"".join(rows)}</tbody></table></div>'
    )


def comparator_feature(comparator_root: Path) -> str:
    """Build a compact overview that leads to the interactive calculator."""

    payload = comparator_payload(comparator_root)
    return (
        '<section class="tool-feature" id="cam16-hellwig-comparator">'
        '<div class="tool-copy">'
        '<p class="eyebrow">Browser calculator and source code</p>'
        '<h2>One XYZ sample, two appearance models</h2>'
        '<p>Enter a stimulus and its viewing conditions to compare standard CAM16 '
        'with the Hellwig–Fairchild 2022 proposal. Both report <code>J Q C M s h</code>; '
        'the proposal keeps <code>J</code> and <code>h</code> and redefines the other '
        'four correlates.</p>'
        '<p>Across the observer datasets reported in the paper, the proposal '
        'has higher coefficients of determination for brightness and chroma '
        'and a lower one for colorfulness.</p>'
        '<p class="tool-actions">'
        f'<a class="tool-button" href="{COMPARATOR_ROUTE}">Open the calculator</a>'
        '<a href="/imaging/studies/color-model-equation-audit/">Equation study</a>'
        '</p>'
        f'<p class="tool-platform"><a href="{COMPARATOR_URL}">View the Python '
        'and JavaScript implementation on GitHub.</a></p>'
        '</div>'
        '<div class="model-example">'
        '<p class="example-kicker">Worked example</p>'
        '<h3>Same XYZ and viewing conditions, two formulations</h3>'
        '<p class="example-input"><code>XYZ = 45, 36, 12</code><br>'
        '<code>white = 95.05, 100, 108.88</code> (D65)<br>'
        '<code>L_A = 318.31 cd/m²; Y_b = 20; average surround</code></p>'
        f'{comparator_table(payload)}'
        '<p class="model-key">Shaded rows are the four correlates the proposal '
        'redefines. The columns use different scales; a smaller number is not '
        'automatically a dimmer or duller prediction.</p>'
        '<p class="model-limit">These are appearance-model calculations, not '
        'measurements or display RGB values. Comparing them does not determine '
        'which formulation better predicts observers.</p>'
        '</div>'
        '</section>'
    )


def calculator_number_field(
    name: str, label: str, value: str, *, minimum: str | None = None
) -> str:
    minimum_attribute = f' min="{minimum}"' if minimum is not None else ""
    return (
        f'<label for="calculator-{name}"><span>{html.escape(label)}</span>'
        f'<input id="calculator-{name}" name="{name}" type="number" step="any" '
        f'inputmode="decimal" value="{value}"{minimum_attribute} required></label>'
    )


def comparator_page(comparator_root: Path, docs: dict) -> str:
    """Build the interactive page around the tested browser module."""

    payload = comparator_payload(comparator_root)
    version = html.escape(str(payload["implementation_version"]))
    stimulus_fields = "".join(
        calculator_number_field(name, label, value, minimum="0")
        for name, label, value in (
            ("x", "X", "45"),
            ("y", "Y", "36"),
            ("z", "Z", "12"),
        )
    )
    white_fields = "".join(
        calculator_number_field(name, label, value, minimum="0.000000000001")
        for name, label, value in (
            ("white_x", "X", "95.05"),
            ("white_y", "Y", "100"),
            ("white_z", "Z", "108.88"),
        )
    )
    body = (
        '<p class="crumb"><a href="/imaging/">Imaging and color measurement</a></p>'
        '<h1>CAM16 and Hellwig–Fairchild calculator</h1>'
        '<p class="lede">Compare what standard CAM16 and the 2022 '
        'Hellwig–Fairchild proposal predict for the same XYZ stimulus and '
        'viewing conditions. The calculation runs in your browser.</p>'
        + project_actions(("Calculator", "#cam16-calculator"), project_url=COMPARATOR_URL)
        + '<div class="calculator-grid">'
        '<form id="cam16-calculator" class="calculator-form">'
        '<h2>Inputs</h2>'
        '<p>Enter the stimulus, adopted white, and background on the same scale; '
        'adapting luminance remains absolute.</p>'
        '<fieldset><legend>Stimulus XYZ</legend>'
        f'<div class="calculator-triple">{stimulus_fields}</div></fieldset>'
        '<fieldset><legend>Adopted white XYZ</legend>'
        f'<div class="calculator-triple">{white_fields}</div></fieldset>'
        '<div class="calculator-pair">'
        f'{calculator_number_field("la", "Adapting luminance L_A (cd/m²)", "318.31", minimum="0.000000000001")}'
        f'{calculator_number_field("yb", "Background Y_b", "20", minimum="0.000000000001")}'
        '</div>'
        '<label for="calculator-surround"><span>Surround</span>'
        '<select id="calculator-surround" name="surround">'
        '<option value="average">Average</option><option value="dim">Dim</option>'
        '<option value="dark">Dark</option></select></label>'
        '<label class="calculator-check" for="calculator-normalize">'
        '<input id="calculator-normalize" name="normalize" type="checkbox">'
        '<span>Scale XYZ, white, and background together so white Y = 100</span>'
        '</label>'
        '<p class="calculator-note"><code>L_A</code> remains an absolute '
        'luminance in cd/m² and is not changed by this scaling.</p>'
        '<div class="calculator-actions"><button type="submit">Calculate</button>'
        '<button type="reset" class="secondary">Reset example</button></div>'
        '</form>'
        '<section class="calculator-results" aria-labelledby="calculator-results-title">'
        '<p class="example-kicker">Results</p>'
        '<h2 id="calculator-results-title">Appearance correlates</h2>'
        '<p id="calculator-status" class="calculator-status" aria-live="polite">'
        'Reference result for the example inputs.</p>'
        '<noscript><p class="calculator-noscript">The example remains visible, '
        'but recalculation requires JavaScript.</p></noscript>'
        f'{comparator_table(payload, interactive=True)}'
        '<p class="model-key">Shaded rows are redefined by the proposal. The '
        'columns use different scales, so their raw magnitudes are not a color '
        'difference and are not directly rankable.</p>'
        '<p id="calculator-hue-note" class="model-limit">Hue is shown only when '
        'the opponent response is large enough to distinguish a direction from '
        'floating-point cancellation.</p>'
        f'<p class="model-version" data-implementation-version="{version}">'
        f'Model implementation {version}</p>'
        '</section></div>'
        '<div class="calculator-explanation">'
        '<section><h2>What the models report</h2>'
        '<p>Both models describe appearance with lightness <code>J</code>, '
        'brightness <code>Q</code>, chroma <code>C</code>, colorfulness '
        '<code>M</code>, saturation <code>s</code>, and hue angle <code>h</code>. '
        'The proposal preserves <code>J</code> and <code>h</code> while changing '
        'the definitions and scales of the other four correlates.</p>'
        '<p>The table reports appearance correlates rather than display RGB or a '
        'color-difference score. Comparing the columns shows how the formulations '
        'differ; it does not determine which one better predicts observers.</p>'
        '</section>'
        '<section><h2>Why viewing conditions matter</h2>'
        '<p>The same XYZ can appear different as the adopted white, background, '
        'surround, or adapting luminance changes. Enter the conditions for the '
        'intended observation; they remain visible and editable beside the result.</p>'
        '</section>'
        '<section><h2>Why compare the formulations</h2>'
        '<p>The 2022 proposal revisits linked brightness, chroma, colorfulness, '
        'and saturation relations in CAM16. Across the observer datasets reported '
        'in the paper, the proposal has higher coefficients of determination for '
        'brightness and chroma and a lower one for colorfulness. '
        '<a href="/imaging/studies/color-model-equation-audit/">See the equation '
        'study</a> for the equations and fit results.</p>'
        '</section></div>'
        '<aside class="related-tool"><strong>Explore a whole plane of color.</strong> '
        f'<a href="{ATLAS_ROUTE}">Color Atlas</a> starts with appearance '
        'coordinates and calculates the XYZ values needed to produce them. '
        'Its MATLAB interface reveals how viewing conditions and RGB gamut '
        'shape a color plane.</aside>'
        '<script type="module" src="/assets/cam16-calculator.mjs"></script>'
    )
    return page(
        title=f"CAM16 and Hellwig–Fairchild calculator · {AUTHOR}",
        description=(
            "Calculate and compare CAM16 and Hellwig–Fairchild 2022 appearance "
            "correlates for entered XYZ values and viewing conditions."
        ),
        body=body,
        canonical=COMPARATOR_ROUTE,
        nav_active="imaging",
        sidebar=sidebar_html(IMAGING, docs, COMPARATOR_ROUTE),
        depth_class="calculator-page",
        # The one page here a reader can use rather than read, so the one
        # most likely to be sent to someone. It shows its own result.
        social_image=CALCULATOR_PREVIEW,
        social_image_alt=CALCULATOR_PREVIEW_ALT,
    )


def project_landing(
    project: Project,
    cards: list[Card],
    excerpts: dict[str, dict],
    implementations: list[dict],
    docs: dict,
    site_dir: Path,
    comparator_root: Path,
) -> str:
    intro_path = site_dir / f"{project.key}.md"
    intro_md = intro_path.read_text(encoding="utf-8") if intro_path.exists() else ""
    intro = render_markdown(
        intro_md, doc_dir=PurePosixPath("."), project=project
    )

    groups: list[tuple[str, list[Card]]] = []
    for card in cards:
        if not groups or groups[-1][0] != card.group:
            groups.append((card.group, []))
        groups[-1][1].append(card)

    sections_html = []
    for group, group_cards in groups:
        items = []
        for card in group_cards:
            result = render_markdown(
                card.result, doc_dir=PurePosixPath("studies"), project=project
            )
            items.append(
                '<article class="card">'
                f'<h3><a href="/{project.key}/studies/{card.slug}/">'
                f"{html.escape(card.title)}</a></h3>"
                f'<div class="card-result">{result}</div>'
                f'<p class="card-more"><a href="/{project.key}/studies/{card.slug}/">'
                "Read the study</a></p>"
                "</article>"
            )
        sections_html.append(
            f'<section class="cardgroup"><h2>{html.escape(group)}</h2>'
            f'<div class="cards">{"".join(items)}</div></section>'
        )

    excerpt_html = "".join(
        excerpt_block(excerpts[name]) for name in project.landing_excerpts
    )

    by_slug = {card.slug: card for card in cards}
    figure_items = []
    for filename, slug, alt_text, caption in project.landing_figures:
        card = by_slug.get(slug)
        if card is None:
            raise SystemExit(f"landing figure references unknown study: {slug!r}")
        figure_items.append(
            '<figure class="landing-figure">'
            f'<img src="/assets/figures/{filename}" '
            f'alt="{html.escape(alt_text, quote=True)}" loading="lazy">'
            f"<figcaption>{html.escape(caption)} "
            f'<a href="/{project.key}/studies/{slug}/">'
            f"{html.escape(card.title)}</a></figcaption>"
            "</figure>"
        )
    figures_section = (
        '<section class="figures"><h2>Selected figures</h2>'
        f'{"".join(figure_items)}</section>'
        if figure_items
        else ""
    )

    body = (
        f'<h1>{html.escape(project.title)}</h1>'
        + image_processing_links()
        + f'<p class="lede">{html.escape(project.tagline)}</p>'
        + project_actions(
            ("Reference implementations", "#how-it-is-computed"), project_url=project.repo_url
        )
        + f'<div class="prose">{intro}</div>'
        f"{''.join(sections_html)}"
        f"{comparator_feature(comparator_root)}"
        f"{atlas_feature()}"
        '<section class="codeblock" id="how-it-is-computed">'
        "<h2>Reference implementations</h2>"
        '<p class="lede">Selected C++ calculations, with links to the complete '
        "source.</p>"
        f"{excerpt_html}"
        f"{implementation_index(implementations)}</section>"
        f"{figures_section}"
        '<section class="deeper"><h2>Explore further</h2>'
        f'<p><a href="/{project.key}/reports/">Reports</a> hold the complete numeric '
        f'record. <a href="/{project.key}/methods/">Methods</a> give the formulas and '
        f'the implementation. <a href="{project.repo_url}">The repository</a> holds '
        "the C++20 sources, the published data, and the tests.</p></section>"
    )
    return page(
        title=f"{project.title} · {AUTHOR}",
        description=project.tagline,
        body=body,
        canonical=f"/{project.key}/",
        nav_active=project.key,
        sidebar=sidebar_html(project, docs, f"/{project.key}/"),
        depth_class="landing",
        social_image=project.social_image,
        social_image_alt=project.social_image_alt,
    )


def photo_viewer(src: str, alt: str, caption: str, *, show_original: bool = False) -> str:
    image_url = html.escape(src, quote=True)
    label = "Image preview" if show_original else "Full-size image"
    original = (
        f'<a id="photo-viewer-original" href="{image_url}" target="_blank" rel="noopener" '
        'aria-label="Open original image in a new tab">Open original image</a>'
        if show_original else ""
    )
    return (
        f'<dialog class="photo-viewer" id="photo-viewer" aria-label="{label}" '
        'aria-describedby="photo-viewer-caption">'
        f'<form method="dialog" class="photo-viewer-controls">{original}'
        '<button autofocus aria-label="Close image">Close ×</button></form>'
        '<figure><img id="photo-viewer-image" '
        f'src="{image_url}" alt="{html.escape(alt, quote=True)}">'
        f'<figcaption id="photo-viewer-caption">{html.escape(caption)}</figcaption>'
        '</figure></dialog><script src="/assets/photo-viewer.js" defer></script>'
    )


def photography_banner() -> str:
    artwork = (PROFILE_ASSETS["PIPELINE_ART"], PROFILE_ASSETS["SPECTRAL_ART"])
    images = ''.join(
        f'<a href="/assets/profile/{asset.filename}">'
        f'<img src="/assets/profile/{asset.filename}" '
        f'alt="{html.escape(asset.alt, quote=True)}"></a>'
        for asset in artwork
    )
    first = artwork[0]
    return (
        f'<figure class="home-photo-banner"><div class="home-photo-strip">{images}</div>'
        '<figcaption>Original photographs and digital composites by Fernando. '
        'Select an image to view it full size.</figcaption></figure>'
        + photo_viewer(
            f"/assets/profile/{first.filename}", first.alt,
            "Original photograph and digital composite by Fernando Voltolini de Azambuja",
        )
    )


def selected_work(cards: list[Card]) -> str:
    by_slug = {card.slug: card for card in cards}
    findings = []
    for selection in HOME_SELECTIONS:
        card = by_slug.get(selection.slug)
        if card is None:
            raise SystemExit(
                f"home selection references unknown study: {selection.slug!r}"
            )
        study_result = re.sub(r"[*_`]", "", card.result)
        for number in re.findall(
            r"(?<![A-Za-z0-9])\d+(?:\.\d+)?(?![A-Za-z0-9])",
            selection.summary,
        ):
            if number not in study_result:
                raise SystemExit(
                    f"home selection {selection.slug!r} uses {number} outside "
                    "its study-index result"
                )
        route = f"/imaging/studies/{selection.slug}/"
        findings.append(
            '<article class="home-work-card home-result-card">'
            f'<a class="home-work-figure" href="{route}">'
            f'<img src="/assets/figures/{selection.figure}" '
            f'alt="{html.escape(selection.alt, quote=True)}" loading="lazy"></a>'
            f'<div><h3><a href="{route}">{html.escape(card.title)}</a></h3>'
            f'<p>{html.escape(selection.summary)}</p></div></article>'
        )
    hdr = (
        '<article class="home-work-card home-work-feature home-app-card">'
        f'<a class="home-work-figure" href="{HDR_ROUTE}">'
        f'<img src="{HDR_HERO.display}" width="{HDR_HERO.width}" '
        f'height="{HDR_HERO.height}" loading="lazy" '
        f'alt="{html.escape(HDR_HERO.alt, quote=True)}"></a>'
        '<div><p class="project-kind">Swift · Metal · visual experiments</p>'
        f'<h3><a href="{HDR_ROUTE}">HDR Research App</a></h3>'
        '<p>Design SDR and HDR stimuli, rehearse visual perception studies, and '
        'analyze participant responses alongside applicable display measurements.</p>'
        f'<p class="project-action"><a href="{HDR_PROJECT_URL}">HDR Research App on GitHub →</a></p>'
        "</div></article>"
    )
    matlab_measurement = (
        '<article class="home-work-card home-work-feature home-app-card">'
        f'<a class="home-work-figure" href="{MATLAB_MEASUREMENT_URL}">'
        f'<img src="/{MATLAB_MEASUREMENT_IMAGE}" width="1650" height="1140" loading="lazy" '
        'alt="Color Measurement for MATLAB guiding a ColorChecker Classic measurement '
        'with generated demo readings."></a>'
        '<div><p class="project-kind">MATLAB · instrument control · public beta</p>'
        f'<h3><a href="{MATLAB_MEASUREMENT_URL}">Color Measurement for MATLAB</a></h3>'
        '<p>Collect readings with scriptable instrument drivers and guided ColorChecker workflows. '
        'Compare spectra and color measurements and save them for MATLAB analysis.</p>'
        '<p class="project-kind">Screenshot uses generated demo readings.</p>'
        f'<p class="project-action"><a href="{MATLAB_MEASUREMENT_URL}">Explore the app and beta →</a></p>'
        '</div></article>'
    )
    imaging = (
        '<article class="home-work-card home-work-feature">'
        '<a class="home-work-figure" href="/imaging/">'
        '<img src="/assets/figures/context/colorchecker-sg-patch-grid.jpg" '
        f'alt="{html.escape(IMAGING.social_image_alt, quote=True)}" '
        'loading="lazy"></a>'
        '<div><p class="project-kind">C++20 · camera and color analysis</p>'
        '<h3><a href="/imaging/">Imaging and color measurement</a></h3>'
        '<p>Eight studies connect camera sharpness, sensor uniformity, color '
        'characterization and spectral analysis with the calculations that '
        'explain their results.</p>'
        '<p class="project-action"><a href="/imaging/">Explore the studies →</a></p>'
        '</div></article>'
    )
    return (
        '<div class="home-work-grid">'
        '<article class="home-work-card home-result-card camera-test-system-feature">'
        '<div class="home-work-figure">'
        f'<img src="{CAMERA_TEST_SYSTEM_ROUTE}camera-remote.webp" width="1210" height="460" loading="lazy" '
        'alt="Pi Camera Remote showing a live camera view of the test chart and exposure and focus controls."></div>'
        '<div><p class="project-kind">Raspberry Pi Camera Module 3 · libcamera</p>'
        f'<h3><a class="case-study-link" href="{CAMERA_TEST_SYSTEM_ROUTE}">Measuring exposure on the IMX708</a></h3>'
        '<p>I measured Bayer RAW response to shutter time and tested an experimental C++ '
        'auto-exposure controller. It finished below its brightness target in all six '
        'changing-light trials.</p>'
        '<p class="project-action" aria-hidden="true">Read the case study →</p>'
        '</div></article>'
        + camera_control_feature()
        + camera_pipeline_feature()
        + hdr_video_tools_feature()
        + hdr
        + matlab_measurement
        + reflective_feature()
        + imaging
        + '</div><h2 id="tools-and-findings">Interactive color tools</h2>'
        + '<div class="home-work-grid home-tool-grid">'
        + '<article class="home-work-card home-work-feature home-app-card">'
        + f'<a class="home-work-figure" href="{COMPARATOR_ROUTE}">'
        + f'<img src="{CALCULATOR_PREVIEW}" width="1200" height="630" '
        + f'alt="{html.escape(CALCULATOR_PREVIEW_ALT, quote=True)}" loading="lazy"></a>'
        + f'<div><h3><a href="{COMPARATOR_ROUTE}">CAM16 and Hellwig–Fairchild calculator</a></h3>'
        + '<p>I built a browser calculator to compare the two models. Change XYZ, '
        + 'the adopted white or viewing conditions and see the appearance values update.</p></div></article>'
        + '<article class="home-work-card home-work-feature home-app-card">'
        + f'<a class="home-work-figure" href="{ATLAS_ROUTE}">'
        + '<img src="/assets/color-atlas/04-prophoto-preview.png" width="2160" height="1500" '
        + 'alt="Color Atlas showing a CIELAB hue and chroma grid with orange outlines '
        + 'marking clipped sRGB previews." loading="lazy"></a>'
        + f'<div><h3><a href="{ATLAS_ROUTE}">Color Atlas</a></h3>'
        + '<p>My MATLAB app turns color models into explorable planes. Move through '
        + 'hue, lightness and chroma, and compare RGB gamut with screen-preview limits.</p></div></article>'
        + '</div><h2 id="selected-findings">What the studies found</h2>'
        + '<div class="home-results">' + ''.join(findings) + '</div>'
    )


def camera_pipeline_feature() -> str:
    return (
        '<article class="home-work-card home-work-feature home-burst-card">'
        f'<a class="home-burst-link" href="{CAMERA_PIPELINE_ROUTE}" aria-labelledby="home-burst-title">'
        '<div class="home-work-figure home-burst-figure">'
        f'<figure><img src="{CAMERA_PIPELINE_ROUTE}bridge-single.png" width="256" height="256" '
        'alt="Bridge pedestrians and paving from one frame, with visible grain" loading="lazy">'
        '<figcaption>Single frame</figcaption></figure>'
        f'<figure><img src="{CAMERA_PIPELINE_ROUTE}bridge-merged.png" width="256" height="256" '
        'alt="The same crop after merging, with smoother paving and softer edges around moving legs" loading="lazy">'
        '<figcaption>Merged frames</figcaption></figure></div>'
        '<h3 id="home-burst-title">When should a camera merge frames?</h3></a>'
        '<div><p>Merging RAW frames smoothed grain and softened moving edges. With the extra '
        'alignment check in place, some tests exceeded their error limits. The study kept the baseline merge.</p>'
        f'<p class="home-burst-credit"><a href="{CAMERA_PIPELINE_ROUTE}#image-credit">HDR+ crop credit</a> · '
        '<a href="https://creativecommons.org/licenses/by-sa/4.0/">CC BY-SA 4.0</a></p></div>'
        '</article>'
    )


def atlas_feature() -> str:
    return (
        '<section class="tool-feature" id="color-atlas">'
        '<div class="tool-copy"><p class="eyebrow">MATLAB app and source code</p>'
        f'<h2>{ATLAS_TITLE}</h2>'
        '<p>Hold one color attribute fixed and explore the other two. '
        'Color Atlas calculates entire color planes from CIELAB and '
        'color-appearance models, with editable viewing conditions '
        'and a color-by-color view of gamut and preview limits.</p>'
        '<p class="tool-actions">'
        f'<a class="tool-button" href="{ATLAS_ROUTE}">Explore the app</a>'
        f'<a href="{ATLAS_URL}">MATLAB source code</a></p></div>'
        f'<a href="{ATLAS_ROUTE}"><img src="{ATLAS_PREVIEW}" '
        f'alt="{html.escape(ATLAS_PREVIEW_ALT, quote=True)}" '
        'width="2160" height="1500" loading="lazy"></a></section>'
    )


def atlas_page(site_dir: Path, docs: dict) -> str:
    title, body_md = strip_front_links(
        (site_dir / "color-atlas.md").read_text(encoding="utf-8")
    )
    if title != ATLAS_TITLE:
        raise SystemExit("Color Atlas page title differs from its navigation title")
    rendered = render_markdown(
        body_md, doc_dir=PurePosixPath("."), project=IMAGING
    )
    rendered = rendered.replace(
        "<!-- PROJECT_ACTIONS -->",
        project_actions(("App views", "#reading-a-slice-of-color"), project_url=ATLAS_URL),
        1,
    )

    def figure(match: re.Match[str]) -> str:
        image_path = match.group("path")
        source = site_dir / "color-atlas" / Path(image_path).name
        width, height = struct.unpack(">II", source.read_bytes()[16:24])
        return (
            '<figure class="atlas-shot">'
            f'<a href="{image_path}"><img src="{image_path}" '
            f'alt="{match.group("alt")}" width="{width}" height="{height}" '
            'loading="lazy"></a>'
            f'<figcaption>{match.group("caption")} '
            f'<a href="{image_path}">Open full-size image</a>.</figcaption></figure>'
        )

    rendered, count = re.subn(
        r'<p><img alt="(?P<alt>[^"]*)" src="(?P<path>/assets/color-atlas/[^"]+)" ?/?></p>\s*'
        r'<p class="caption"><em>(?P<caption>.*?)</em></p>',
        figure, rendered, flags=re.S,
    )
    if count != 2:
        raise SystemExit("Color Atlas requires two screenshot-and-caption pairs")
    return page(
        title=f"{ATLAS_TITLE} · {AUTHOR}",
        description=("An interactive MATLAB color atlas for exploring appearance "
                     "models, viewing conditions, RGB gamut and screen previews."),
        body=(f'<p class="crumb"><a href="/imaging/">Imaging</a></p>'
              f'<h1>{ATLAS_TITLE}</h1><div class="prose">{rendered}</div>'),
        canonical=ATLAS_ROUTE,
        nav_active="imaging",
        sidebar=sidebar_html(IMAGING, docs, ATLAS_ROUTE),
        depth_class="doc atlas-page",
        social_image=ATLAS_PREVIEW,
        social_image_alt=ATLAS_PREVIEW_ALT,
    )


def reflective_feature() -> str:
    return (
        '<article class="home-work-card home-work-feature reflective-feature">'
        f'<a class="home-work-figure" href="{REFLECTIVE_ROUTE}">'
        f'<img src="{REFLECTIVE_ROUTE}assets/renderer-v1-great-wave-project.png" '
        'width="800" height="480" loading="lazy" '
        'alt="Software pixel-map preview of The Great Wave using six measured display colors."></a>'
        '<div><p class="project-kind">Display measurement · prediction · rendering</p>'
        f'<h3><a href="{REFLECTIVE_ROUTE}">Color on a six-state e-paper display</a></h3>'
        '<p>An experimental ICC profile cut mean measured error from 19.99 to 11.20 ΔE00 '
        'on a 133-color grid. I also built a renderer and tested where color predictions fail.</p>'
        f'<p class="project-action"><a href="{REFLECTIVE_ROUTE}">Read the visual case study →</a></p>'
        '</div></article>'
    )


def hdr_video_tools_feature() -> str:
    return (
        '<article class="home-work-card home-work-feature home-app-card">'
        f'<a class="home-work-figure hdr-video-tools-thumbnail" href="{HDR_VIDEO_TOOLS_ROUTE}">'
        '<picture><source srcset="/assets/hdr-video-tools/hdr-viewer-preview.avif" '
        'type="image/avif" width="2880" height="1904">'
        '<img src="/assets/hdr-video-tools/01-workspace.png" width="2036" height="1346" '
        'loading="lazy" alt="HDR Video Tools showing Night Harbor with an RGB Parade, '
        'histogram, and scan timeline."></picture></a>'
        '<div><p class="project-kind">HDR inspection · signal analysis · macOS</p>'
        f'<h3><a href="{HDR_VIDEO_TOOLS_ROUTE}">HDR Video Tools</a></h3>'
        '<p>Inspect HDR still images and video, compare versions, and return to the exact '
        'pixels and frames behind a measurement.</p>'
        f'<p class="project-action"><a href="{HDR_VIDEO_PROJECT_URL}">HDR Video Tools on GitHub →</a></p>'
        '</div></article>'
    )


def hdr_video_tools_page(site_dir: Path) -> str:
    description = (
        "HDR Video Tools is a macOS app for inspecting, measuring, "
        "and comparing HDR still images and video."
    )
    body_html = render_markdown(
        (site_dir / "hdr-video-tools.md").read_text(encoding="utf-8"),
        doc_dir=PurePosixPath("."),
        project=IMAGING,
    )
    return page(
        title=f"HDR Video Tools · {AUTHOR}",
        description=description,
        body=(
            "<h1>HDR Video Tools</h1>"
            f'<p class="lede">{description}</p>'
            + project_actions(("App views", "#app-views"), project_url=HDR_VIDEO_PROJECT_URL, section_id="availability")
            + f'<div class="prose">{body_html}</div>'
        ),
        canonical=HDR_VIDEO_TOOLS_ROUTE,
        nav_active="hdr-video-tools",
        depth_class="hdr-video-tools-page",
        social_image="/assets/hdr-video-tools/01-workspace.png",
        social_image_alt="HDR Video Tools showing a night scene, scopes, and a scan timeline.",
    )


def camera_control_feature() -> str:
    figure = CAMERA_CONTROL_FIGURES["REGIONS_APP_SHOT"]
    return (
        '<article class="home-work-card home-work-feature home-app-card">'
        f'<a class="home-work-figure" href="{CAMERA_CONTROL_ROUTE}">'
        f'<img src="/assets/camera-control/{figure["file"]}" '
        f'width="{figure["width"]}" height="{figure["height"]}" loading="lazy" '
        f'alt="{html.escape(figure["alt"], quote=True)}"></a>'
        '<div><p class="project-kind">Camera testing · Image analysis</p>'
        f'<h3><a href="{CAMERA_CONTROL_ROUTE}">Capture Control</a></h3>'
        "<p>Analyze RAW images and compare imaging pipelines on Mac. Capture on "
        "iPhone or iPad, or pair with the Mac for remote Live View and repeatable sequences.</p>"
        f'<p class="project-action"><a href="{CAMERA_CONTROL_PROJECT_URL}">'
        "Capture Control on GitHub →</a></p></div></article>"
    )


def camera_control_statistics(site_dir: Path) -> str:
    source = site_dir / "assets" / "camera-control" / CAMERA_CONTROL_STATISTICS_CSV
    regions = {}
    with source.open(encoding="utf-8", newline="") as handle:
        for row in csv.DictReader(handle):
            regions.setdefault(row["region"], {})[row["channel"]] = row

    metrics = (
        ("count", "Pixels"),
        ("min", "Minimum"),
        ("max", "Maximum"),
        ("mean", "Mean"),
        ("spatial_sample_sd", "Spatial SD"),
    )
    tables = []
    for region, channels in regions.items():
        header = "".join(f'<th scope="col">{html.escape(channel)}</th>' for channel in channels)
        rows = []
        for key, label in metrics:
            values = []
            for sample in channels.values():
                raw = sample[key]
                value = f"{int(raw):,}" if key == "count" else f"{float(raw):.4f}"
                values.append(f"<td>{value}</td>")
            rows.append(f'<tr><th scope="row">{label}</th>{"".join(values)}</tr>')
        tables.append(
            f'<table><caption>{html.escape(region)}</caption>'
            f'<thead><tr><th scope="col">Statistic</th>{header}</tr></thead>'
            f'<tbody>{"".join(rows)}</tbody></table>'
        )
    return "".join(tables)


def camera_control_page(site_dir: Path) -> str:
    body_html = render_markdown(
        (site_dir / "camera-control.md").read_text(encoding="utf-8"),
        doc_dir=PurePosixPath("."),
        project=IMAGING,
    )
    body_html = body_html.replace("<!-- CHANNEL_STATISTICS_TABLES -->", camera_control_statistics(site_dir))
    hero_marker = "MAC_PAIRED_LIVE_APP_SHOT"
    for marker, figure in CAMERA_CONTROL_FIGURES.items():
        src = f'/assets/camera-control/{figure["file"]}'
        caption = figure["caption"]
        loading = 'fetchpriority="high"' if marker == hero_marker else 'loading="lazy"'
        body_html = body_html.replace(
            f"<!-- {marker} -->",
            '<figure class="hdr-shot">'
            f'<a href="{src}" data-photo-viewer data-photo-caption="{html.escape(caption, quote=True)}">'
            f'<img src="{src}" width="{figure["width"]}" height="{figure["height"]}" '
            f'alt="{html.escape(figure["alt"], quote=True)}" {loading}></a>'
            f'<figcaption>{html.escape(caption)}</figcaption></figure>',
        )
    first = CAMERA_CONTROL_FIGURES[hero_marker]
    preview = f'/assets/camera-control/{first["file"]}'
    description = (
        "Run repeatable tests from Mac with an iPhone or iPad over Wi-Fi. "
        "Shoot manually on either device. Analyze RAW and processed images offline on Mac."
    )
    return page(
        title=f"Capture Control · {AUTHOR}",
        description=description,
        body=(
            "<h1>Capture Control</h1>"
            f'<p class="lede">{description}</p>'
            + project_actions(("Releases", "#releases"), project_url=CAMERA_CONTROL_PROJECT_URL)
            + f'<div class="prose">{body_html}</div>'
            + photo_viewer(preview, first["alt"], first["caption"], show_original=True)
        ),
        canonical=CAMERA_CONTROL_ROUTE,
        nav_active="camera-control",
        depth_class="camera-control-page",
        social_image=preview,
        social_image_alt=first["alt"],
    )


def hdr_figure(figure: HdrFigure, *, hero: bool = False) -> str:
    alt = html.escape(figure.alt, quote=True)
    loading = 'fetchpriority="high"' if hero else 'loading="lazy"'
    kind = "hdr-shot hdr-shot-portrait" if figure.height > figure.width else "hdr-shot"
    return (
        f'<figure class="{kind}">'
        f'<a href="{figure.display}"><img src="{figure.display}" alt="{alt}" '
        f'width="{figure.width}" height="{figure.height}" {loading}></a>'
        f"<figcaption>{html.escape(figure.caption)}</figcaption>"
        "</figure>"
    )


def hdr_page(site_dir: Path) -> str:
    body_html = render_markdown(
        (site_dir / "hdr-platform.md").read_text(encoding="utf-8"),
        doc_dir=PurePosixPath("."),
        project=IMAGING,
    )
    for marker, figure in HDR_FIGURES.items():
        placeholder = f"<!-- {marker} -->"
        if placeholder not in body_html:
            raise SystemExit(f"HDR page placement marker disappeared: {marker}")
        body_html = body_html.replace(placeholder, hdr_figure(figure))
    return page(
        title=f"HDR Research App · {AUTHOR}",
        description=(
            "A macOS app for designing, rehearsing and running visual perception "
            "studies on SDR and HDR displays."
        ),
        body=(
            "<h1>HDR Research App</h1>"
            '<p class="lede">Design, rehearse, and run visual perception studies on SDR and HDR displays.</p>'
            '<p class="tool-platform">macOS 26+ · In development</p>'
            + project_actions(("Engineering case study", "#engineering-case-study"), project_url=HDR_PROJECT_URL)
            + hdr_figure(HDR_HERO, hero=True)
            + f'<div class="prose hdr">{body_html}</div>'
        ),
        canonical=HDR_ROUTE,
        nav_active="hdr",
        depth_class="hdr-page",
        social_image=HDR_HERO.display,
        social_image_alt=HDR_HERO.alt,
    )


def home_page(site_dir: Path, cards: list[Card]) -> str:
    home_md = (site_dir / "home.md").read_text(encoding="utf-8")
    body_html = render_markdown(
        home_md, doc_dir=PurePosixPath("."), project=IMAGING
    )
    replacements = {
        "<!-- IMAGE_PROCESSING_LINKS -->": image_processing_links(),
        "<!-- PHOTOGRAPHY_BANNER -->": photography_banner(),
        "<!-- SELECTED_WORK -->": selected_work(cards),
    }
    for marker, replacement in replacements.items():
        if marker not in body_html:
            raise SystemExit(f"home-page placement marker disappeared: {marker}")
        body_html = body_html.replace(marker, replacement)
    return page(
        title=f"{AUTHOR} · Imaging Engineering & Color Science",
        description=(
            "Camera and display image quality, color science, HDR/SDR research, and "
            "photographic systems work by Fernando Voltolini de Azambuja."
        ),
        body=f'<div class="prose home">{body_html}</div>',
        canonical="/",
        nav_active="home",
        depth_class="home",
        social_image="/assets/profile/digital-camera-pipeline-composite.jpg",
        social_image_alt=PROFILE_ASSETS["PIPELINE_ART"].alt,
    )


def sitemap(output: Path) -> str:
    urls = []
    for path in sorted(output.rglob("index.html")):
        if re.search(r'<meta\b[^>]*name="robots"[^>]*content="[^"]*noindex', path.read_text()):
            continue
        route = "/" + str(path.parent.relative_to(output)).replace(".", "").strip("/")
        route = "/" if route in ("/", "//") else route.rstrip("/") + "/"
        if route == COMPARATOR_LEGACY_ROUTE:
            continue
        urls.append(f"  <url><loc>{SITE_URL}{route}</loc></url>")
    joined = "\n".join(urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{joined}\n</urlset>\n"
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--imaging",
        type=Path,
        required=True,
        help="checkout of ferazambuja/imaging-color-measurement",
    )
    parser.add_argument(
        "--profile",
        type=Path,
        required=True,
        help="checkout of the public ferazambuja profile repository",
    )
    parser.add_argument(
        "--comparator",
        type=Path,
        required=True,
        help="checkout of ferazambuja/cam16-hellwig-comparator",
    )
    parser.add_argument("--output", type=Path, default=Path("_site"))
    parser.add_argument(
        "--site-dir",
        type=Path,
        default=Path(__file__).resolve().parents[1] / "site",
    )
    args = parser.parse_args()
    count = build(
        {"imaging": args.imaging.resolve()},
        args.profile.resolve(),
        args.comparator.resolve(),
        args.output.resolve(),
        args.site_dir.resolve(),
    )
    print(f"site build: {count} pages written to {args.output}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
