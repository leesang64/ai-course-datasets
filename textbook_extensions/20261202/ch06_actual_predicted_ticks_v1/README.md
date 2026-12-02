# Chapter 6 actual-versus-predicted plot: readable x-axis ticks

This is a display-only correction to an existing public educational plot. No model is fitted and no performance values are generated.

Source SVG: https://github.com/leesang64/ai-course-datasets/blob/4e0529fab2e8e785efec47ed5b633640f13f18b5/textbook_extensions/20261016/ch06/body/results/sec_07_main/ch06_actual_vs_predicted.svg

The Python script removes only xtick_2, xtick_4, xtick_6 and xtick_8. It checks all 180 scatter coordinates/styles and equality of all remaining canonical SVG XML. The diagonal equality line, labels, limits and scale remain unchanged. The five retained labels are 50000, 150000, 250000, 350000 and 450000.

Requires Python, lxml, Pillow and the Inkscape CLI. Run:

```bash
python fix_actual_predicted_ticks.py original.svg output
```

Output PNG is 3720 x 2232 pixels for a 6.2 x 3.72 inch Word insertion (600 dpi). The PNG is preserved in the private verification package pending binary archive readback; the editable SVG and generation script are here. Source numeric units and population are not independently established by this display correction.

The generation script derives from the existing public ch06_residual_ticks_v1 script. Existing author educational rights are retained; this supplement makes no new license claim for unrelated data or unpublished manuscripts. No unpublished manuscript, private paths, credentials or personal data are included.
