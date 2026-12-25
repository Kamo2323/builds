"""Hero mattes and clean background plates for the scroll transitions.

compute(bgr, box, isnet, lama) returns (alpha, plate):
  alpha  soft hero alpha, full frame, float32 0..1
  plate  the same frame with the hero painted out (LaMa inpainting)

Models live in .models/ (isnet.onnx, lama.onnx). Download them from
github.com/danielgatis/rembg/releases/download/v0.0.0/isnet-general-use.onnx and
huggingface.co/Carve/LaMa-ONNX/resolve/main/lama_fp32.onnx
"""
import os

import cv2
import numpy as np
import onnxruntime as ort

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def sessions():
    opts = dict(providers=["CPUExecutionProvider"])
    return (
        ort.InferenceSession(os.path.join(ROOT, ".models", "isnet.onnx"), **opts),
        ort.InferenceSession(os.path.join(ROOT, ".models", "lama.onnx"), **opts),
    )


def isnet_alpha(sess, bgr):
    rgb = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
    im = cv2.resize(rgb, (1024, 1024), interpolation=cv2.INTER_AREA).astype(np.float32)
    im = im / max(im.max(), 1e-6) - 0.5
    out = sess.run(None, {sess.get_inputs()[0].name: im.transpose(2, 0, 1)[None]})[0][0, 0]
    out = (out - out.min()) / max(out.max() - out.min(), 1e-6)
    return cv2.resize(out, (bgr.shape[1], bgr.shape[0]), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def largest_component(alpha):
    n, lab, stats, _ = cv2.connectedComponentsWithStats((alpha > 0.5).astype(np.uint8), 8)
    if n <= 1:
        return alpha
    keep = 1 + int(np.argmax(stats[1:, cv2.CC_STAT_AREA]))
    return alpha * cv2.dilate((lab == keep).astype(np.uint8), np.ones((15, 15), np.uint8))


def lama_fill(sess, bgr, hole):
    """Inpaint `hole` (uint8 0/1) using a padded crop resized to 512."""
    ys, xs = np.where(hole > 0)
    x0, x1, y0, y1 = xs.min(), xs.max(), ys.min(), ys.max()
    pad_x, pad_y = int((x1 - x0) * 0.45), int((y1 - y0) * 0.6)
    H, W = hole.shape
    cx0, cx1 = max(0, x0 - pad_x), min(W, x1 + pad_x)
    cy0, cy1 = max(0, y0 - pad_y), min(H, y1 + pad_y)
    crop = cv2.cvtColor(bgr[cy0:cy1, cx0:cx1], cv2.COLOR_BGR2RGB)
    m = hole[cy0:cy1, cx0:cx1]
    ci = cv2.resize(crop, (512, 512), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    mi = (cv2.resize(m, (512, 512), interpolation=cv2.INTER_NEAREST) > 0).astype(np.float32)
    out = sess.run(None, {"image": ci.transpose(2, 0, 1)[None], "mask": mi[None, None]})[0][0].transpose(1, 2, 0)
    if out.max() <= 1.5:
        out = out * 255.0
    out = cv2.resize(out.clip(0, 255).astype(np.uint8), (cx1 - cx0, cy1 - cy0), interpolation=cv2.INTER_CUBIC)
    out = cv2.cvtColor(out, cv2.COLOR_RGB2BGR)
    soft = cv2.GaussianBlur(m.astype(np.float32), (0, 0), 6)[..., None].clip(0, 1)
    soft = np.maximum(soft, m[..., None].astype(np.float32))
    res = bgr.copy()
    res[cy0:cy1, cx0:cx1] = (out * soft + bgr[cy0:cy1, cx0:cx1] * (1 - soft)).astype(np.uint8)
    return res


def compute(bgr, box, isnet, lama):
    x0, y0, x1, y1 = box
    alpha = np.zeros(bgr.shape[:2], np.float32)
    alpha[y0:y1, x0:x1] = isnet_alpha(isnet, bgr[y0:y1, x0:x1])
    alpha = largest_component(alpha)
    # the hole covers the hero plus a margin for its soft edge
    hole = cv2.dilate((alpha > 0.08).astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (41, 41)))
    return alpha, lama_fill(lama, bgr, hole)
