"""MoHIF: training-free multiframe motion deblurring.

The input to mohif() is a registered burst of 8-bit BGR images, target first.
The reference configuration uses ten frames. All focus cues are normalized
over the full burst. The gain is estimated after alignment.
"""
import cv2
import numpy as np


def ycc(img): return cv2.cvtColor(img, cv2.COLOR_BGR2YCrCb)


def from_ycc(y, cbcr):
    out = np.empty(y.shape + (3,), np.uint8)
    out[..., 0] = np.clip(y, 0, 255).astype(np.uint8)
    out[..., 1] = cbcr[..., 0]
    out[..., 2] = cbcr[..., 1]
    return cv2.cvtColor(out, cv2.COLOR_YCrCb2BGR)


def luma_sharpness(img):
    y = ycc(img)[..., 0].astype(np.float32)
    return float(cv2.Laplacian(y, cv2.CV_32F).var())


def cue_maps(y):
    g = y.astype(np.float32) / 255.0
    gx = cv2.Sobel(g, cv2.CV_32F, 1, 0, 3); gy = cv2.Sobel(g, cv2.CV_32F, 0, 1, 3)
    e = gx * gx + gy * gy
    e12 = cv2.GaussianBlur(e, (0, 0), 12.0)
    e4 = cv2.GaussianBlur(e, (0, 0), 4.0)
    hp = np.abs(y - cv2.GaussianBlur(y, (0, 0), 2.0)); hp = cv2.GaussianBlur(hp, (0, 0), 6.0)
    lap = np.abs(cv2.Laplacian(y, cv2.CV_32F, 3)); lap = cv2.GaussianBlur(lap, (0, 0), 6.0)
    return e12, e4, hp, lap


def weights_burst_global(ys, gamma=8.0, smooth=1.0):
    sc = [cue_maps(y) for y in ys]
    stacks = [np.stack([s[k] for s in sc]) for k in range(4)]
    U = 0.0
    for c in stacks:
        U = U + c / (c.mean() + 1e-9)
    U = U / 4.0
    W = np.power(np.maximum(U, 0.0), gamma)
    W = W / (W.sum(axis=0, keepdims=True) + 1e-12)
    if smooth > 0:
        W = np.stack([cv2.GaussianBlur(w.astype(np.float32), (0, 0), smooth) for w in W])
        W = np.clip(W, 0, None)
        W = W / (W.sum(axis=0, keepdims=True) + 1e-12)
    return W


def gate_stats(target, supports):
    sift = cv2.SIFT_create(nfeatures=3000); bf = cv2.BFMatcher(cv2.NORM_L2)
    tg = cv2.cvtColor(target, cv2.COLOR_BGR2GRAY); kt, dt = sift.detectAndCompute(tg, None)
    vals = []
    for s in supports:
        sg = cv2.cvtColor(s, cv2.COLOR_BGR2GRAY); ks, ds = sift.detectAndCompute(sg, None)
        if dt is None or ds is None or len(dt) < 2:
            vals.append(0); continue
        good = [m for m, n in bf.knnMatch(ds, dt, k=2) if m.distance < 0.75 * n.distance]
        if len(good) < 8:
            vals.append(len(good)); continue
        src = np.float32([ks[m.queryIdx].pt for m in good]).reshape(-1, 1, 2)
        dst = np.float32([kt[m.trainIdx].pt for m in good]).reshape(-1, 1, 2)
        H, mask = cv2.findHomography(src, dst, cv2.RANSAC, 3.0)
        vals.append(int(mask.sum()) if mask is not None else 0)
    med = float(np.median(vals)) if vals else 0.0
    return med, vals


def mohif(stack, lam_high=0.7, lam_low=0.3, beta=1.5, alpha=0.8, gamma=8.0, smooth=1.0,
          thresh=30.0, return_details=False):
    """Fuse a registered burst with the paper defaults.

    Returns a BGR uint8 image. With return_details=True, also returns the
    gain, per-frame support counts, base reconstruction and correction maps.
    """
    target = stack[0]; supports = stack[1:]
    ys = np.stack([ycc(im)[..., 0].astype(np.float32) for im in stack])
    # Eq (3)-(10)
    W = weights_burst_global(ys, gamma=gamma, smooth=smooth)
    y_base = (W * ys).sum(axis=0)
    # Eq (11) on floating-point luminance
    y_bd = y_base + alpha * (y_base - cv2.GaussianBlur(y_base.astype(np.float32), (0, 0), 1.5))
    # colour source: largest luminance Laplacian variance
    chroma = ycc(max(stack, key=luma_sharpness))[..., 1:]
    # Median registration support after alignment
    med, inliers = gate_stats(target, supports)
    lam_eff = lam_high if med >= thresh else lam_low
    # Eq (12)-(13)
    L = np.median(ys, axis=0); S = ys - L
    Wres = weights_burst_global(S, gamma=gamma, smooth=smooth)
    A = (Wres * S).sum(axis=0)
    # Eqs. (14)-(16): linearity of the Gaussian high-pass filter
    D_L = L - cv2.GaussianBlur(L.astype(np.float32), (0, 0), 4.0)
    D_A = A - cv2.GaussianBlur(A.astype(np.float32), (0, 0), 4.0)
    D_hi = D_L + beta * D_A
    y = np.clip(y_bd + lam_eff * D_hi, 0, 255)
    out = from_ycc(y, chroma)
    base_img = from_ycc(np.clip(y_bd, 0, 255), chroma)
    if return_details:
        return out, dict(gate=(med >= thresh), gate_median_inliers=med, lam_eff=lam_eff,
                         inliers=inliers, base=base_img, D_hi=D_hi, y_bd=y_bd, chroma=chroma)
    return out
