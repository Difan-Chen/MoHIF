"""Command-line entry point for MoHIF. The first frame is the target."""

import argparse
from pathlib import Path

import cv2
import numpy as np

from mohif import mohif


def read_burst(paths):
    """Load exactly ten same-sized, 8-bit, three-channel images."""
    if len(paths) != 10:
        raise ValueError("Expected ten frames: one target and nine supports.")
    frames = []
    for path in paths:
        buf = np.frombuffer(path.read_bytes(), np.uint8)
        img = cv2.imdecode(buf, cv2.IMREAD_UNCHANGED) if buf.size else None
        if img is None or img.ndim != 3 or img.shape[2] != 3 or img.dtype != np.uint8:
            raise ValueError(f"Expected an 8-bit color image: {path}")
        if frames and frames[0].shape != img.shape:
            raise ValueError(f"Different frame dimensions: {path}")
        frames.append(img)
    return frames


def register(frames):
    """Align the supports to the first image. Skip this for registered bursts."""
    sift = cv2.SIFT_create(nfeatures=4000)
    matcher = cv2.BFMatcher(cv2.NORM_L2)
    target = cv2.cvtColor(frames[0], cv2.COLOR_BGR2GRAY)
    height, width = target.shape
    kp0, des0 = sift.detectAndCompute(target, None)
    aligned = [frames[0]]
    for frame in frames[1:]:
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        kp, des = sift.detectAndCompute(gray, None)
        homography = None
        if des0 is not None and des is not None and min(len(kp0), len(kp)) >= 10:
            pairs = matcher.knnMatch(des, des0, k=2)
            good = [m for m, n in pairs if m.distance < 0.75 * n.distance]
            if len(good) >= 8:
                src = np.float32([kp[m.queryIdx].pt for m in good])
                dst = np.float32([kp0[m.trainIdx].pt for m in good])
                homography, _ = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
        if homography is not None:
            warped = cv2.warpPerspective(
                frame, homography, (width, height), flags=cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
        else:
            dis = cv2.DISOpticalFlow_create(cv2.DISOPTICAL_FLOW_PRESET_MEDIUM)
            flow = dis.calc(target, gray, None)
            y, x = np.indices(target.shape, dtype=np.float32)
            warped = cv2.remap(
                frame, x + flow[..., 0], y + flow[..., 1], cv2.INTER_LINEAR,
                borderMode=cv2.BORDER_REPLICATE,
            )
        aligned.append(warped)
    return aligned


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("frames", nargs="+", type=Path, help="Frame paths, target first")
    parser.add_argument("--aligned", action="store_true", help="Skip registration")
    parser.add_argument("-o", "--output", type=Path, required=True, help="New PNG file")
    args = parser.parse_args()
    cv2.setNumThreads(1)
    try:
        if args.output.suffix.lower() != ".png":
            raise ValueError("Use a .png output filename.")
        if args.output.exists():
            raise FileExistsError(f"Output already exists: {args.output}")
        frames = read_burst(args.frames)
        result, info = mohif(
            frames if args.aligned else register(frames), return_details=True
        )
        ok, encoded = cv2.imencode(".png", result)
        if not ok:
            raise OSError("Could not encode the result.")
        with args.output.open("xb") as output:
            output.write(encoded.tobytes())
    except (OSError, ValueError, cv2.error) as error:
        parser.error(str(error))
    print(f"Median support: {info['gate_median_inliers']:g}")
    print(f"Injection gain: {info['lam_eff']:g}")
    print(f"Output: {args.output}")


if __name__ == "__main__":
    main()
