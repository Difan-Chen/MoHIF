# MoHIF

Reference implementation of **MoHIF: Training-free multiframe deblurring of underwater mooring chain images via motion-layer high-frequency injection**.

MoHIF reconstructs a single color image from ten frames. It estimates separate fusion weights for the aligned luminance images and their signed deviations from the temporal median. High-frequency detail from the median and the weighted deviations corrects the fused image. The injection gain depends on registration support. No training or model download is required.

## Quick start

Use Python 3.12 in a fresh virtual environment. Install NumPy and headless OpenCV, then run the self-contained tests:

```sh
python -m pip install -r requirements.txt
python -m unittest -v
```

The tests generate their inputs in memory. They cover image loading, translation alignment, both registration-support regimes and the base reconstruction with injection disabled.

## Run on your own images

Supply ten 8-bit color images of the same size, with the target first and nine supporting views in the intended order. Choose a short interval in which the views overlap. Use a new output filename.

**Registered images** (the input to the fusion experiments):

```sh
python run.py --aligned -o restored.png f00.png f01.png f02.png f03.png f04.png f05.png f06.png f07.png f08.png f09.png
```

**Unregistered images**: omit `--aligned` to use the included preprocessing routine. It estimates a homography using SIFT correspondences and RANSAC. If too few matches are found or homography estimation fails, it uses dense inverse search optical flow. Registration can affect the reconstruction. Do not register an already aligned burst a second time.

## Python API

```python
from pathlib import Path
from run import read_burst
from mohif import mohif

frames = read_burst([Path(f"f{i:02d}.png") for i in range(10)])
image, details = mohif(frames, return_details=True)  # already aligned
print(image.shape, details["gate_median_inliers"], details["lam_eff"])
```

The function accepts NumPy arrays in OpenCV BGR order and returns a BGR uint8 image in the target coordinate system. The chrominance comes from the frame with the largest luminance Laplacian variance.

## Implementation notes

| File | Purpose |
| --- | --- |
| `mohif.py` | Fusion weights, base image, temporal residuals, support estimation and reconstruction |
| `run.py` | File handling, optional registration and command-line interface |
| `test_mohif.py` | In-memory tests that require no external files |

The default focus exponent is 8. The base correction uses a gain of 0.8 and the residual multiplier is 1.5. The injection gain is 0.7 when the median support score is at least 30 and 0.3 otherwise. The support score is computed after alignment. Setting both `lam_high` and `lam_low` to zero returns the corrected base image. Setting `beta=0` with default gains gives the median-detail ablation.

Test environment: Python 3.12, NumPy 2.5.4 and OpenCV 5.0.0 on CPU. OpenCV versions and registration backends may affect numerical results.

This repository contains the method and its tests only. The experimental recordings, image stacks, annotations and evaluation results are not included.
