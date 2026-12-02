# Chapter 13: independent scalar PSI reference

This checks the existing public psi_checked function against standard-library bisect counting and scalar math at the function's recorded interior edges. It also records a separate rational-probability interpolation reference to expose floating-point boundary sensitivity. It does not certify notebook execution, real operational data, model performance or the whole chapter.

Requires Python and NumPy. Download this existing public source unchanged into source/psi_guard.py:
https://github.com/leesang64/ai-course-datasets/blob/10c14e767abf1f83054a1ff86d4d9df000ca9cbf/textbook_extensions/20261202/ch13_psi_guard_v1/psi_guard.py

Create source and evidence subdirectories next to verify_psi_reference.py, then run:

```bash
python verify_psi_reference.py
```

Five fixed synthetic conditions are stored with their full inputs and outputs in psi_reference_verification.json. At recorded edges, histogram counts match and maximum absolute PSI difference is 4.440892098500626e-16. These checks are independent arithmetic validation, not separate Jupyter kernel Run All. The original eight invalid-input tests are not repeated by this verifier.

For reference 0..100 and current values 10,20,...,90, NumPy's recorded edges include 30.000000000000004 and 60.00000000000001. Rounding edges changes count assignments and gives a different PSI. Preserve actual edge values, bins, eps, NumPy version and boundary inclusion policy; do not treat rounded-edge calculations as merely a formatting change.

Existing author educational rights are retained. Inputs are explicit synthetic arrays. No unpublished textbook manuscript, credentials, private paths or personal data are included.
