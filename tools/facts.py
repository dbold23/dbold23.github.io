#!/usr/bin/env python3
"""Single source for every contested quantity on the site.

The site states the same numbers on three surfaces: the Technology file tree, the
Research panels, and the CV. Typing them three times is how the shark pose metric
ended up as 98%, 96% and 0.96 under three different names. Anything here is
imported by build_panels.py and build_cv.py so a correction lands everywhere.

The Technology file tree is the source of truth for measured values, because it
is where the measurement is described alongside its protocol.
"""

# ---------------------------------------------------------------- sharks ----

SHARK = {
    # index.html folder-shark-morpho. Keypoint model: ViTPose-B v2 (Apache-2.0; v1 with
    # visibility training, DARK peak refinement), scored once on
    # the locked test: 110 unique images of 23 animals, none in training. The old "0.96 box mAP50" was a
    # box-detection score from a 72-image YOLO run on an ungrouped split, quoted as if it were
    # the pose result. Never quote the YOLO v3/v4 numbers: their splits leaked.
    'pose_model': 'ViTPose',
    'pose_pck': '92.5%',
    'pose_pck_label': 'PCK@0.1',
    'videos': '4,850',
    'corpus_size': '661 GB',
    'corpus_years': '2012–2025',
    'sites': 'Año Nuevo, Aptos, the Farallon Islands and Point Reyes',
    'site_count': '4',
    'pipeline_stages': '8',
    # Same 16 points in both since the annotator moved to skeleton v2.
    'pose_keypoints': '16',
    'annotator_skeleton_points': '16',
}

# ------------------------------------------------------------- porpoise -----

# Re-identification. One approach, more than one species. Numbers below come from
# marine-cv/porpoise-id/README.md and marine-cv/7Gill/, not from memory.

REID = {
    # --- harbor porpoise, dorsal fin shape: the worked case ---
    'porpoise_individuals': '198',
    'porpoise_images': '2,153',
    'porpoise_sightings': '2,393',
    'porpoise_backbone': 'MegaDescriptor-L-384',
    'porpoise_backbones_evaluated': 'MegaDescriptor-L-384, DINOv2-base and a two-backbone ensemble',
    'porpoise_backbone_note': 'chosen over DINOv2-base and the ensemble on this catalogue',
    # The unbiased evaluation, and the one the README says to quote
    'porpoise_temporal_rank1': '30.5%',
    'porpoise_temporal_rank5': '57.4%',
    'porpoise_temporal_condition': 'train ≤ 2022, test 2023+',
    'porpoise_temporal_config': 'MegaDescriptor with SGD, cosine schedule, scale 64',
    # Kept only because the gallery-size experiment needs it. The project README
    # is explicit that this number is inflated and should not be compared across
    # systems, because the ArcFace head sees the test samples during training.
    'porpoise_loo_rank1': '93.0%',
    'porpoise_loo_rank5': '98.3%',
    'porpoise_loo_condition': '94 individuals with at least 5 sightings',
    'porpoise_caveat': 'dorsal fin shape changes over years, which is what the temporal split exposes',

    # --- broadnose sevengill, spot constellations: same machinery, different signal ---
    'sevengill_species': 'Notorynchus cepedianus',
    'sevengill_signal': 'natural freckling, matched as a spot constellation rather than an outline',
    'sevengill_images': '1,099',
    'sevengill_labelled_individuals': '51',
    'sevengill_tracks': 'a fine-tuned MiewID head-crop embedding, a spot-graph GNN, and ALFRE-ID zero-shot local features',
    'sevengill_lowdata': 'below roughly 1,000 to 2,000 images, local-feature aggregation beats fine-tuned metric learning, so the zero-shot track leads',

    # --- the platform ---
    'platform_scope': 'any patterned marine species, with leopard sharks and eagle rays as the next candidates',
}

# ---------------------------------------------------------------- relay -----

RELAY = {
    # Synthetic noise, ten seeds per point: the old detector confirms a tag at +9 dB, the new
    # chain at -18 dB (10 of 10). -21 dB was 1 of 10, so do not quote it. The old
    # "1,700 ft at 62%" came from eight tests with the previous detector and is off the site.
    # Core electronics, Dec 2026: Pi 5 2GB $77.50 + RTL-SDR V4L $37.95 + SIM7028 HAT $16-18
    # = about $131-134. The lab order list gives 50 + 40 + 40 = $130. "Under $100" is wrong.
    'core_cost': 'about $130',
    'snr': '−18 dB',
    'gain_db': '27 dB',
    'antenna': 'Yagi directional',
    'gain_sweep': '10–49.6 dB',
    'band': 'VHF',               # not acoustic. The tags are VHF.
    'sites': 'the Galápagos and multiple California coastal sites',
}

# ------------------------------------------------------------------ jue -----

JUE = {
    # All reconciled against TECAN_growth_curves/README.md in the project repo.
    # run_full_pipeline.py is the "Master orchestrator (11-step pipeline)"
    # (README.md:110); the old 6 counted analysis stages and skipped the
    # preprocessing, inter-operator and genomic steps either side of them.
    'pipeline_stages': '11',
    # UROC poster: 39 isolates, 7 pesticides, 161 strain x treatment combinations.
    'strains': '39',
    # README.md:62 — "161 averaged curves, 6 groups, 3 operators, 2018-2025".
    # Groups 1-4 are one operator, 5 and 6 are the other two; the old 4 counted
    # only the first operator's.
    'groups': '6',
    'curves': '161',
    'operators': '3',
    # The held-out 99.5% and 98.7% figures were withdrawn when the benchmark was rebuilt.
    # README.md:58 — 480 synthetic + 85 real audited curves are the TRAINING
    # set, at a 70/30 held-out split. The independent validation is a separate
    # 555-curve suite on a different seed (README.md:83). Calling 480 the
    # validation set, as this file used to, swapped the two.
    'train_synthetic': '480',
    'train_real': '85',
    'validation_curves': '1,139',
    'decidable_curves': '960',
    'validation_accuracy': '87.6%',
    'manual_agreement': '74 of 85',
}

# --------------------------------------------------------------- habhub -----

HABHUB = {
    'features': '47',
    'apis': '3 custom REST APIs',
    'dashboards': 'dashboards for growers and public safety',
    'award': '1st Place, NOAA SatHack 2025',
    'award_date': 'October 2025',
    # A talk about HABHub cannot predate the hackathon that produced it
    'esip_date': 'January 2026',
}

# -------------------------------------------------------------- fathomnet ---

FATHOMNET = {
    'migrations': '10',
    'rle_tests': '17',
    'export_formats': 'COCO, YOLO and Pascal VOC',
    'grading_tiers': 'accept, review and reject',
    # The counts are from the SAM 2.1 run. The full SAM 3 run is Dan's word (Dec 2026);
    # its own mask count is not on record here, so do not attach these counts to it.
    'mask_model': 'SAM 2.1',
    'full_run': 'SAM 3',
    'masks': '1.17 million',
    'auto_accepted': '869,377',
}

# ---------------------------------------------------------------- diving ----

FIELD = {
    'logged_dives': '143',
    'sa_hours': '31',
}
