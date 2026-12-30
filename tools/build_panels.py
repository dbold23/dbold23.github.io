#!/usr/bin/env python3
"""Generate the Research panel templates in index.html.

Each panel is laid out like a short paper: a title block with a byline, an
abstract, numbered figures carrying the visual weight, and numbered sections
whose prose stays folded until asked for.

Three kinds, because a lab study, a field season and a teaching program are
not the same document:

  paper    title block, Abstract, numbered Figures, numbered sections, References
  field    a field record: dates/site/hours masthead, numbered Plates, log sections
  program  a program outline: sites and duration masthead, Figures, curriculum

Regenerating overwrites the templates in index.html between the first
<template data-panel> and the last </template>. Edit this file, not the HTML.

Usage: python3 tools/build_panels.py
"""

import html
import re
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from facts import SHARK, REID, RELAY, JUE, HABHUB, FATHOMNET  # noqa: E402

V2 = Path(__file__).resolve().parent.parent
IND = ' ' * 8


def _size(src):
    """Intrinsic size of a figure, so the layout does not settle twice.

    Without it the browser cannot reserve space, every figure counts as being in
    the viewport, and lazy loading degrades to loading everything at once.
    """
    try:
        from PIL import Image
        with Image.open(V2 / src) as im:
            return f' width="{im.width}" height="{im.height}"'
    except Exception:
        return ''


def img(src, alt):
    # Lazy, because a panel is a full-screen document and its figures start well
    # below the fold. Opening one used to fetch and decode every figure it had —
    # a megabyte of PNG on the heavier panels — while the morph was still
    # animating, which is what made some bubbles feel slow to open and others not.
    return (f'<img src="{html.escape(src)}" alt="{html.escape(alt)}"{_size(src)} '
            f'loading="lazy" decoding="async">')


def _clip_size(stem, fallback=(512, 288)):
    """Real pixel size of a clip, so the plate reserves the right box.

    The clips are not all one shape: the field footage is 16:9 and the anchor
    particle filter is a cropped matplotlib panel, so a hard-coded 512x288 would
    have the browser reserve the wrong space and the figure would jump on load.
    """
    src = V2 / 'assets' / f'{stem}.mp4'
    if not src.exists():
        return fallback
    try:
        out = subprocess.run(
            ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
             '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(src)],
            capture_output=True, text=True, check=True).stdout.strip()
        w, h = (int(v) for v in out.split(',')[:2])
        return w, h
    except Exception:
        return fallback


# The keypoint clip both shark panels show. Says which model drew the points, so a
# reader never takes an old model's output for the current one.
POSE_CLIP_NOTE = (' <span class="rp-caption-note">Clip shows the ViTPose keypoint model (v2), '
                  'slowed 3x. Points it cannot see, here the snout and tail outside the frame, '
                  'are left out rather than guessed.</span>')


def video(stem, label):
    w, h = _clip_size(stem)
    return (f'<video class="lazy-video" muted loop playsinline preload="none" '
            f'width="{w}" height="{h}" aria-label="{html.escape(label)}">'
            f'<source src="assets/{stem}.webm" type="video/webm">'
            f'<source src="assets/{stem}.mp4" type="video/mp4"></video>')


def strip(items):
    """A row of whole photographs of one animal, each with its date underneath."""
    return ('<div class="rp-strip">' + ''.join(
        f'<div>{img(src, alt)}<span>{label}</span></div>' for src, alt, label in items) + '</div>')


def reel(path, label):
    """An mp4-only clip with a poster, for the TerraMesh reels.

    They live under assets/terramesh/ with a -poster.avif beside each. H.264
    goes first because it came out smaller than VP9 for most of these reels;
    the VP9 copy is there for browsers without H.264.
    """
    src = V2 / f'{path}.mp4'
    w, h = (512, 288)
    if src.exists():
        try:
            out = subprocess.run(
                ['ffprobe', '-v', 'error', '-select_streams', 'v:0',
                 '-show_entries', 'stream=width,height', '-of', 'csv=p=0', str(src)],
                capture_output=True, text=True, check=True).stdout.strip()
            w, h = (int(v) for v in out.split(',')[:2])
        except Exception:
            pass
    return (f'<video class="lazy-video" muted loop playsinline preload="none" '
            f'width="{w}" height="{h}" poster="{path}-poster.avif" aria-label="{html.escape(label)}">'
            f'<source src="{path}.mp4" type="video/mp4">'
            f'<source src="{path}.webm" type="video/webm"></video>')


PANELS = [
    {
        'key': 'shark',
        'kind': 'paper',
        'cover': 'assets/title background of Summer symposium talk about ml for dorsal mounted cameras on sharks.avif',
        'org': 'Ocean Predator Ecology Lab, CSUMB',
        'title': 'White Shark Ecology &amp; Telemetry',
        'byline': 'Mentor: Dr. Salvador Jorgensen',
        'dateline': 'Spring 2023 – Present &middot; Monterey Bay, California',
        'abstract': f'The lab has filmed white sharks at {SHARK["sites"]} from {SHARK["corpus_years"]}: {SHARK["videos"]} videos of animals that can be recognized one by one. I build the tools that turn that footage into measurements of body shape, scars and movement, and I help tag and film the sharks that add to it.',
        'sections': [
            {
                'title': 'Finding the body in every frame',
                'body': [f'A {SHARK["pose_model"]} model places {SHARK["pose_keypoints"]} points on the shark, from snout to tail tip',
                         f'On 114 test frames of 23 sharks it never trained on, {SHARK["pose_pck"]} of points land within a tenth of the shark’s size ({SHARK["pose_pck_label"]}), and 74.7% within a twentieth'],
                'figure': (video('shark-pose-vitpose', 'Automated keypoint tracking on a swimming white shark'),
                           'The model tracking a white shark.' + POSE_CLIP_NOTE),
            },
            {
                'title': 'A 3D white shark that bends like one',
                'body': ['A rigged 3D white shark whose proportions, stiffness and stroke come from published measurements where they exist. Its swimming is a model, not a recording of a real shark',
                         'Fitting it to video is how we hope to read body shape without touching the animal. The shape is not yet repeatable enough from one clip to the next, so we do not report body condition from it',
                         'Turn it around yourself in the <a href="elasmo/?animal=white-shark">Elasmo Viewer</a>',
                         'The next check is a shark that is both filmed and measured by hand, expected in spring 2027'],
                'figure': (video('white-shark-rig', 'The 3D white shark model with its skeleton of joints showing'),
                           'The rig. Shark mesh: <a href="https://sketchfab.com/DigitalLife3D" target="_blank" rel="noopener">DigitalLife3D</a>, Model 92A, CC BY-NC 4.0.'),
            },
            {
                'title': 'Reading scars',
                'body': ['Shark Scar Annotator, which I built, is where students mark each scar’s type, color and place on a 3D shark',
                         '1,738 encounters have been scored so far, 622 of them by two or more people, so we can measure how often readers agree',
                         'Scar types follow the key in <a href="https://doi.org/10.3389/fmars.2025.1520348" target="_blank" rel="noopener">Anderson et al. 2025</a>'],
                'figure': (video('scar-school', 'Scar marks forming and healing on a 3D white shark'),
                           'Scar school, the trainer students use before they score real footage. The marks are drawn on a 3D model.'),
            },
            {
                'title': 'Field methods',
                'body': ['Tagging from small vessels: approach, tag placement, recovery',
                         'Fin-mounted camera and sensor packages, put on and recovered',
                         'Photo identification for a catalog that spans years'],
                'figure': (video('shark-tagging', 'Shark tagging operation from a small vessel'),
                           'Tagging from a small vessel.'),
            },
        ],
        'tags': ['White Sharks', 'Biologging', 'Photo-ID', 'Morphometrics', '3D Modeling'],
        'crosslink': ('Implementations', [
            ('folder-shark-morpho', 'Technology / shark-morphometrics'),
            ('folder-shark-annotator', 'Technology / shark-annotator'),
            ('folder-shark-rag', 'Technology / shark-rag'),
        ]),
        'refs_title': 'Presentations',
        'presentations': [
            ('NEPSS: White Shark Morphometric Analysis', 'March 2026',
             'https://docs.google.com/presentation/d/1RixGeBlvak6r11nb0_x9OVpqSQp9bETEBU7nq7u_YXo/embed?start=false&loop=false&delayms=3000',
             'NEPSS presentation: White Shark Morphometric Analysis'),
            ('WSN Poster: Assessing White Shark Body Condition', 'November 2025',
             'https://drive.google.com/file/d/1SJLMesyUPDkBSq0p2w1uBO23hmrfeWPv/preview',
             'WSN poster: Assessing White Shark Body Condition'),
            ('UROC Summer Showcase: Classifying White Shark Behaviors from Sensor Packages', 'Summer 2025',
             'https://docs.google.com/presentation/d/1W2EyKdI_vG46YGaLpdTB3HNlWjwZ71BhstlxmWGtZBM/embed?start=false&loop=false&delayms=3000',
             'UROC Summer Showcase: Classifying White Shark Behaviors from Sensor Packages'),
            ('CSUMB Spring Showcase: From Fins to Frames', 'Spring 2025',
             'https://drive.google.com/file/d/1tV3LgY9yx_AOt7AhUtrNvRmsAmwc17qx/preview',
             'CSUMB Spring Showcase: From Fins to Frames'),
        ],
    },

    {
        'key': 'fathomnet',
        'kind': 'paper',
        'org': 'Monterey Bay Aquarium Research Institute',
        'title': 'FathomNet',
        'byline': 'Summer Intern, Bioinspiration Lab',
        'dateline': 'June – August 2026 &middot; Moss Landing, California',
        'abstract': 'FathomNet is the open image database the deep-sea machine learning community trains on. It stores bounding boxes, which say where an animal is but not what shape it is. Over one summer I built a working prototype that lets it hold points and segmentation masks, then turned existing boxes into masks, first with SAM 2.1 and then in a full run with SAM 3. Every mask is graded rather than accepted, with rejects held back under an explicit deferred count so the accept rate cannot be quietly inflated.',
        'sections': [
            {
                'title': 'What came out of it',
                'body': [f'The prototype takes annotation geometry from boxes only to points and COCO compressed-RLE masks, across the data model, the REST API and the Python client',
                         f'The RLE codec is ported to Java under {FATHOMNET["rle_tests"]} round-trip tests, so masks from SAM or any COCO tool survive the trip byte for byte with no new server dependency',
                         f'{FATHOMNET["mask_model"]} turned existing boxes into {FATHOMNET["masks"]} graded masks, {FATHOMNET["auto_accepted"]} of them accepted automatically, followed by a full run with {FATHOMNET["full_run"]}',
                         f'Every mask is scored and tiered into {FATHOMNET["grading_tiers"]}, with rejects held under an explicit deferred count so the accept rate cannot be quietly inflated',
                         f'Exports carry the new geometry across {FATHOMNET["export_formats"]} with per-record license propagation'],
                'figure': (img('assets/panels/fathomnet-masks.avif',
                               'A deep-sea frame with segmentation masks over a crinoid and neighboring animals'),
                           'The output: an animal described by its outline rather than by a rectangle.'),
            },
        ],
        'closing_figure': (img('assets/panels/mbari-presentation.avif',
                               'Presenting the summer internship work from the podium at MBARI, with the FathomNet database on screen'),
                           'Presenting the summer’s work at MBARI, August 2026.'),
        'tags': ['FathomNet', 'Segmentation', 'Open Data', 'Deep Sea Imagery'],
        'crosslink': ('The schema and the orchestrator', [('folder-mbari', 'Technology / MBARI')]),
        'refs_title': 'Talk &amp; paper',
        'refs_html': (
            '<video class="rp-talk" controls preload="none" playsinline width="1114" height="720"\n'
            '       poster="assets/mbari-final-presentation.jpg"\n'
            '       aria-label="Recording of the final internship talk at MBARI, Accelerating Data Ingestion into the FathomNet Database">\n'
            '    <source src="assets/mbari-final-presentation.mp4" type="video/mp4">\n'
            '</video>\n'
            '<a class="rp-link" href="https://www.mbari.org/wp-content/uploads/Sambold_Daniel.pdf" target="_blank" rel="noopener">Read the paper</a>'
        ),
    },

    {
        'key': 'anchor',
        'kind': 'paper',
        'cover': 'assets/panels/anchor-track-map.avif',
        'org': 'Jorgensen Lab, CSUMB',
        'title': 'anchor: Biologging Trajectory Reconstruction',
        'byline': 'Lead Developer &middot; co-developed with D. Moran',
        'dateline': 'May 2026 – Present &middot; CSUMB',
        'abstract': 'GPS does not work underwater, so a shark’s path between surfacings has to be worked out from its tag: which way it pointed, how fast it swam, how deep it was. Small errors add up and the path drifts. anchor rebuilds the track from those signals, and most of my work is finding out how far it can be trusted.',
        'sections': [
            {
                'title': 'What the tag feels',
                'body': ['A tag on the fin records acceleration, magnetic field and depth many times a second',
                         'Tailbeat, pitch and heading come out of those signals, and each step of the path is built from them'],
                'figure': (video('leopard-tag', 'A 3D leopard shark swimming over an estuary floor with an orange tag on its fin'),
                           'Animation of a tagged leopard shark. The shark and its motion are simulated.'),
            },
            {
                'title': 'Many guesses instead of one',
                'body': ['Thousands of possible tracks run side by side, and the ones that cross land die out',
                         'What is left is a cloud of places the animal could be. The cloud is still too sure of itself: in simulation its 95% region held the true position only 24% of the time'],
                'figure': (video('particle-filter', 'A cloud of possible positions splitting in two where a channel forks, one arm 2 m deep and the other 8 m'),
                           'Illustration of the method, not a real track.'),
            },
            {
                'title': 'Elkhorn Slough',
                'wide': True,
                'body': ['A particle filter and a backward smoother, with the shoreline as a wall',
                         'No tagged animal here has had independent position fixes, so how far off this track is has not been measured',
                         'Tracks export as CF-1.8 NetCDF, Movebank and GeoJSON'],
                'figure': (video('anchor-track-filter',
                                 'The particle filter running over Elkhorn Slough: a cloud of candidate positions moving down the channel while the estimated track is drawn behind it'),
                           'Four thousand candidate positions moving down Elkhorn Slough, checked against the shoreline at every step. The red line is the estimated track, not checked against a known position.'),
            },
            {
                'title': 'What still limits it',
                'body': ['In simulation, with everything else perfect, the track is still about 26 m off',
                         'On the one real animal tested so far, none of our corrections predicted the dives we held back. Better calibration is the current work'],
                'figure': (img('assets/panels/anchor-track-diagnostics.avif',
                               'Diagnostic panels from a reconstructed track: drift over time, tilt-compensated heading, and speed colored by behavior state'),
                           'Checks made for every deployment: drift over time, heading, and speed colored by behavior.'),
            },
        ],
        'tags': ['Biologging', 'Dead Reckoning', 'Particle Filtering', 'Behavior Classification'],
        'crosslink': ('Interchange formats and the smoother', [('folder-anchor', 'Technology / anchor')]),
    },

    {
        'key': 'porpoise',
        'kind': 'paper',
        'cover': 'assets/panels/porpoise-animal.avif',
        'cover_pos': '50% 28%',
        'org': 'Independent, with Jorgensen Lab and partner catalogs',
        'title': 'Individual Re-Identification Across Species',
        'byline': 'Design and evaluation',
        'dateline': '2025 – Present &middot; Monterey Bay',
        'abstract': 'Have we seen this animal before? If a photo can answer that, a sighting becomes a resighting and a population can be counted without tagging anyone. Each species carries its name somewhere different: a whale shark in its spots, a white shark in the back edge of its fin, a porpoise in its fin’s shape and scars. I work on all of them.',
        'sections': [
            {
                'title': 'Whale sharks, by their spots',
                'wide': True,
                'body': ['The spots behind the gills last for years, so matching two photos means finding the same spots in both',
                         'This is the public <em>Whale Shark ID</em> set from Ningaloo Marine Park, photographed by divers and tour boats, so anyone can repeat the test'],
                'figure': (strip([(f'assets/panels/whale-shark-{y}.avif', f'The same whale shark at Ningaloo in {y}', d) for y, d in
                                  ((2014, 'July 2014'), (2015, 'June 2015'), (2016, 'June 2016'), (2017, 'June 2017'), (2019, 'September 2019'))]),
                           'One whale shark over five years. Photos: Whale Shark ID dataset, Wild Me and <a href="https://lila.science/datasets/whale-shark-id" target="_blank" rel="noopener">LILA</a>; Holmberg, Norman &amp; Arzoumanian 2009. Photographers are credited on each photo.'),
            },
            {
                'title': 'Matching spot to spot',
                'wide': True,
                'body': ['LightGlue, a published matcher, puts the right shark first for 84% of photos taken a year or more apart (274 photos of 34 sharks, each against a 63-shark lineup). The best simple method we tried got 44%',
                         'It is not safe to run alone: left to link photos by itself, it joined 8 of 474 to the wrong shark in a test where each photo\u2019s own shark had been taken out of the catalog. A person confirms every match'],
                'figure': (video('reid-whale-shark-match', 'Two patterns of dots on a dark background, joined by lines where the matcher found the same spot'),
                           'Lines join spots the matcher found in both photos of the same shark.'),
            },
            {
                'title': 'Harbor porpoise, by fin shape',
                'body': [f'{REID["porpoise_individuals"]} known animals in {REID["porpoise_images"]} photos. The program finds the fin, then compares its shape and scars to the catalog',
                         f'Trained on photos up to 2022 and tested on 2023 onward, it names the right animal first {REID["porpoise_temporal_rank1"]} of the time and puts it in the top five {REID["porpoise_temporal_rank5"]}'],
                'figure': (img('assets/panels/porpoise-animal.avif',
                               'A harbor porpoise surfacing, its small triangular dorsal fin clear of the water'),
                           'A harbor porpoise at the surface, up for about a second.'),
            },
            {
                'title': 'The test decides the score',
                'body': [f'The same porpoise model scores {REID["porpoise_loo_rank1"]} when it is tested on photos it also trained on, and {REID["porpoise_temporal_rank1"]} on later years. Only the second one describes real fieldwork',
                         'That is why the whale shark and porpoise scores here come from photos taken in different years'],
                'figure': (img('assets/panels/reid-two-tests.avif',
                               'Bars: tested on later years, 30.5% first guess and 57.4% top five; tested on photos it trained on, 93.0% and 98.3%'),
                           'One porpoise model, two ways of testing it.'),
            },
            {
                'title': 'White sharks and sevengills',
                'body': ['White sharks are told apart by the notched back edge of the dorsal fin. A matcher for sharks it has never seen is in progress',
                         f'Broadnose sevengills (<em>{REID["sevengill_species"]}</em>) carry freckles, matched as a pattern of spots. {REID["sevengill_images"]} images are cataloged and {REID["sevengill_labelled_individuals"]} animals labeled so far',
                         'The hard part for every species is an animal that is not in the catalog yet: the program has to say “new” instead of naming its closest look-alike'],
                'figure': (img('assets/panels/white-shark-fin.avif',
                               'Close view of a white shark dorsal fin from the side, with a line joining its tip and its base'),
                           'A white shark&rsquo;s dorsal fin. The points and lines are from our pose model.'),
            },
        ],
        'tags': ['Re-Identification', 'Local Feature Matching', 'Photo-ID', 'Mark-Recapture', 'Open-Set'],
        'crosslink': ('The pipeline and the catalog', [('folder-porpoise-id', 'Technology / porpoise-fin-id')]),
    },
    {
        'key': 'aquaculture',
        'cover_pos': '50% 76%',
        'kind': 'paper',
        'org': 'Aquaculture Lab, Moss Landing Marine Laboratories',
        'title': 'Sustainable Urchin Aquaculture',
        'byline': 'Lead Technician &middot; Mentor: Dr. Luke Gardner',
        'dateline': 'Spring 2024 – Spring 2026 &middot; Moss Landing, California',
        'abstract': 'Purple urchins strip a kelp forest and then sit in the barrens they made, starving, with gonads too small to sell. If you can fatten those animals in tanks, removing them stops being a cost center and starts being a fishery. Two experiments test whether that works, run end to end from hypothesis through manuscript. Related work looks at eelgrass (<em>Zostera marina</em>) as a cornerstone for California aquaculture and blue carbon.',
        'lead': (img('assets/panels/aquaculture-facility.avif',
                      'The aquaculture facility at Moss Landing, between two rows of culture tanks'),
                 'The facility at Moss Landing. Both experiments run down these two rows.'),
        'sections': [
            {
                'title': 'Experiment one: stocking density',
                'body': ['How many urchins can share a tank before gonad development and survival suffer? The answer sets the economics of the whole idea.'],
                'figure': (img('assets/panels/urchin-tank.avif', 'Overhead view of a purple urchin culture tank'),
                           'A density treatment tank. Every animal in it is a data point on survival and gonad index.'),
            },
            {
                'title': 'Experiment two: finishing feed',
                'body': ['Whether a short finishing diet can push roe from starved to market grade, assessed by Texture Profile Analysis alongside carotenoid application and pellet processing.'],
                'figure': (img('assets/panels/urchin-dissection.avif', 'The lab team dissecting urchins to assess gonad development'),
                           'Dissection and gonad scoring, the measurement the whole experiment turns on.'),
            },
            {
                'title': 'Why there are so many urchins',
                'wide': True,
                'body': ['Around the 2014–2016 marine heatwave, kelp around Monterey collapsed and purple urchins (<em>Strongylocentrotus purpuratus</em>) multiplied',
                         'Ours were collected from a barren at Lovers Point, where they had grazed the kelp down'],
                'figure': (img('assets/panels/urchin-region.avif', 'Map of purple urchin density around Monterey in 2025, and a chart of kelp canopy falling as urchin density rises from 2001 to 2025'),
                           'Urchin density in 2025, and kelp against urchins since 2001. Data: Reef Check California; <a href="https://kelpwatch.org" target="_blank" rel="noopener">Kelpwatch</a> and the Environmental Data Initiative. Coastline &copy; OpenStreetMap contributors. Satellite image: Esri, Maxar.'),
            },
        ],
        'publications': [
            'Sambold, D., &amp; Gardner, L. Effects of Stocking Density on Gonad Development and Survival in Purple Sea Urchin (<em>Strongylocentrotus purpuratus</em>) Aquaculture. <em>In prep.</em>',
            'Sambold, D., &amp; Gardner, L. Examining Finishing Feed Applications for Purple Urchin (<em>Strongylocentrotus purpuratus</em>) Roe Enhancement. <em>In prep.</em>',
        ],
        'tags': ['Aquaculture', 'Kelp Restoration', 'TPA Analysis', 'Blue Carbon'],
        'refs_title': 'Presentations',
        'presentations': [
            ('Aquaculture America: Carotenoid Application &amp; Pellet Processing', 'February 2026',
             'https://docs.google.com/presentation/d/1Nwos3ypT35YX3H3rUV2GQ7u2_vwrguo2jR4b6yTR0O8/embed?start=false&loop=false&delayms=3000',
             'Aquaculture America: Optimizing Urchin Aquaculture, Carotenoid Application and Pellet Processing'),
            ('Aquaculture America: Finishing Feed for Roe Enhancement', 'February 2026',
             'https://docs.google.com/presentation/d/1t-dCpJUjdFiUsrBt20CfH7SAqe_diBm5zpX82PWTItE/embed?start=false&loop=false&delayms=3000',
             'Aquaculture America: Examining Finishing Feed Applications for Purple Urchin Roe Enhancement'),
            ('Eelgrass: A Cornerstone for California Aquaculture &amp; Blue Carbon', 'Spring 2025',
             'https://drive.google.com/file/d/1OeJPpiUWOLWpTIKoe0ZOAYprLbZe2TdC/preview',
             'Eelgrass, Zostera marina: A Cornerstone for California Aquaculture and Blue Carbon'),
        ],
    },

    {
        'key': 'jue',
        'cover_tone': 'data',
        'cover': 'assets/panels/tecan-degradation-ranking.avif',
        'kind': 'paper',
        'org': 'Jue Lab, CSUMB',
        'title': 'Microbial Bioremediation',
        'byline': 'Research Assistant &middot; Mentor: Dr. Nathaniel Jue',
        'dateline': 'Spring 2025 – Spring 2026 &middot; CSUMB',
        'abstract': f'Some bacteria can live on pesticides. Finding them starts with growth: put each strain in with a pesticide, and see whether it grows. I built the analysis for {JUE["strains"]} strains and seven pesticides, and most of the work was deciding which growth curves could be believed.',
        'sections': [
            {
                'title': 'The experiment',
                'body': [f'{JUE["strains"]} bacterial isolates against bifenthrin, permethrin, lambda-cyhalothrin, malathion, diazinon, imidacloprid and flupyradifurone',
                         f'{JUE["curves"]} averaged growth curves from {JUE["groups"]} groups of runs, read on a TECAN plate reader'],
                'figure': (img('assets/panels/jue-doses.avif', 'Bars of test dose for seven pesticides: permethrin 100, bifenthrin, lambda-cyhalothrin and malathion 50, diazinon, imidacloprid and flupyradifurone 20 milligrams per liter'),
                           'The seven pesticides and the dose each was tested at.'),
            },
            {
                'title': 'Checking the checker',
                'body': [f'A program grades each curve. On {JUE["validation_curves"]} synthetic curves with known answers it was right on {JUE["validation_accuracy"]} of the {JUE["decidable_curves"]} that can fairly be decided, and it agreed with a person on {JUE["manual_agreement"]} real ones',
                         'That person was not blind to the program\u2019s earlier grades, so the real curves are the weaker test',
                         'Fewer than half of the real curves were clean enough to use'],
                'figure': (img('assets/panels/jue-checker.avif', 'Two bars: the program graded 87.6% of 960 synthetic curves correctly and agreed with a person on 74 of 85 real curves'),
                           'How often the program matched the known answer, and how often it agreed with a person.'),
            },
            {
                'title': 'Which strains to test next',
                'body': ['On our 2026 poster the strongest candidate was a strain named FLUPC8, grown on flupyradifurone. It is a single result and needs repeating',
                         'Growth shows that a strain tolerates or uses a pesticide. Proving it breaks the chemical down takes LC-MS, which is the next step',
                         'Doses ran from 20 to 100 mg/L, so strains on different pesticides cannot be ranked against each other fairly yet'],
                'figure': (img('assets/panels/tecan-degradation-ranking.avif',
                               'Twenty candidate strains ranked by a growth-based score, with confidence intervals, colored by pesticide'),
                           'Top twenty strain and pesticide pairs by a score built from growth. The score does not measure breakdown directly.'),
            },
        ],
        'tags': ['Bioremediation', 'Growth Kinetics', 'Bayesian Modeling'],
        'crosslink': ('Implementation', [('folder-jue', 'Technology / Jue-Lab')]),
    },

    {
        'key': 'relay',
        'cover_pos': '50% 45%',
        'kind': 'program',
        'org': 'Galápagos &amp; California',
        'title': 'Low-Cost VHF Relay Stations',
        'byline': 'Design, field deployment, and training',
        'dateline': '2024 – Present',
        'record': [
            ('Sites', f'{RELAY["sites"]}'),
            ('Listens for', 'VHF wildlife tags, 151 MHz'),
            ('Detector', f'Confirms a tag at {RELAY["snr"]} in simulated noise, {RELAY["gain_db"]} fainter than the first version'),
            ('Core electronics', f'{RELAY["core_cost"]} for the Raspberry Pi, radio and cellular board, before antenna, power and case'),
        ],
        'abstract': f'A low-cost, open {RELAY["band"]} receiver that listens for radio-tagged animals without anyone standing there with an antenna. I designed and built the stations and their detector, deployed them in the Galápagos and California, and taught local teams to build and repair their own. In 2026 I rewrote the detector: in simulated noise it confirms tags {RELAY["gain_db"]} fainter than the first version.',
        'sections': [
            {
                'title': 'What the station is',
                'body': [f'Raspberry Pi 5, RTL-SDR Blog V4 and a SIM7028 NB-IoT modem behind a {RELAY["antenna"]} antenna, logging {RELAY["band"]} wildlife tags and relaying over cellular',
                         f'An auto-calibration sweep tunes SDR gain across {RELAY["gain_sweep"]} on boot, so a station is set up for its site rather than for a bench',
                         'A watchdog daemon checks system health every 60 seconds, because a station that fails quietly is worse than no station'],
                'figure': (img('assets/relay-station-sunset.avif', 'A radio tag held over a coastal marsh at sunset'),
                           'One of the radio tags the stations listen for.'),
            },
            {
                'title': 'Deployments',
                'body': ['Galápagos: marine species tracking with local researchers',
                         'California: expanding a VHF telemetry network across multiple coastal sites statewide'],
                'figure': (video('relay-node-modular', 'One enclosure set up three ways: tag listener, environmental logger and gateway'),
                           'The next station: one enclosure set up as a tag listener, an environmental logger or a gateway. This is the CAD design, not a photo; it has not been built yet.'),
            },
            {
                'title': 'Tuning in the field',
                'body': ['Antenna geometry and gain measured on site rather than assumed, because a station is only as good as the day it was set up'],
                'figure': (video('relay-node-exploded', 'The compact solar node coming apart into its labelled parts'),
                           'Inside the compact solar node design: solar panel, LoRa antenna, Pi Zero, radio, filter and battery. CAD, not yet built.'),
            },
            {
                'title': 'What it detects',
                'body': [f'A matched filter for each tag, then a fold at the tag’s beep period, so a tag too faint to see in one beep still shows up over many',
                         f'In simulated noise it confirms a tag at {RELAY["snr"]} signal to noise, against +9 dB for the first version. A field range walk is still to be scored'],
                'figure': (img('assets/relay-tag-signal.avif',
                               'Spectrogram and power trace of a radio tag beeping every 1.078 seconds'),
                           'Six seconds of a real tag on the bench: a short beep every 1.078 s.'),
            },
            {
                'title': 'Teaching it out',
                'body': ['Students assemble a full station end to end, from bare board to a unit logging tags in the field, then site it and maintain it',
                         'Local teams learn to repair and rebuild a station from its parts, so it keeps running after we leave'],
                'figure': (img('assets/me with a shark tag and antena.avif', 'Holding a shark tag and a VHF receiving antenna in the field'),
                           'A shark tag and the handheld antenna used to track one.'),
            },
        ],
        'tags': ['VHF Telemetry', 'Field Instrumentation', 'Galápagos', 'Training'],
        'crosslink': ('Build it yourself', [('folder-relay', 'Technology / relay-station')]),
        'refs_title': 'Program overview',
        'presentations': [
            (None, None,
             'https://docs.google.com/presentation/d/1Ghkgao_iwUbkBy0n7kmHcbhW50ed88gM/embed?start=false&loop=false&delayms=3000',
             'Relay Station Training Program overview'),
        ],
    },

    {
        'key': 'southafrica',
        'kind': 'field',
        'org': 'South African coastal waters',
        'title': 'Research &amp; Diver Development Program',
        'byline': 'Survey diver and vessel crew',
        'dateline': 'July – August 2024',
        'record': [
            ('Dates', 'July – August 2024'),
            ('Location', 'South African coastal waters'),
            ('Logged', '31 hours of scientific diving'),
            ('Role', 'Survey diver and vessel crew'),
        ],
        'abstract': 'Six weeks of survey dives and boat work on the South African coast, from nudibranch counts to baited cameras.',
        'lead': (img('assets/On a boat in SA.avif', 'Working on a research boat off the South African coast'),
                 'On the research boat off the South African coast.'),
        'sections': [
            {
                'title': 'Subtidal surveys',
                'body': ['Nudibranch population surveys and species identification dives',
                         'Quadrat-based invertebrate counts',
                         'Swell shark egg casing measurement and analysis'],
                'figure': (img('assets/panels/sa-divegear.avif', 'In dive gear on the boat before a survey dive'),
                           'Kitted up before a survey dive.'),
            },
            {
                'title': 'Video &amp; sampling',
                'body': ['BRUV (baited remote underwater video) camera deployments',
                         'Microplastic sampling in coastal waters',
                         'Fish dissections and specimen work'],
                'figure': (img('assets/Me sampling for microplastics in SA.avif', 'Sampling coastal water for microplastics'),
                           'Microplastic sampling from the surface.'),
            },
            {
                'title': 'Vessel operations',
                'body': ['Docking, loading, anchoring, and navigation',
                         'Equipment deployment and recovery at sea'],
                'figure': (img('assets/Me doing trapping.avif', 'Setting traps during field sampling'),
                           'Setting traps.'),
            },
        ],
        'tags': ['Field Work', 'BRUV', 'Subtidal Ecology', 'Scientific Diving'],
    },

    {
        'key': 'fieldops',
        'cover': 'assets/panels/fieldops.avif',
        'kind': 'field',
        'org': 'California &amp; Baja California, Mexico',
        'title': 'Field Operations &amp; Scientific Diving',
        'byline': '',
        'dateline': '2024 – Present',
        'record': [
            ('Certifications', 'NAUI Divemaster, AAUS Scientific Diver, MOTC Vessel Operator'),
            ('Logged dives', '143'),
            ('Range', 'California and Baja California, Mexico'),
            ('Also', 'CITI certified, Responsible Conduct of Research'),
        ],
        'abstract': 'Diving and boat work across California and Baja: kelp surveys, transects, tagging trips and keeping other divers safe.',
        'lead': (img('assets/panels/portrait-ocean.avif', 'On the coast between dives'),
                 'On the coast between dives.'),
        'sections': [
            {
                'title': 'Own dive study',
                'body': ['Designed and conducted “Thermal Thresholds: The Role of Temperature Fluctuations in Shaping Kelp Forest Health at San Carlos Beach, Monterey, CA” as the research component of AAUS certification.'],
                'figure': (img('assets/panels/fieldops.avif', 'Working a survey dive in a California kelp forest'),
                           'Kelp forest survey work at San Carlos Beach.'),
            },
            {
                'title': 'Operational work',
                'body': ['Kelp canopy surveys and species identification transects across California and Baja',
                         'Dive planning and safety oversight for other people’s field days, not only my own'],
                'figure': (img('assets/panels/scripps.avif', 'Coastal research site at La Jolla'),
                           'Working coastline in southern California.'),
            },
        ],
        'quote': 'From kelp canopy surveys to offshore tagging operations, every day on the water has reinforced the same lesson: marine field research is where assumptions meet reality. The ocean does not care about your methods section. It demands adaptability, teamwork, and respect for the unpredictable.',
        'tags': ['Scientific Diving', 'Vessel Operations', 'Kelp Forests'],
    },

    # TerraMesh's reels come from the TerraMesh Instagram renderer, built on
    # open satellite data. Public
    # wording follows the project: Gaia is a "planetary data interpreter".
    {
        'key': 'terramesh',
        'kind': 'program',
        'cover': 'assets/terramesh/cover-valley.avif',
        'cover_tone': 'data',
        'org': 'TerraMesh',
        'title': 'A Field Instrument for a Living Planet',
        'byline': 'Founder and lead developer',
        'dateline': '2026 – Present',
        'record': [
            ('Platform', 'an iPhone app, a Mac station and a public web layer'),
            ('Missions', 'biodiversity, geology, ocean and sky, surveyed together'),
            ('Gaia benchmark', 'map error 0.273 against 0.298 for random visits, on a synthetic region'),
            ('Status', 'each feature ships switched off and turns on after a field test proves it'),
        ],
        'abstract': 'Most citizen science collects whatever people happen to send and maps it afterwards. TerraMesh turns that around. Its interpreter, Gaia, keeps a map of its own doubt, the fog over each place, and asks people for the one visit that would clear the most of it. People walk, look, listen and scan with a phone, and every minute of effort is counted, so a species not found means something too.',
        'sections': [
            {
                'title': 'Fog is what we don’t know yet',
                'body': ['Every place and species carries an honest interval, which widens again as its records grow old',
                         'Absence is reported as effort: “we looked and listened for 20 minutes; if a wren were here, we’d have found it 8 times in 10”',
                         'Only minutes in which the phone or the person could actually have found something are counted'],
                'figure': (reel('assets/terramesh/fog', 'Fog lifts off a satellite view of a valley where people have walked, then slowly returns'),
                           'Fog lifts where people have looked and regrows as the records age, over Sentinel-2 imagery and a Copernicus elevation model.'),
            },
            {
                'title': 'Walk a place',
                'body': ['The map is a mesh of hexagonal tiles; a walk records what lives there and exactly where the person looked',
                         'Public outputs use coarse tiles, never exact points, and sensitive species and private places never appear at all',
                         'A record reaches research grade only when two or more people review it and more than two thirds agree. The phone’s suggestion never counts.'],
                'figure': (reel('assets/terramesh/walk', 'A walker crosses a hexagonal map, clearing the fog over each tile it passes'),
                           'A walk, tile by tile.'),
            },
            {
                'title': 'A planetary data interpreter',
                'body': ['Gaia is plain, deterministic statistics on saved records, not a chatbot: the same records always give the same numbers',
                         'It picks each next visit by expected information gain, priced under the forecast weather and tide, inside hard safety and privacy rules',
                         'Every ask is a forecast locked before the visit and scored after it, and the person who went sees whether Gaia was right'],
                'figure': (reel('assets/terramesh/gaia', 'The Earth rendered from satellite data, wrapped in a mesh of tiles, with cloud and wind layers passing over it'),
                           'The whole planet as one shared state, layer by layer: life, water, air and rock. Sentinel-2, Copernicus DEM and NOAA GFS.'),
            },
            {
                'title': 'One place, every sphere',
                'body': ['Photos named on the phone by BioCLIP and confirmed by a person; sound clips around Perch and BirdNET detections, never speech',
                         '3D scans from LiDAR and ARKit, rebuilt on the station with COLMAP and scaled by printed AprilTag cubes',
                         'Records leave in Darwin Core with effort and absence, built for GBIF'],
                'figure': (reel('assets/terramesh/scene-bio', 'A golden-hour trail through dry grass, where a patch of poppies is picked out and named'),
                           'The biodiversity mission, as drawn for TerraMesh’s reels in hand-written WebGL.'),
            },
        ],
        'tags': ['Citizen Science', 'Bayesian Occupancy', 'iOS', 'Photogrammetry', 'Privacy'],
        'crosslink': ('See it move', [('folder-terramesh', 'Technology / TerraMesh')]),
    },
]

def cover_for(p):
    """The photograph behind the title block.

    Defaults to the panel's own first still, which is nearly always the right
    one; a panel sets 'cover' when its opening figure is a video or a chart and
    something better exists in the assets.
    """
    if 'cover' in p:
        return p['cover']
    pool = []
    if p.get('lead'):
        pool.append(p['lead'][0])
    for s in p.get('sections') or []:
        pool.append(s['figure'][0])
    if p.get('closing_figure'):
        pool.append(p['closing_figure'][0])
    for media in pool:
        m = re.search(r'<img src="([^"]+)"', media)
        if m:
            return m.group(1)
    return None


FIG_WORD = {'paper': 'Figure', 'program': 'Figure', 'field': 'Plate'}
ABSTRACT_WORD = {'paper': 'Abstract', 'program': 'The program', 'field': 'Field notes'}


def render(p):
    kind = p['kind']
    fig_word = FIG_WORD[kind]
    L = []
    a = L.append
    a(f'{IND}<template data-panel="{p["key"]}">')
    a(f'{IND}    <article class="rp rp--{kind}">')

    # ---- Title block ----
    cover = cover_for(p)
    tone = ' rp-head--data' if p.get('cover_tone') == 'data' else ''
    a(f'{IND}        <header class="rp-head{"" + tone if cover else " rp-head--plain"}">')
    if cover:
        # Default crop sits high in the frame; a panel overrides it when its
        # own photograph puts the subject somewhere else
        pos = p.get('cover_pos')
        style = f' style="object-position:{pos}"' if pos else ''
        a(f'{IND}            <img class="rp-cover" src="{html.escape(cover)}" alt="" '
          f'aria-hidden="true" decoding="async"{style}>')
    a(f'{IND}            <p class="rp-org">{p["org"]}</p>')
    a(f'{IND}            <h3 class="rp-title">{p["title"]}</h3>')
    if p['byline']:
        a(f'{IND}            <p class="rp-byline">{p["byline"]}</p>')
    a(f'{IND}            <p class="rp-dateline">{p["dateline"]}</p>')
    a(f'{IND}        </header>')

    # ---- Field/program masthead ----
    if p.get('record'):
        a(f'{IND}        <dl class="rp-record">')
        for term, value in p['record']:
            a(f'{IND}            <div><dt>{term}</dt><dd>{value}</dd></div>')
        a(f'{IND}        </dl>')

    # ---- Abstract ----
    a(f'{IND}        <section class="rp-abstract">')
    a(f'{IND}            <h4>{ABSTRACT_WORD[kind]}</h4>')
    a(f'{IND}            <p>{p["abstract"]}</p>')
    a(f'{IND}        </section>')

    n = 0

    # ---- Optional establishing figure ----
    if p.get('lead'):
        media, caption = p['lead']
        n += 1
        a(f'{IND}        <figure class="rp-plate rp-plate--wide">')
        a(f'{IND}            {media}')
        a(f'{IND}            <figcaption><span class="rp-fignum">{fig_word} {n}</span>{caption}</figcaption>')
        a(f'{IND}        </figure>')

    # ---- Optional before/after comparison ----
    if p.get('compare'):
        a(f'{IND}        <div class="rp-compare">')
        for media, caption in p['compare']:
            n += 1
            a(f'{IND}            <figure class="rp-plate">')
            a(f'{IND}                {media}')
            a(f'{IND}                <figcaption><span class="rp-fignum">{fig_word} {n}</span>{caption}</figcaption>')
            a(f'{IND}            </figure>')
        a(f'{IND}        </div>')

    # ---- Numbered sections, each led by its figure ----
    if p['sections']:
        a(f'{IND}        <div class="rp-sections">')
    for i, s in enumerate(p['sections'], start=1):
        media, caption = s['figure']
        n += 1
        # A data figure with axis labels cannot be read at half the band, so a
        # section can ask for the full width and stack its prose underneath
        feature = ' rp-section--feature' if s.get('wide') else ''
        a(f'{IND}            <section class="rp-section{feature}">')
        a(f'{IND}                <figure class="rp-plate">')
        a(f'{IND}                    {media}')
        if caption:
            a(f'{IND}                    <figcaption><span class="rp-fignum">{fig_word} {n}</span>{caption}</figcaption>')
        a(f'{IND}                </figure>')
        # Open: the fold is the section's heading here, not a hiding place
        a(f'{IND}                <details class="rp-fold" open>')
        a(f'{IND}                    <summary><span class="rp-fold-num">{i}</span>'
          f'<span class="rp-fold-title">{s["title"]}</span>'
          f'<span class="rp-fold-chevron" aria-hidden="true"></span></summary>')
        a(f'{IND}                    <div class="rp-fold-body">')
        if len(s['body']) == 1:
            a(f'{IND}                        <p>{s["body"][0]}</p>')
        else:
            a(f'{IND}                        <ul>')
            for b in s['body']:
                a(f'{IND}                            <li>{b}</li>')
            a(f'{IND}                        </ul>')
        a(f'{IND}                    </div>')
        a(f'{IND}                </details>')
        a(f'{IND}            </section>')
    if p['sections']:
        a(f'{IND}        </div>')

    # ---- Closing figure ----
    if p.get('closing_figure'):
        media, caption = p['closing_figure']
        n += 1
        a(f'{IND}        <figure class="rp-plate rp-plate--wide">')
        a(f'{IND}            {media}')
        a(f'{IND}            <figcaption><span class="rp-fignum">{fig_word} {n}</span>{caption}</figcaption>')
        a(f'{IND}        </figure>')

    if p.get('quote'):
        a(f'{IND}        <blockquote class="rp-quote">{p["quote"]}</blockquote>')

    # ---- Publications ----
    if p.get('publications'):
        a(f'{IND}        <section class="rp-block">')
        a(f'{IND}            <h4>Manuscripts in preparation</h4>')
        a(f'{IND}            <ol class="rp-pubs">')
        for pub in p['publications']:
            a(f'{IND}                <li>{pub}</li>')
        a(f'{IND}            </ol>')
        a(f'{IND}        </section>')

    # ---- Talk recording and paper link ----
    if p.get('refs_html'):
        a(f'{IND}        <section class="rp-block">')
        a(f'{IND}            <h4>{p["refs_title"]}</h4>')
        for line in p['refs_html'].split('\n'):
            a(f'{IND}            {line}')
        a(f'{IND}        </section>')

    # ---- Presentations, as a gallery: one large stage, the rest on a strip ----
    if p.get('presentations'):
        # Thumbnails are built by tools/fetch_pres_thumbs.py and named off the
        # panel and the position, so filenames hold as long as this order does
        items = [
            {
                'title': title or '',
                'date': date or '',
                'src': src,
                'label': ifr_title,
                'shot': f'assets/pres/{p["key"]}-{i}.avif',
            }
            for i, (title, date, src, ifr_title) in enumerate(p['presentations'], start=1)
        ]
        lead = items[0]

        a(f'{IND}        <section class="rp-block rp-block--gallery">')
        a(f'{IND}            <h4>{p.get("refs_title", "Presentations")}</h4>')
        a(f'{IND}            <div class="pres-gallery">')
        a(f'{IND}                <div class="pres-stage">')
        # Facade, not the embed itself: four Google frames opening at once
        # throttle the whole page to 15fps, so each one loads on request
        a(f'{IND}                    <button type="button" class="pres-facade" '
          f'data-embed="{lead["src"]}" data-embed-title="{html.escape(lead["label"])}" '
          f'aria-label="Open {html.escape(lead["label"])}">'
          f'<img class="pres-shot" src="{lead["shot"]}" alt="" width="1280" height="720" '
          f'loading="lazy" decoding="async">'
          f'<span class="pres-play" aria-hidden="true"></span>'
          f'<span class="pres-facade-label">Open</span></button>')
        if lead['title']:
            a(f'{IND}                    <p class="pres-caption">'
              f'<span class="pres-caption-title">{lead["title"]}</span>'
              f'<span class="pres-date">{lead["date"]}</span></p>')
        a(f'{IND}                </div>')

        if len(items) > 1:
            a(f'{IND}                <ul class="pres-strip">')
            for n, it in enumerate(items):
                a(f'{IND}                    <li>')
                a(f'{IND}                        <button type="button" '
                  f'class="pres-thumb{" is-active" if n == 0 else ""}" '
                  f'aria-pressed="{"true" if n == 0 else "false"}" '
                  f'data-embed="{it["src"]}" '
                  f'data-embed-title="{html.escape(it["label"])}" '
                  f'data-shot="{it["shot"]}" '
                  f'data-title="{html.escape(it["title"])}" '
                  f'data-date="{html.escape(it["date"])}">'
                  f'<img src="{it["shot"]}" alt="" width="1280" height="720" '
                  f'loading="lazy" decoding="async">'
                  f'<span class="pres-thumb-label">{it["title"] or it["label"]}</span>'
                  f'</button>')
                a(f'{IND}                    </li>')
            a(f'{IND}                </ul>')

        a(f'{IND}            </div>')
        a(f'{IND}        </section>')

    # ---- Footer: tags and cross-links ----
    a(f'{IND}        <div class="rp-tags">')
    for t in p['tags']:
        a(f'{IND}            <span class="tag">{t}</span>')
    a(f'{IND}        </div>')

    if p.get('crosslink'):
        label, links = p['crosslink']
        a(f'{IND}        <p class="rp-crosslink">')
        a(f'{IND}            {label}')
        for folder, text in links:
            a(f'{IND}            <button type="button" class="rp-crosslink-btn" data-goto-tech="{folder}">{text}</button>')
        a(f'{IND}        </p>')

    a(f'{IND}    </article>')
    a(f'{IND}</template>')
    return '\n'.join(L)


def main():
    idx = V2 / 'index.html'
    lines = idx.read_text().split('\n')

    start = next(i for i, l in enumerate(lines) if l.strip().startswith('<template data-panel='))
    end = max(i for i, l in enumerate(lines) if l.strip() == '</template>')
    assert lines[end + 1].strip() == '</section>', lines[end + 1]

    blocks = '\n\n'.join(render(p) for p in PANELS).split('\n')
    out = lines[:start] + blocks + lines[end + 1:]
    idx.write_text('\n'.join(out))
    print(f'rebuilt {len(PANELS)} panels ({len(blocks)} lines); index.html now {len(out)} lines')


if __name__ == '__main__':
    main()
