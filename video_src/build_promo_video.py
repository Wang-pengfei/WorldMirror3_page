#!/usr/bin/env python3
"""
WorldMirror 3 — V4 Cinematic Academic Promotional Film (1920x1080 @ 30fps, 81.2s)

Scientifically exact, crystal-clear storytelling aligned with the paper:
  Act 0  ( 0.0 -  3.2s) : Cold Kinetic Title
  Act 1A ( 3.2 - 16.2s) : Full-Bleed Demo I  — 960-Frame Multi-Room Residence
  Act 1B (16.2 - 29.2s) : Full-Bleed Demo II — Outdoor-to-Indoor Continuous FPV
  Act 2  (29.2 - 32.2s) : Kinetic Question Hook ("2,000+ frames on one GPU?")
  Act 3  (32.2 - 44.2s) : Empirical Discovery — How 3D Geometry Emerges Across 24 Layers
                          (Dedicated 24x16 Similarity Heatmap + Pose AUC@30/RAcc@5 + Real 3D Point Clouds L0..L23, GT)
  Act 4  (44.2 - 55.7s) : Stage-Aligned Architecture — Exact 7R+10G+7S Schedule (R,G,R,R,G,R,R,G,R,R | 7G | 7S)
                          + Steady Full-Frame Paper Figure 2 with Smooth Spotlight Callouts (No Zooming)
  Act 5  (55.7 - 68.7s) : 3D Hilbert Sparse Attention — Part A: Real 3D->1D Unfolding | Part B: Real ScanNet++
                          Multi-View Correspondence (Coarse W=4096 L17-20 -> Fine W=2048 L21-23 -> Axis Flip)
  Act 6  (68.7 - 76.7s) : Single-GPU 2,000+ Frame Scaling Race (600f -> 1,000f -> 2,000f)
  Act 7  (76.7 - 81.2s) : Atmospheric 3D Campus Drift + WorldMirror 3 Closing

Usage:
  --preview-keyframes   Render 12 representative 1080p keyframes to /tmp/wm3_promo/keyframes_v4/
  --render              Render full 81.2s 1080p30 Master + Web MP4 with synced stereo BGM
"""
import argparse
import base64
import json
import math
import os
import shutil
import subprocess
import sys
import time

import cv2
import imageio_ffmpeg
import numpy as np
import open3d as o3d
import torch
from PIL import Image, ImageDraw, ImageFont

# Exact WorldStream 3D Hilbert encoder
sys.path.insert(0, "/apdcephfs/private_kyriepfwang/WorldStream/src/models/layers")
from serialization import encode as hilbert_encode

# ---------------------------------------------------------------------------
# Paths & Global Config
# ---------------------------------------------------------------------------
PAGE_DIR = "/apdcephfs/private_kyriepfwang/WorldMirror3_page"
LOGO_DIR = os.path.join(PAGE_DIR, "assets", "logos")
PAPER_FIG_ARCH = "/apdcephfs/private_kyriepfwang/paper/WorldMirror3/Figures/architecture.png"
PAPER_FIG_PROBE = "/apdcephfs/private_kyriepfwang/paper/WorldMirror3/Figures/vggt1b_probing_planA_ortho.png"
CLIP1_PATH = os.path.join(PAGE_DIR, "selected_v9_20261106_05ee94a44ff3_main_demo_v4.mp4")
CLIP1_END_FRAME = 374   # Stop right in front of the white colonnade, before entering indoors
CLIP2_PATH = "/tmp/wm3_promo/clip2_multiroom.mp4"
BGM_WAV = "/tmp/wm3_promo/bgm.wav"
OUT_MP4_ROOT = os.path.join(PAGE_DIR, "worldmirror3_promo.mp4")
OUT_MP4_ASSETS = os.path.join(PAGE_DIR, "assets", "worldmirror3_promo.mp4")
OUT_MP4_WEB = os.path.join(PAGE_DIR, "assets", "worldmirror3_promo_web.mp4")

# Official Authors, Affiliations & Institutional Logos
AUTHORS_ROW1 = [
    ("Pengfei Wang", "1,2,*"),
    ("Zhenwei Wang", "2,*"),
    ("Yijia Guo", "3,2,*"),
    ("Yang Liu", "4,2,*"),
    ("Hao Yu", "5,2"),
    ("Junta Wu", "2"),
]
AUTHORS_ROW2 = [
    ("Penghao Zhao", "2"),
    ("Jinhao Zhang", "2"),
    ("Tengfei Wang", "2,†"),
    ("Lei Zhang", "1,‡"),
    ("Chunchao Guo", "2"),
]
AFFILS_ROW1 = [
    ("1", "The Hong Kong Polytechnic University"),
    ("2", "Tencent Hunyuan"),
    ("3", "Peking University"),
]
AFFILS_ROW2 = [
    ("4", "NLPR, MAIS, Institute of Automation, Chinese Academy of Sciences"),
    ("5", "Zhejiang University"),
]
LOGO_FILES = [
    ("1", "PolyU",           "logo_1_polyu.png"),
    ("2", "Tencent Hunyuan", "logo_2_hunyuan.png"),
    ("3", "Peking Univ.",    "logo_3_pku.png"),
    ("4", "CASIA",           "logo_4_casia.png"),
    ("5", "Zhejiang Univ.",  "logo_5_zju.png"),
]

PLY_HOUSE = (
    "/apdcephfs/private_kyriepfwang/Hy-WorldMirror-3.0/outputs/"
    "demo_and_multiroom_omega_vs_ours_20261116/aligned_comparison/"
    "wm3_indoor_multiroom_house_furnished_home_among_trees_72s_vimeo1098682811/ours_no_ceiling.ply"
)
PLY_CAMPUS = (
    "/apdcephfs/private_kyriepfwang/Hy-WorldMirror-3.0/outputs/"
    "demo_and_multiroom_omega_vs_ours_20261116/aligned_comparison/"
    "demo_8879fc0be81d1ef45bb10fa2adbcfb77/ours_aligned_clean.ply"
)

W, H = 1920, 1080
FPS = 30
TOTAL_DUR = 108.3
TOTAL_FRAMES = int(round(TOTAL_DUR * FPS))
DEVICE = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")

# Warm Light Editorial Palette (consistent with WorldMirror3_page & Figure 2)
BG_RGB = (252, 251, 250)       # #fcfbfa
BG_F = (252 / 255.0, 251 / 255.0, 250 / 255.0)
PANEL_RGB = (244, 240, 236)    # #f4f0ec
CARD_RGB = (255, 255, 255)
RULE_RGB = (226, 221, 216)
INK_RGB = (24, 25, 31)         # #18191f
SUB_RGB = (90, 93, 106)        # #5a5d6a
MUTED_RGB = (142, 145, 158)

CERULEAN = (30, 78, 130)       # #1e4e82 (Global / WorldMirror 3)
CERULEAN_LT = (232, 241, 250)
LAVENDER = (125, 91, 166)      # #7d5ba6 (Register / Stage 1)
LAVENDER_LT = (242, 236, 249)
TEAL = (34, 132, 108)          # #22846c (3D Hilbert Sparse / Stage 3)
TEAL_BRIGHT = (22, 178, 146)   # vivid highlight for cross-view contour
TEAL_LT = (230, 245, 241)
AMBER = (201, 123, 54)         # #c97b36 (Highlight / Pi3 / Axis flip)
AMBER_LT = (252, 242, 231)
CRIMSON = (188, 48, 48)        # #bc3030 (OOM)
CRIMSON_LT = (253, 235, 235)

# Vivid yet harmonious 12-color palette for 3D Hilbert Windows
HILB_PAL_U8 = np.array([
    [34, 92, 156],   [32, 146, 118],  [132, 92, 178],  [214, 126, 48],
    [66, 144, 206],  [48, 164, 136],  [162, 112, 204], [224, 154, 72],
    [48, 112, 172],  [76, 168, 142],  [144, 104, 188], [198, 108, 66],
], dtype=np.float32)
HILB_PAL_F = HILB_PAL_U8 / 255.0

# Fonts
FONT_BOLD = "/usr/share/fonts/urw-base35/NimbusSans-Bold.otf"
FONT_REG = "/usr/share/fonts/urw-base35/NimbusSans-Regular.otf"
FONT_MONO_B = "/opt/conda/envs/torch-base/fonts/SourceCodePro-Bold.ttf"
FONT_MONO_M = "/opt/conda/envs/torch-base/fonts/SourceCodePro-Medium.ttf"
FONT_UNI_B = "/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf"
FONT_UNI_R = "/usr/share/fonts/dejavu/DejaVuSans.ttf"

_FONT_CACHE = {}
_MASK_CACHE = {}


def F(path, size):
    k = (path, int(size))
    if k not in _FONT_CACHE:
        _FONT_CACHE[k] = ImageFont.truetype(path, int(size))
    return _FONT_CACHE[k]


def get_rounded_mask(w, h, r):
    k = (w, h, r)
    if k not in _MASK_CACHE:
        m = Image.new("L", (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=r, fill=255)
        _MASK_CACHE[k] = m
    return _MASK_CACHE[k]


# ---------------------------------------------------------------------------
# Easing & Color Helpers
# ---------------------------------------------------------------------------
def clamp01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else x)


def ease_out_cubic(x):
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 3


def ease_out_quart(x):
    x = clamp01(x)
    return 1.0 - (1.0 - x) ** 4


def ease_in_out_cubic(x):
    x = clamp01(x)
    return 4 * x * x * x if x < 0.5 else 1 - ((-2 * x + 2) ** 3) / 2


def lerp(a, b, t):
    return a + (b - a) * t


def blend_rgb(c1, c2, t):
    t = clamp01(t)
    return (
        int(round(c1[0] + (c2[0] - c1[0]) * t)),
        int(round(c1[1] + (c2[1] - c1[1]) * t)),
        int(round(c1[2] + (c2[2] - c1[2]) * t)),
    )


def rgba(rgb, a):
    return (rgb[0], rgb[1], rgb[2], int(round(clamp01(a) * 255)))


def steel_blue_heat_rgb(val_pct):
    """Exact paper Figure 3 Ice-Sky -> Steel-Navy heatmap ramp (50% -> 96%)."""
    t = clamp01((val_pct - 50.0) / (96.0 - 50.0))
    stops = [
        (0.00, (246, 249, 253)),
        (0.28, (211, 228, 244)),
        (0.55, (141, 181, 218)),
        (0.80, (74, 127, 179)),
        (1.00, (30, 75, 122)),
    ]
    for i in range(len(stops) - 1):
        t0, c0 = stops[i]
        t1, c1 = stops[i + 1]
        if t <= t1:
            return blend_rgb(c0, c1, (t - t0) / max(1e-6, t1 - t0))
    return stops[-1][1]


def make_paper_canvas():
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx / W - 0.5) * 2.0
    ny = (yy / H - 0.38) * 2.0
    r2 = np.clip(nx * nx * 0.65 + ny * ny * 0.85, 0.0, 2.0)
    vign = np.clip(r2 * 0.5, 0.0, 1.0)
    arr = np.empty((H, W, 3), dtype=np.uint8)
    arr[:, :, 0] = np.clip(253.5 - vign * 7.5, 0, 255).astype(np.uint8)
    arr[:, :, 1] = np.clip(252.0 - vign * 8.5, 0, 255).astype(np.uint8)
    arr[:, :, 2] = np.clip(250.5 - vign * 9.5, 0, 255).astype(np.uint8)
    return Image.fromarray(arr)


def draw_text_alpha(canvas, pos, text, font, rgb, alpha=1.0, anchor="la"):
    if alpha <= 0.01:
        return
    if alpha >= 0.99:
        ImageDraw.Draw(canvas).text(pos, text, font=font, fill=rgb, anchor=anchor)
        return
    ov = Image.new("RGBA", canvas.size, (0, 0, 0, 0))
    ImageDraw.Draw(ov).text(pos, text, font=font, fill=rgba(rgb, alpha), anchor=anchor)
    canvas.paste(ov, (0, 0), ov)


def draw_pill(canvas, x, y, text, font, bg_rgb, fg_rgb, border_rgb=None, pad_x=16, pad_y=8, alpha=1.0):
    if alpha <= 0.01:
        return 0
    tmp = ImageDraw.Draw(canvas)
    tb = tmp.textbbox((0, 0), text, font=font)
    tw, th = tb[2] - tb[0], tb[3] - tb[1]
    pw, ph = tw + pad_x * 2, th + pad_y * 2
    ov = Image.new("RGBA", (pw + 4, ph + 4), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([2, 2, pw + 2, ph + 2], radius=ph // 2,
                         fill=rgba(bg_rgb, alpha),
                         outline=rgba(border_rgb, alpha) if border_rgb else None,
                         width=2 if border_rgb else 0)
    od.text((2 + pad_x - tb[0], 2 + pad_y - tb[1]), text, font=font, fill=rgba(fg_rgb, alpha))
    canvas.paste(ov, (int(round(x)) - 2, int(round(y)) - 2), ov)
    return pw


def draw_tricolor_bar(canvas, cx, y, total_w, h=6, progress=1.0, alpha=1.0):
    p = ease_out_cubic(progress)
    w = int(round(total_w * p))
    gap = 8
    if w < 2 * gap + 9 or alpha <= 0.01:
        return
    x0 = int(round(cx - w / 2))
    seg = (w - 2 * gap) // 3
    ov = Image.new("RGBA", (w + 4, h + 4), (0, 0, 0, 0))
    od = ImageDraw.Draw(ov)
    od.rounded_rectangle([2, 2, 2 + seg, 2 + h], radius=h // 2, fill=rgba(LAVENDER, alpha))
    od.rounded_rectangle([2 + seg + gap, 2, 2 + 2 * seg + gap, 2 + h], radius=h // 2, fill=rgba(CERULEAN, alpha))
    od.rounded_rectangle([2 + 2 * (seg + gap), 2, 2 + w, 2 + h], radius=h // 2, fill=rgba(TEAL, alpha))
    canvas.paste(ov, (x0 - 2, int(round(y)) - 2), ov)


# ---------------------------------------------------------------------------
# Fast CUDA 3D Point-Cloud + 3D Hilbert Curve Renderer
# ---------------------------------------------------------------------------
class GPU3DScene:
    def __init__(self, ply_path, compute_hilbert=False, n_windows=12, max_pts=1300000):
        pcd = o3d.io.read_point_cloud(ply_path)
        pts = np.asarray(pcd.points, dtype=np.float32)
        cols = np.asarray(pcd.colors, dtype=np.float32)
        if len(pts) > max_pts:
            idx = np.linspace(0, len(pts) - 1, max_pts, dtype=np.int64)
            pts = pts[idx]
            cols = cols[idx]

        self.center = np.median(pts, axis=0).astype(np.float32)
        self.pts_t = torch.tensor(pts, dtype=torch.float32, device=DEVICE)
        self.cols_rgb_t = torch.tensor(cols, dtype=torch.float32, device=DEVICE)

        if compute_hilbert:
            p1, p99 = np.percentile(pts, [1, 99], axis=0)
            span = np.maximum(p99 - p1, 1e-4)
            q = np.clip(((pts - p1) / span) * 255.0, 0, 255).astype(np.int64)
            q_t = torch.tensor(q, dtype=torch.long, device=DEVICE)
            codes = hilbert_encode(q_t, depth=8, order="hilbert")
            order = torch.argsort(codes)
            ranks = torch.empty_like(order, dtype=torch.float32)
            ranks[order] = torch.linspace(0.0, 1.0, len(pts), device=DEVICE)
            self.hilb_rank_t = ranks

            win_ids = torch.clamp((ranks * n_windows).long(), 0, n_windows - 1)
            self.win_ids_t = win_ids
            pal_t = torch.tensor(HILB_PAL_F, dtype=torch.float32, device=DEVICE)
            # Crisp vibrant color-coded 3D Hilbert blocks while preserving room geometry shading
            lum = (0.299 * self.cols_rgb_t[:, 0] + 0.587 * self.cols_rgb_t[:, 1] + 0.114 * self.cols_rgb_t[:, 2]).unsqueeze(1)
            shaded = pal_t[win_ids % len(HILB_PAL_F)] * (0.62 + 0.52 * lum)
            self.cols_hilb_t = torch.clamp(self.cols_rgb_t * 0.28 + shaded * 0.72, 0.0, 1.0)

            # Smooth 3D Hilbert spine (24 waypoints + Chaikin subdivision)
            n_curve = 24
            ord_cpu = order.cpu().numpy()
            curve_pts = []
            chunk = len(ord_cpu) // n_curve
            for k in range(n_curve):
                seg_pts = pts[ord_cpu[k * chunk : (k + 1) * chunk]]
                curve_pts.append(np.median(seg_pts, axis=0))
            curve_pts = np.array(curve_pts, dtype=np.float32)
            for _ in range(2):
                nxt = [curve_pts[0]]
                for k in range(len(curve_pts) - 1):
                    nxt.append(0.75 * curve_pts[k] + 0.25 * curve_pts[k + 1])
                    nxt.append(0.25 * curve_pts[k] + 0.75 * curve_pts[k + 1])
                nxt.append(curve_pts[-1])
                curve_pts = np.array(nxt, dtype=np.float32)
            curve_pts[:, 2] += 0.08
            self.curve_pts = curve_pts
            self.n_windows = n_windows

    def project_points(self, pts_np, cam_pos, look_at, out_w=W, out_h=H, fov_deg=40.0):
        up_vec = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        fwd = look_at - cam_pos
        fwd = fwd / np.linalg.norm(fwd)
        right = np.cross(fwd, up_vec)
        right = right / np.linalg.norm(right)
        up = np.cross(right, fwd)
        R = np.stack([right, -up, fwd], axis=0)
        pc = (pts_np - cam_pos) @ R.T
        z = np.maximum(pc[:, 2], 0.05)
        fy = 0.5 * out_h / math.tan(math.radians(fov_deg) * 0.5)
        u = pc[:, 0] / z * fy + out_w * 0.5
        v = pc[:, 1] / z * fy + out_h * 0.5
        return np.stack([u, v], axis=1)

    @torch.no_grad()
    def render(self, cam_pos, look_at, cols_t, out_w=W, out_h=H, fov_deg=40.0, splat_r=2, bg=BG_F):
        up_vec = np.array([0.0, 0.0, 1.0], dtype=np.float32)
        fwd = look_at - cam_pos
        fwd = fwd / np.linalg.norm(fwd)
        right = np.cross(fwd, up_vec)
        right = right / np.linalg.norm(right)
        up = np.cross(right, fwd)
        R = torch.tensor(np.stack([right, -up, fwd], axis=0), dtype=torch.float32, device=DEVICE)
        t_cam = torch.tensor(cam_pos, dtype=torch.float32, device=DEVICE)

        pc = (self.pts_t - t_cam) @ R.T
        z = pc[:, 2]
        valid = z > 0.08
        pc = pc[valid]
        col = cols_t[valid]
        z = pc[:, 2]

        fy = 0.5 * out_h / math.tan(math.radians(fov_deg) * 0.5)
        u = (pc[:, 0] / z * fy + out_w * 0.5).long()
        v = (pc[:, 1] / z * fy + out_h * 0.5).long()
        m = (u >= splat_r) & (u < out_w - splat_r) & (v >= splat_r) & (v < out_h - splat_r)
        u, v, z, col = u[m], v[m], z[m], col[m]

        order = torch.argsort(z, descending=True)
        u, v, col = u[order], v[order], col[order]

        img = torch.empty((out_h, out_w, 3), dtype=torch.float32, device=DEVICE)
        img[:, :, 0] = bg[0]
        img[:, :, 1] = bg[1]
        img[:, :, 2] = bg[2]

        for dy in range(-splat_r, splat_r + 1):
            for dx in range(-splat_r, splat_r + 1):
                if dx * dx + dy * dy <= splat_r * splat_r + 0.35:
                    img[v + dy, u + dx] = col

        out = (img.clamp(0.0, 1.0) * 255.0).byte().cpu().numpy()
        return Image.fromarray(out)


class ClipReader:
    def __init__(self, path, start_frame=0, end_frame=None):
        self.cap = cv2.VideoCapture(path)
        total = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        self.start_frame = max(0, int(start_frame))
        end_excl = total if end_frame is None else min(total, int(end_frame) + 1)
        self.n_frames = max(1, end_excl - self.start_frame)
        self.last_abs = -1
        self.last_frame = None

    def get_frame(self, idx):
        idx = max(0, min(self.n_frames - 1, int(idx)))
        target = self.start_frame + idx
        if target == self.last_abs and self.last_frame is not None:
            return self.last_frame
        if target > self.last_abs and (target - self.last_abs) <= 12:
            while self.last_abs < target:
                ok, bgr = self.cap.read()
                if not ok:
                    break
                self.last_abs += 1
                if self.last_abs == target:
                    self.last_frame = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
        else:
            self.cap.set(cv2.CAP_PROP_POS_FRAMES, target)
            ok, bgr = self.cap.read()
            if ok:
                self.last_frame = cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB)
                self.last_abs = target
        return self.last_frame

    def close(self):
        self.cap.release()


def load_assets():
    assets = {"paper_bg": make_paper_canvas()}

    # 1. Paper probing data (real 24x16 similarity + AUC@30 + RAcc@5)
    with open(os.path.join(PAGE_DIR, "data", "paper_data.js"), "r") as f:
        pdata = json.loads(f.read().split("=", 1)[1].strip().rstrip(";"))
    assets["probing_sim"] = np.array(pdata["probingSim"], dtype=np.float32)  # (24, 16)
    assets["auc30"] = np.array(pdata["probingMetrics"]["auc30"], dtype=np.float32)
    assets["racc5"] = np.array(pdata["probingMetrics"]["racc5"], dtype=np.float32)

    # 2. Real ScanNet++ 8-view Hilbert serialization (pick 4 clearest distinct views: V0, V2, V4, V5)
    with open(os.path.join(PAGE_DIR, "data", "hilbert_demo.js"), "r") as f:
        hd = json.loads(f.read().split("=", 1)[1].strip().rstrip(";"))
    GW, GH, Fn, M = hd["grid_w"], hd["grid_h"], hd["num_frames"], hd["M"]
    orders, pos = {}, {}
    for ax, b64s in hd["orders_b64"].items():
        oa = np.frombuffer(base64.b64decode(b64s), dtype=np.uint16).copy()
        orders[ax] = oa
        pa = np.empty(M, dtype=np.int32)
        pa[oa] = np.arange(len(oa), dtype=np.int32)
        pos[ax] = pa

    # Big cinema-sized 2x2 views (560 x 380 each!)
    sel_views = [0, 2, 4, 5]
    bw, bh = 560, 382
    big_frames = {}
    for fi in sel_views:
        im = Image.open(os.path.join(PAGE_DIR, "assets", "hilbert", f"f{fi}.webp")).convert("RGB")
        big_frames[fi] = np.array(im.resize((bw, bh), Image.LANCZOS), dtype=np.float32)

    assets["hw"] = {
        "Fn": Fn, "GW": GW, "GH": GH, "NP": GW * GH, "M": M,
        "orders": orders, "pos": pos,
        "sel_views": sel_views, "big_frames": big_frames, "big_size": (bw, bh),
    }

    # 3. Real DTU scan23 probed 3D point-cloud panels cropped natively from Figures/vggt1b_probing_planA_ortho.png
    probe_im = Image.open(PAPER_FIG_PROBE).convert("RGB")
    # Exact verified inside-border coordinates in 4320x3570 probing.png
    # Row 0: L0, L8, L12, L14  |  Row 1: L16, L20, L23, GT
    col_boxes = [(68, 1094), (1120, 2147), (2172, 3199), (3225, 4251)]
    row_boxes = [(1874, 2685), (2712, 3523)]
    all_probe_keys = [("L0", 0, 0), ("L8", 0, 1), ("L12", 0, 2), ("L14", 0, 3),
                      ("L16", 1, 0), ("L20", 1, 1), ("L23", 1, 2), ("GT", 1, 3)]
    probe_panels = {}
    pc_w, pc_h = 276, 218
    for key, r_i, c_i in all_probe_keys:
        crop = probe_im.crop((col_boxes[c_i][0], row_boxes[r_i][0], col_boxes[c_i][1], row_boxes[r_i][1]))
        probe_panels[key] = crop.resize((pc_w, pc_h), Image.LANCZOS)
    assets["probe_panels"] = probe_panels
    assets["probe_panel_size"] = (pc_w, pc_h)

    # 4. Crisp Steady Full-Frame Paper Figure 2 (no zooming!)
    arch_raw = Image.open(PAPER_FIG_ARCH).convert("RGB")
    arch_w = 1608
    arch_h = int(round(arch_raw.height * (arch_w / arch_raw.width)))  # 681 px
    assets["arch_steady"] = arch_raw.resize((arch_w, arch_h), Image.LANCZOS)
    assets["arch_steady_size"] = (arch_w, arch_h)

    # 4b. Crisp Official Institutional Logos (RGBA)
    logos = []
    for num, label, fn in LOGO_FILES:
        lp = os.path.join(LOGO_DIR, fn)
        logos.append((num, label, Image.open(lp).convert("RGBA")))
    assets["logos"] = logos

    # 5. CUDA 3D scenes
    print("Loading CUDA 3D scenes & computing 3D Hilbert serialization...")
    assets["house_3d"] = GPU3DScene(PLY_HOUSE, compute_hilbert=True, n_windows=12, max_pts=1300000)
    assets["campus_3d"] = GPU3DScene(PLY_CAMPUS, compute_hilbert=False, max_pts=1050000)
    print("All assets ready!")
    return assets


def _text_w(draw, text, font):
    bb = draw.textbbox((0, 0), text, font=font)
    return bb[2] - bb[0]


def draw_authors_line(canvas, cx, y, authors, main_font, sup_font, main_col, sup_col, alpha=1.0, gap=36, sup_dy=-7):
    """Draw a centered row of (name, superscript) pairs with crisp raised superscripts."""
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(canvas)
    widths = []
    for name, sup in authors:
        wn = _text_w(d, name, main_font)
        ws = _text_w(d, sup, sup_font) if sup else 0
        widths.append((wn, ws))
    total_w = sum(wn + ws + (3 if ws else 0) for wn, ws in widths) + gap * max(0, len(authors) - 1)
    x = int(round(cx - total_w / 2.0))
    for (name, sup), (wn, ws) in zip(authors, widths):
        draw_text_alpha(canvas, (x, y), name, main_font, main_col, alpha=alpha, anchor="la")
        if sup:
            draw_text_alpha(canvas, (x + wn + 3, y + sup_dy), sup, sup_font, sup_col, alpha=alpha * 0.92, anchor="la")
        x += wn + ws + (3 if ws else 0) + gap


def draw_affils_line(canvas, cx, y, affils, main_font, sup_font, main_col, sup_col, alpha=1.0, gap=42, sup_dy=-5):
    """Draw a centered row of (superscript_num, affiliation_text) pairs."""
    if alpha <= 0.01:
        return
    d = ImageDraw.Draw(canvas)
    widths = []
    for num, text in affils:
        ws = _text_w(d, num, sup_font)
        wt = _text_w(d, text, main_font)
        widths.append((ws, wt))
    total_w = sum(ws + 3 + wt for ws, wt in widths) + gap * max(0, len(affils) - 1)
    x = int(round(cx - total_w / 2.0))
    for (num, text), (ws, wt) in zip(affils, widths):
        draw_text_alpha(canvas, (x, y + sup_dy), num, sup_font, sup_col, alpha=alpha * 0.95, anchor="la")
        draw_text_alpha(canvas, (x + ws + 3, y), text, main_font, main_col, alpha=alpha, anchor="la")
        x += ws + 3 + wt + gap


def draw_logo_strip(canvas, logos, cx, cy, logo_size=84, spacing=176, base_alpha=1.0, t_local=None, t_start=0.85):
    """Draw the 5 official institutional RGBA logos in a balanced centered horizontal strip."""
    if base_alpha <= 0.01:
        return
    n = len(logos)
    total_span = (n - 1) * spacing
    x0 = cx - total_span / 2.0
    for i, (_num, _label, logo_rgba) in enumerate(logos):
        if t_local is not None:
            ai = ease_out_cubic((t_local - (t_start + i * 0.08)) / 0.50) * base_alpha
            dy = int(round((1.0 - ease_out_cubic((t_local - (t_start + i * 0.08)) / 0.50)) * 14))
        else:
            ai = base_alpha
            dy = 0
        if ai <= 0.01:
            continue
        im = logo_rgba.resize((logo_size, logo_size), Image.LANCZOS)
        if ai < 0.995:
            arr = np.array(im, dtype=np.float32)
            arr[:, :, 3] *= ai
            im = Image.fromarray(arr.astype(np.uint8), mode="RGBA")
        px = int(round(x0 + i * spacing - logo_size / 2.0))
        py = int(round(cy - logo_size / 2.0 + dy))
        canvas.paste(im, (px, py), im)


# ---------------------------------------------------------------------------
# ACT 0: Opening Title + Official Authors, Affiliations & Institutional Logos (0.0 - 5.0s)
# ---------------------------------------------------------------------------
def render_act0_title(assets, t):
    c = assets["paper_bg"].copy()
    a1 = ease_out_quart(t / 0.70)
    a2 = ease_out_cubic((t - 0.22) / 0.65)
    a_rule = ease_out_cubic((t - 0.42) / 0.55)
    a_auth = ease_out_cubic((t - 0.48) / 0.65)
    a_aff  = ease_out_cubic((t - 0.68) / 0.60)
    a_foot = ease_out_cubic((t - 1.10) / 0.60)

    # Hero wordmark (clean editorial typography — zero fussy kickers or decorative bars)
    draw_text_alpha(c, (W // 2, 186 + int((1 - a1) * 24)),
                    "WorldMirror 3", F(FONT_BOLD, 128), INK_RGB, alpha=a1, anchor="ma")
    draw_text_alpha(c, (W // 2, 346 + int((1 - a2) * 16)),
                    "Scalable Feed-Forward 3D Reconstruction with Geometry-Aware Sparse Attention",
                    F(FONT_REG, 31), SUB_RGB, alpha=a2, anchor="ma")

    # Subtle editorial divider rule
    if a_rule > 0.01:
        rw = int(round(980 * a_rule))
        d = ImageDraw.Draw(c)
        col_r = blend_rgb(BG_RGB, RULE_RGB, a_rule)
        d.line([(W // 2 - rw // 2, 422), (W // 2 + rw // 2, 422)], fill=col_r, width=2)

    # Authors (2 centered lines with crisp superscripts)
    dy_a = int((1 - a_auth) * 14)
    draw_authors_line(c, W // 2, 466 + dy_a, AUTHORS_ROW1,
                      F(FONT_REG, 27), F(FONT_UNI_R, 17), INK_RGB, CERULEAN,
                      alpha=a_auth, gap=36, sup_dy=-7)
    draw_authors_line(c, W // 2, 518 + dy_a, AUTHORS_ROW2,
                      F(FONT_REG, 27), F(FONT_UNI_R, 17), INK_RGB, CERULEAN,
                      alpha=a_auth, gap=38, sup_dy=-7)

    # Affiliations (2 centered lines)
    dy_f = int((1 - a_aff) * 12)
    draw_affils_line(c, W // 2, 592 + dy_f, AFFILS_ROW1,
                     F(FONT_REG, 21), F(FONT_UNI_B, 14), SUB_RGB, CERULEAN,
                     alpha=a_aff, gap=46, sup_dy=-4)
    draw_affils_line(c, W // 2, 630 + dy_f, AFFILS_ROW2,
                     F(FONT_REG, 21), F(FONT_UNI_B, 14), SUB_RGB, CERULEAN,
                     alpha=a_aff, gap=46, sup_dy=-4)

    # 5 Official Institutional Logos (PolyU · Tencent Hunyuan · PKU · CASIA · ZJU)
    draw_logo_strip(c, assets["logos"], W // 2, 778, logo_size=104, spacing=198,
                    base_alpha=1.0, t_local=t, t_start=0.82)
    return c


# ---------------------------------------------------------------------------
# ACT 1A & 1B: Full-Bleed User Demo Videos with Minimal Auto-Fading Lower-Third
# ---------------------------------------------------------------------------
def render_act1_demo(assets, reader, t, dur, title, sub, accent, tail_ease=False):
    u = clamp01(t / max(dur, 1e-4))
    if tail_ease:
        # C1-smooth cruise (0..0.78) -> gentle deceleration to zero velocity at u=1.0
        u0 = 0.78
        m = 2.0 / (1.0 + u0)
        if u <= u0:
            u = m * u
        else:
            s = (u - u0) / (1.0 - u0)
            u = m * u0 + m * (1.0 - u0) * (s - 0.5 * s * s)
    f_idx = int(round(clamp01(u) * (reader.n_frames - 1)))
    raw = reader.get_frame(f_idx)
    if raw is None:
        return assets["paper_bg"].copy()
    c = Image.fromarray(raw)

    a_in = ease_out_cubic((t - 0.45) / 0.55)
    a_out = clamp01((5.4 - t) / 0.75)
    a = a_in * a_out
    if a > 0.02:
        f_t = F(FONT_BOLD, 24)
        tw = _text_w(ImageDraw.Draw(c), title, f_t)
        bx, by = 52, H - 104
        bw, bh = tw + 64, 54
        ov = Image.new("RGBA", (bw + 8, bh + 8), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.rounded_rectangle([4, 4, bw + 4, bh + 4], radius=12,
                             fill=(252, 251, 250, int(round(226 * a))))
        od.rounded_rectangle([16, 15, 22, bh - 7], radius=3, fill=rgba(accent, a))
        od.text((36, bh // 2 + 4), title, font=f_t, fill=rgba(INK_RGB, a), anchor="lm")
        c.paste(ov, (bx - 4, by - 4), ov)
    return c


# ---------------------------------------------------------------------------
# ACT 2 & KINETIC INTERTITLE BRIDGE CARDS (Apple-Keynote Narrative Beats)
# ---------------------------------------------------------------------------
def _draw_two_part_headline(canvas, y, left_txt, left_col, right_txt, right_col, font, alpha):
    d = ImageDraw.Draw(canvas)
    w1 = _text_w(d, left_txt, font)
    w2 = _text_w(d, right_txt, font)
    x0 = (W - (w1 + w2)) // 2
    draw_text_alpha(canvas, (x0, y), left_txt, font, left_col, alpha=alpha, anchor="la")
    draw_text_alpha(canvas, (x0 + w1, y), right_txt, font, right_col, alpha=alpha, anchor="la")


def render_act2_question(assets, t):
    c = assets["paper_bg"].copy()
    a1 = ease_out_quart(t / 0.50)
    a2 = ease_out_quart((t - 0.25) / 0.55)
    a3 = ease_out_cubic((t - 0.85) / 0.55)

    draw_text_alpha(c, (W // 2, 368 + int((1 - a1) * 24)),
                    "How do we scale dense 3D to", F(FONT_REG, 52), SUB_RGB, alpha=a1, anchor="ma")
    _draw_two_part_headline(
        c, 456 + int((1 - a2) * 26),
        "2,000+ frames ", CERULEAN, "on one GPU?", INK_RGB,
        F(FONT_BOLD, 104), alpha=a2,
    )
    draw_text_alpha(c, (W // 2, 622 + int((1 - a3) * 14)),
                    "First, we probe how 3D geometry emerges across all 24 layers.",
                    F(FONT_REG, 32), SUB_RGB, alpha=a3, anchor="ma")
    return c


def render_bridge_arch(assets, t):
    """Bridge between Act 3 (Probing) and Act 4 (Stage-Aligned 7R+10G+7S Architecture)."""
    c = assets["paper_bg"].copy()
    a1 = ease_out_quart(t / 0.45)
    a2 = ease_out_quart((t - 0.22) / 0.50)
    a3 = ease_out_cubic((t - 0.62) / 0.55)

    draw_text_alpha(c, (W // 2, 330 + int((1 - a1) * 22)),
                    "Three distinct stages emerge.", F(FONT_REG, 48), SUB_RGB, alpha=a1, anchor="ma")
    _draw_two_part_headline(
        c, 412 + int((1 - a2) * 24),
        "Align attention ", INK_RGB, "to each stage.", CERULEAN,
        F(FONT_BOLD, 88), alpha=a2,
    )

    if a3 > 0.02:
        pills = [
            ("Early · Register + Global", LAVENDER_LT, LAVENDER),
            ("Middle · Global",           CERULEAN_LT, CERULEAN),
            ("Deep · 3D Sparse",          TEAL_LT,     TEAL),
        ]
        f_p = F(FONT_BOLD, 28)
        f_arr = F(FONT_UNI_B, 30)
        d = ImageDraw.Draw(c)
        pad_x, pad_y, arrow_gap = 28, 14, 56
        p_ws = [_text_w(d, txt, f_p) + pad_x * 2 for txt, _, _ in pills]
        total_w = sum(p_ws) + arrow_gap * (len(pills) - 1)
        x = (W - total_w) // 2
        y = 582 + int((1 - a3) * 16)
        for idx, ((txt, bg_c, fg_c), pw) in enumerate(zip(pills, p_ws)):
            ai = ease_out_cubic((t - (0.58 + idx * 0.14)) / 0.45)
            draw_pill(c, x, y, txt, f_p, bg_c, fg_c, fg_c, pad_x=pad_x, pad_y=pad_y, alpha=ai)
            if idx < len(pills) - 1:
                a_ar = ease_out_cubic((t - (0.68 + idx * 0.14)) / 0.40)
                draw_text_alpha(c, (x + pw + arrow_gap // 2, y + 27), "→", f_arr, MUTED_RGB, alpha=a_ar, anchor="mm")
            x += pw + arrow_gap
    return c


def render_bridge_hilbert(assets, t):
    """Bridge between Act 4 (Architecture) and Act 5 (3D Hilbert Sparse Attention)."""
    c = assets["paper_bg"].copy()
    a1 = ease_out_quart(t / 0.45)
    a2 = ease_out_quart((t - 0.22) / 0.50)
    a3 = ease_out_cubic((t - 0.65) / 0.50)

    draw_text_alpha(c, (W // 2, 366 + int((1 - a1) * 22)),
                    "How do deep layers scale linearly?", F(FONT_REG, 48), SUB_RGB, alpha=a1, anchor="ma")
    _draw_two_part_headline(
        c, 448 + int((1 - a2) * 24),
        "Serialize 3D tokens ", TEAL, "into 1D windows.", INK_RGB,
        F(FONT_BOLD, 88), alpha=a2,
    )
    draw_text_alpha(c, (W // 2, 606 + int((1 - a3) * 14)),
                    "A 3D Hilbert curve preserves multi-view locality at O(N) cost.",
                    F(FONT_REG, 32), SUB_RGB, alpha=a3, anchor="ma")
    return c


def render_bridge_scaling(assets, t):
    """Bridge between Act 5 (3D Hilbert) and Act 6 (Single-GPU 2,000+ Frame Race)."""
    c = assets["paper_bg"].copy()
    a1 = ease_out_quart(t / 0.45)
    a2 = ease_out_quart((t - 0.22) / 0.50)
    a3 = ease_out_cubic((t - 0.62) / 0.50)

    draw_text_alpha(c, (W // 2, 366 + int((1 - a1) * 22)),
                    "Linear attention unlocks massive scale.", F(FONT_REG, 48), SUB_RGB, alpha=a1, anchor="ma")
    _draw_two_part_headline(
        c, 448 + int((1 - a2) * 24),
        "2,000+ frames. ", CERULEAN, "Zero OOM.", TEAL,
        F(FONT_BOLD, 96), alpha=a2,
    )
    draw_text_alpha(c, (W // 2, 612 + int((1 - a3) * 14)),
                    "Single-GPU inference scaling benchmark.",
                    F(FONT_REG, 32), SUB_RGB, alpha=a3, anchor="ma")
    return c


def render_bridge_benchmarks(assets, t):
    """Bridge between Act 6 (Scaling Race) and Act 6B/6C (Benchmarks & Multi-Resolution)."""
    c = assets["paper_bg"].copy()
    a1 = ease_out_quart(t / 0.45)
    a2 = ease_out_quart((t - 0.22) / 0.50)
    a3 = ease_out_cubic((t - 0.62) / 0.50)

    draw_text_alpha(c, (W // 2, 366 + int((1 - a1) * 22)),
                    "Speed without compromise.", F(FONT_REG, 48), SUB_RGB, alpha=a1, anchor="ma")
    _draw_two_part_headline(
        c, 448 + int((1 - a2) * 24),
        "State-of-the-art accuracy ", CERULEAN, "across scales.", INK_RGB,
        F(FONT_BOLD, 88), alpha=a2,
    )
    draw_text_alpha(c, (W // 2, 608 + int((1 - a3) * 14)),
                    "SpatialBench (546 scenes), zero-shot 360° panoramas, and 512 → 1024 px generalization.",
                    F(FONT_REG, 30), SUB_RGB, alpha=a3, anchor="ma")
    return c


# ---------------------------------------------------------------------------
# ACT 3: Pure Empirical Discovery — How 3D Geometry Emerges Across 24 Layers
#        (32.2 - 44.2s, 12.0s) — ZERO R/G/S here! Pure, unmistakable probing evidence:
#        (a) 24x16 Token Similarity Heatmap  |  (b) Probed Camera Pose AUC@30 / RAcc@5
#        (c) Real Probed 3D Point Clouds (DTU scan23: L0, L8, L12, L16, L23, GT)
# ---------------------------------------------------------------------------
def draw_dashed_vline(d, x, y0, y1, color, width=2, dash=8, gap=6):
    y = y0
    while y < y1:
        d.line([(x, y), (x, min(y1, y + dash))], fill=color, width=width)
        y += dash + gap


def draw_dashed_polyline(d, pts, color, width=4, dash=14, gap=9):
    if len(pts) < 2:
        return
    rem = 0.0
    drawing = True
    for i in range(len(pts) - 1):
        x0, y0 = pts[i]
        x1, y1 = pts[i + 1]
        seg_len = math.hypot(x1 - x0, y1 - y0)
        if seg_len < 1e-4:
            continue
        pos = 0.0
        while pos < seg_len:
            step = (dash if drawing else gap) - rem
            nxt = min(seg_len, pos + step)
            if drawing:
                f0 = pos / seg_len
                f1 = nxt / seg_len
                d.line([(lerp(x0, x1, f0), lerp(y0, y1, f0)),
                        (lerp(x0, x1, f1), lerp(y0, y1, f1))], fill=color, width=width)
            if nxt - pos + 1e-6 >= step:
                drawing = not drawing
                rem = 0.0
            else:
                rem += (nxt - pos)
            pos = nxt


def render_act3_emergence_v4(assets, t):
    c = assets["paper_bg"].copy()
    d = ImageDraw.Draw(c)

    # Scan smoothly across layers 0 -> 23 over t = 0.5 .. 9.6s, then hold on full L0..L23 + GT
    scan_p = ease_in_out_cubic((t - 0.5) / 9.1)
    cur_f = scan_p * 23.0
    cur_l = int(min(23, round(cur_f)))
    sim = assets["probing_sim"]  # (24, 16)
    auc = assets["auc30"]
    racc = assets["racc5"]

    if cur_l <= 9:
        st_col = LAVENDER
        big_lbl = "Early Layers (L0–9)"
    elif cur_l <= 16:
        st_col = CERULEAN
        big_lbl = "Middle Layers (L10–16)"
    else:
        st_col = TEAL
        big_lbl = "Deep Layers (L17–23)"

    a_h = ease_out_cubic(t / 0.45)
    draw_text_alpha(c, (96, 56), big_lbl, F(FONT_BOLD, 54), INK_RGB, alpha=a_h)

    # Top-right crisp live telemetry (Layer + Mean Token Sim + Pose AUC@30°)
    mean_sim = float(sim[cur_l].mean())
    draw_text_alpha(c, (W - 446, 44), "LAYER", F(FONT_MONO_B, 14), MUTED_RGB, alpha=a_h, anchor="ra")
    draw_text_alpha(c, (W - 446, 66), f"L{cur_l:02d}", F(FONT_BOLD, 48), st_col, alpha=a_h, anchor="ra")
    draw_text_alpha(c, (W - 270, 44), "SIMILARITY", F(FONT_MONO_B, 14), MUTED_RGB, alpha=a_h, anchor="ra")
    draw_text_alpha(c, (W - 270, 66), f"{mean_sim:4.1f}%", F(FONT_BOLD, 48), CERULEAN, alpha=a_h, anchor="ra")
    draw_text_alpha(c, (W - 96, 44), "AUC@30°", F(FONT_MONO_B, 14), MUTED_RGB, alpha=a_h, anchor="ra")
    draw_text_alpha(c, (W - 96, 66), f"{float(auc[cur_l]):4.1f}%", F(FONT_BOLD, 48), INK_RGB, alpha=a_h, anchor="ra")

    # =========================================================================
    # PANEL (a): Dedicated 24x16 Cross-View Token Similarity Heatmap (Top-Left)
    # =========================================================================
    ax0, ay0, ax1, ay1 = 96, 156, 944, 636
    d.rounded_rectangle([ax0, ay0, ax1, ay1], radius=16, fill=CARD_RGB, outline=RULE_RGB, width=2)
    d.text((ax0 + 26, ay0 + 18), "Token Similarity (%)", font=F(FONT_BOLD, 24), fill=INK_RGB)

    hx0, hy0, hx1, hy1 = ax0 + 70, ay0 + 82, ax1 - 88, ay1 - 62
    hw_px = hx1 - hx0
    hh_px = hy1 - hy0
    cw = hw_px / 24.0
    ch = hh_px / 16.0

    # Stage headers above heatmap
    for l0, l1, st_txt, col in [
        (0, 9, "Early (0–9)", LAVENDER),
        (10, 16, "Mid (10–16)", CERULEAN),
        (17, 23, "Deep (17–23)", TEAL),
    ]:
        mx = hx0 + (l0 + l1 + 1) * 0.5 * cw
        d.text((mx, hy0 - 16), st_txt, font=F(FONT_BOLD, 15), fill=col, anchor="mm")

    # Draw 24x16 crisp cells (Ice-Sky -> Steel-Navy, matching paper Figure 3!)
    for li in range(24):
        cx0 = int(round(hx0 + li * cw))
        cx1 = int(round(hx0 + (li + 1) * cw)) - 1
        act = clamp01((cur_f - (li - 0.7)) / 1.1)
        for hi in range(16):
            cy0 = int(round(hy0 + hi * ch))
            cy1 = int(round(hy0 + (hi + 1) * ch)) - 1
            lit = steel_blue_heat_rgb(float(sim[li, hi]))
            dim = blend_rgb(CARD_RGB, lit, 0.12)
            col = blend_rgb(dim, lit, act)
            d.rectangle([cx0, cy0, cx1, cy1], fill=col)

    # Outer border + dashed stage dividers at L9|L10 and L16|L17
    d.rectangle([hx0, hy0, hx1, hy1], outline=(110, 122, 138), width=2)
    for div_l in (10, 17):
        dx = int(round(hx0 + div_l * cw))
        draw_dashed_vline(d, dx, hy0, hy1, (71, 85, 105), width=2, dash=7, gap=5)

    # Active scan cursor on heatmap
    sx = int(round(hx0 + (cur_f + 0.5) * cw))
    d.line([(sx, hy0), (sx, hy1)], fill=AMBER, width=3)

    # Y-axis Head ticks
    for hi in (0, 4, 8, 12, 15):
        yy = int(round(hy0 + (hi + 0.5) * ch))
        d.text((hx0 - 10, yy), f"H{hi}", font=F(FONT_MONO_M, 13), fill=SUB_RGB, anchor="rm")
    # X-axis Layer ticks
    for li in (0, 5, 9, 10, 16, 17, 23):
        xx = int(round(hx0 + (li + 0.5) * cw))
        d.text((xx, hy1 + 12), f"{li}", font=F(FONT_MONO_M, 13), fill=SUB_RGB, anchor="ma")
    d.text(((hx0 + hx1) // 2, hy1 + 36), "Cross-Frame Layer Index (ℓ)", font=F(FONT_UNI_R, 15), fill=SUB_RGB, anchor="ma")

    # Vertical colorbar on right of heatmap (50% -> 96%)
    cb_x0, cb_x1 = hx1 + 18, hx1 + 36
    for py_i in range(hy0, hy1):
        frac = 1.0 - (py_i - hy0) / max(1, hy1 - hy0)
        d.line([(cb_x0, py_i), (cb_x1, py_i)], fill=steel_blue_heat_rgb(50.0 + frac * 46.0))
    d.rectangle([cb_x0, hy0, cb_x1, hy1], outline=(140, 150, 165), width=1)
    for pct, f_y in [(95, 0.04), (75, 0.46), (50, 0.98)]:
        yy = int(round(hy0 + f_y * hh_px))
        d.text((cb_x1 + 8, yy), f"{pct}%", font=F(FONT_MONO_M, 13), fill=SUB_RGB, anchor="lm")

    # =========================================================================
    # PANEL (b): Dedicated Layer-Wise Probed Camera Pose Accuracy (Top-Right)
    # =========================================================================
    bx0, by0, bx1, by1 = 976, 156, 1824, 636
    d.rounded_rectangle([bx0, by0, bx1, by1], radius=16, fill=CARD_RGB, outline=RULE_RGB, width=2)
    d.text((bx0 + 26, by0 + 18), "Camera Pose Accuracy (%)", font=F(FONT_BOLD, 24), fill=INK_RGB)

    px0, py0, px1, py1 = bx0 + 74, by0 + 82, bx1 - 34, by1 - 62
    pw_px = px1 - px0
    ph_px = py1 - py0

    def p_xy(lf, val_pct):
        return (px0 + (lf / 23.0) * pw_px, py1 - (val_pct / 105.0) * ph_px)

    # Subtle phase background tints (Early / Mid / Deep)
    div10_x = int(round(p_xy(9.5, 0)[0]))
    div17_x = int(round(p_xy(16.5, 0)[0]))
    d.rectangle([px0, py0, div10_x, py1], fill=(249, 246, 252))
    d.rectangle([div10_x, py0, div17_x, py1], fill=(242, 247, 253))
    d.rectangle([div17_x, py0, px1, py1], fill=(242, 250, 247))

    # Stage headers above plot
    d.text(((px0 + div10_x) // 2, py0 - 16), "Early (0–9)", font=F(FONT_BOLD, 15), fill=LAVENDER, anchor="mm")
    d.text(((div10_x + div17_x) // 2, py0 - 16), "Mid (10–16)", font=F(FONT_BOLD, 15), fill=CERULEAN, anchor="mm")
    d.text(((div17_x + px1) // 2, py0 - 16), "Deep (17–23)", font=F(FONT_BOLD, 15), fill=TEAL, anchor="mm")

    # Horizontal gridlines & Y ticks
    for yv in (0, 20, 40, 60, 80, 100):
        yy = int(round(p_xy(0, yv)[1]))
        d.line([(px0, yy), (px1, yy)], fill=(228, 232, 238), width=1)
        d.text((px0 - 10, yy), f"{yv}%", font=F(FONT_MONO_M, 13), fill=SUB_RGB, anchor="rm")

    # Dashed phase dividers
    draw_dashed_vline(d, div10_x, py0, py1, (100, 116, 139), width=2, dash=7, gap=5)
    draw_dashed_vline(d, div17_x, py0, py1, (100, 116, 139), width=2, dash=7, gap=5)

    # Axes spines
    d.line([(px0, py0), (px0, py1), (px1, py1)], fill=(100, 116, 139), width=2)
    for li in (0, 5, 9, 10, 16, 17, 23):
        xx = int(round(p_xy(li, 0)[0]))
        d.text((xx, py1 + 12), f"{li}", font=F(FONT_MONO_M, 13), fill=SUB_RGB, anchor="ma")
    d.text(((px0 + px1) // 2, py1 + 36), "Cross-Frame Layer Index (ℓ)", font=F(FONT_UNI_R, 15), fill=SUB_RGB, anchor="ma")

    # Active vertical guide line
    cur_px = int(round(p_xy(cur_f, 0)[0]))
    d.line([(cur_px, py0), (cur_px, py1)], fill=blend_rgb(CARD_RGB, AMBER, 0.75), width=2)

    # Smooth curves up to cur_f
    n_sub = 160
    pts_auc, pts_racc = [], []
    for k in range(n_sub + 1):
        lf = (k / n_sub) * cur_f
        i0 = int(math.floor(lf))
        i1 = min(23, i0 + 1)
        fr = lf - i0
        pts_auc.append(p_xy(lf, lerp(float(auc[i0]), float(auc[i1]), fr)))
        pts_racc.append(p_xy(lf, lerp(float(racc[i0]), float(racc[i1]), fr)))

    if len(pts_racc) >= 2:
        draw_dashed_polyline(d, pts_racc, LAVENDER, width=4, dash=12, gap=7)
    if len(pts_auc) >= 2:
        d.line(pts_auc, fill=CERULEAN, width=5, joint="curve")

    # Live marker dots + exact value labels
    if pts_racc:
        rx, ry = pts_racc[-1]
        d.ellipse([rx - 7, ry - 7, rx + 7, ry + 7], fill=LAVENDER, outline=CARD_RGB, width=2)
    if pts_auc:
        ax_pt, ay_pt = pts_auc[-1]
        d.ellipse([ax_pt - 8, ay_pt - 8, ax_pt + 8, ay_pt + 8], fill=CERULEAN, outline=CARD_RGB, width=3)

    # Crisp legend box inside top-left of panel (b)
    d.rounded_rectangle([px0 + 16, py0 + 16, px0 + 236, py0 + 92], radius=10,
                        fill=CARD_RGB, outline=RULE_RGB, width=1)
    d.line([(px0 + 30, py0 + 38), (px0 + 68, py0 + 38)], fill=CERULEAN, width=5)
    d.text((px0 + 78, py0 + 38), "AUC@30° (↑)", font=F(FONT_UNI_B, 15), fill=CERULEAN, anchor="lm")
    d.line([(px0 + 30, py0 + 68), (px0 + 46, py0 + 68)], fill=LAVENDER, width=4)
    d.line([(px0 + 52, py0 + 68), (px0 + 68, py0 + 68)], fill=LAVENDER, width=4)
    d.text((px0 + 78, py0 + 68), "RAcc@5° (↑)", font=F(FONT_UNI_B, 15), fill=LAVENDER, anchor="lm")

    # Key milestone badges directly on the curve once reached
    if cur_f >= 16.0:
        a16 = ease_out_cubic((cur_f - 16.0) / 1.5)
        mx16, my16 = p_xy(16.0, float(auc[16]))
        draw_pill(c, mx16 - 114, my16 + 34, "L16: 87.6%", F(FONT_MONO_B, 14),
                  CERULEAN_LT, CERULEAN, CERULEAN, pad_x=10, pad_y=5, alpha=a16)
        d = ImageDraw.Draw(c)
    if cur_f >= 22.8:
        a23 = ease_out_cubic((t - 9.4) / 0.6)
        mx23, my23 = p_xy(23.0, float(auc[23]))
        draw_pill(c, mx23 - 122, my23 + 26, "L23: 99.5%", F(FONT_MONO_B, 14),
                  TEAL_LT, TEAL, TEAL, pad_x=10, pad_y=5, alpha=a23)
        d = ImageDraw.Draw(c)

    # =========================================================================
    # PANEL (c): Real Probed 3D Point Cloud Progression (Bottom Row, 6 Large Tiles)
    # =========================================================================
    d.text((96, 678), "Probed 3D Point Clouds", font=F(FONT_BOLD, 24), fill=INK_RGB)

    pc_w, pc_h = assets["probe_panel_size"]  # 276 x 218
    tiles_spec = [
        ("L0",  0.0,  LAVENDER),
        ("L8",  8.0,  LAVENDER),
        ("L12", 12.0, CERULEAN),
        ("L16", 16.0, CERULEAN),
        ("L23", 23.0, TEAL),
        ("GT",  23.2, INK_RGB),
    ]
    gap_pc = 14
    total_pc_w = 6 * pc_w + 5 * gap_pc
    start_x = (W - total_pc_w) // 2
    ty_pc = 724
    rmask = get_rounded_mask(pc_w, pc_h, 12)

    for idx_p, (key, trig_l, col) in enumerate(tiles_spec):
        tx = start_x + idx_p * (pc_w + gap_pc)
        if key == "GT":
            vis = ease_out_cubic((t - 9.2) / 0.8)
        else:
            vis = ease_out_cubic((cur_f - (trig_l - 1.2)) / 1.6)

        tile = assets["probe_panels"][key]
        if vis < 0.99:
            placeholder = Image.new("RGB", (pc_w, pc_h), PANEL_RGB)
            tile_draw = Image.blend(placeholder, tile, 0.15 + 0.85 * vis)
        else:
            tile_draw = tile
        c.paste(tile_draw, (tx, ty_pc), rmask)
        d = ImageDraw.Draw(c)
        is_recent = (key != "GT" and abs(cur_f - trig_l) < 2.2)
        b_col = col if is_recent else (RULE_RGB if vis < 0.5 else (188, 196, 208))
        d.rounded_rectangle([tx, ty_pc, tx + pc_w, ty_pc + pc_h], radius=12,
                            outline=b_col, width=3 if is_recent else 2)

    return c


# ---------------------------------------------------------------------------
# ACT 4: Stage-Aligned Architecture & Steady Full-Frame Paper Figure 2
#        (44.2 - 55.7s, 11.5s) — Exact Paper 7R+10G+7S Schedule + ZERO Zooming!
#        Exact paper schedule (sec/5_method.tex):
#          Early L0..9  : R, G, R, R, G, R, R, G, R, R  (7R + 3 interleaved G at L1,4,7)
#          Mid   L10..16: G, G, G, G, G, G, G            (7 dense G; L16 3D Probe)
#          Deep  L17..23: S, S, S, S, S, S, S            (7 3D-Sparse; L17-20 W=4096, L20 Refresh, L21-23 W=2048)
# ---------------------------------------------------------------------------
LAYER_SCHEDULE = [
    ("G" if l in (1, 4, 7) else "R") if l <= 9 else ("G" if l <= 16 else "S")
    for l in range(24)
]


def render_act4_arch_v4(assets, t):
    c = assets["paper_bg"].copy()
    d = ImageDraw.Draw(c)

    # 4 smooth, steady phases across 11.5s — ZERO zooming, ZERO bottom prose wall!
    if t < 2.4:
        phase = 0
        accent = CERULEAN
        hdr_t = "Stage-Aligned Architecture (7R + 10G + 7S)"
    elif t < 5.1:
        phase = 1
        accent = LAVENDER
        hdr_t = "Early · Register + Global Attention (L0–9)"
    elif t < 7.6:
        phase = 2
        accent = CERULEAN
        hdr_t = "Middle · Global Attention (L10–16)"
    else:
        phase = 3
        accent = TEAL
        hdr_t = "Deep · 3D Sparse Attention (L17–23)"

    a_h = ease_out_cubic(t / 0.45)
    draw_text_alpha(c, (96, 48), hdr_t, F(FONT_BOLD, 50), INK_RGB, alpha=a_h)

    # TOP BAND: Exact 24-Layer Schedule Strip (y = 128 .. 278)
    sx0, sx1 = 96, W - 96
    slot = (sx1 - sx0) / 24.0
    by0, by1 = 166, 222

    stage_specs = [
        (0, 9,   "Early (L0–9) · 7R + 3G",  LAVENDER, 1),
        (10, 16, "Middle (L10–16) · 7G",    CERULEAN, 2),
        (17, 23, "Deep (L17–23) · 7S",      TEAL,     3),
    ]
    for l0, l1, st_lbl, st_c, ph_id in stage_specs:
        gx0 = sx0 + l0 * slot + 3
        gx1 = sx0 + (l1 + 1) * slot - 3
        mx = 0.5 * (gx0 + gx1)
        is_act = (phase == 0 or phase == ph_id)
        if phase == ph_id:
            ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
            ImageDraw.Draw(ov).rounded_rectangle([gx0 - 6, 122, gx1 + 6, 272], radius=12,
                                                 fill=rgba(st_c, 0.09), outline=rgba(st_c, 0.55), width=2)
            c.paste(ov, (0, 0), ov)
            d = ImageDraw.Draw(c)
        d.text((mx, 144), st_lbl, font=F(FONT_BOLD, 19),
               fill=st_c if is_act else MUTED_RGB, anchor="mm")

    for li, typ in enumerate(LAYER_SCHEDULE):
        bx_l = int(round(sx0 + li * slot + 4))
        bx_r = int(round(sx0 + (li + 1) * slot - 4))
        cx = (bx_l + bx_r) // 2
        st_id = 1 if li <= 9 else (2 if li <= 16 else 3)
        base_c = LAVENDER if typ == "R" else (CERULEAN if typ == "G" else TEAL)
        is_act = (phase == 0 or phase == st_id)
        fill_c = base_c if is_act else blend_rgb(PANEL_RGB, base_c, 0.25)
        txt_c = CARD_RGB if is_act else SUB_RGB

        d.rounded_rectangle([bx_l, by0, bx_r, by1], radius=9, fill=fill_c)
        d.text((cx, (by0 + by1) // 2), typ, font=F(FONT_BOLD, 22), fill=txt_c, anchor="mm")

        if li in (0, 9, 10, 16, 17, 20, 23):
            lbl_col = base_c if is_act else MUTED_RGB
            d.text((cx, by1 + 12), f"L{li}", font=F(FONT_MONO_B, 15), fill=lbl_col, anchor="ma")

        if li == 16:
            d.text((bx_r - 2, by1 + 32), "W=4096", font=F(FONT_MONO_B, 14),
                   fill=AMBER if (phase in (0, 2, 3)) else MUTED_RGB, anchor="ra")
        elif li == 20:
            d.text((cx, by1 + 32), "W=2048", font=F(FONT_MONO_B, 14),
                   fill=AMBER if (phase in (0, 3)) else MUTED_RGB, anchor="ma")

    # MAIN CENTERPIECE: Rock-Steady Full-Frame Paper Figure 2 (centered cleanly!)
    arch_im = assets["arch_steady"]
    aw, ah = assets["arch_steady_size"]  # 1608 x 681
    ax0 = (W - aw) // 2
    ay0 = 326

    pad = 16
    d.rounded_rectangle([ax0 - pad, ay0 - pad, ax0 + aw + pad, ay0 + ah + pad],
                        radius=18, fill=CARD_RGB, outline=RULE_RGB, width=2)
    c.paste(arch_im, (ax0, ay0))

    if phase > 0:
        ph_t0 = 2.4 if phase == 1 else (5.1 if phase == 2 else 7.6)
        sp_a = ease_out_cubic((t - ph_t0) / 0.45)

        if phase == 1:
            # Early (L0-9): 7R + 3G -> highlight (a) Register + (b) Global pills & breakdown cards
            boxes = [
                (0.313, 0.175, 0.478, 0.270, LAVENDER),  # (a) Register Attention pill
                (0.313, 0.293, 0.478, 0.388, CERULEAN),  # (b) Global Attention pill
                (0.004, 0.556, 0.200, 0.968, LAVENDER),  # (a) Register Attention panel
                (0.206, 0.556, 0.388, 0.968, CERULEAN),  # (b) Global Attention panel
            ]
        elif phase == 2:
            # Middle (L10-16): 7G -> highlight ONLY (b) Global Attention pill & breakdown card
            boxes = [
                (0.313, 0.293, 0.478, 0.388, CERULEAN),  # (b) Global Attention pill
                (0.206, 0.556, 0.388, 0.968, CERULEAN),  # (b) Global Attention panel
            ]
        else:
            # Deep (L17-23): 7S -> highlight ONLY (c) 3D Sparse Attention pill & breakdown card
            boxes = [
                (0.313, 0.411, 0.478, 0.506, TEAL),      # (c) 3D Sparse Attention pill
                (0.394, 0.556, 0.996, 0.968, TEAL),      # (c) Geometry-Aware 3D Sparse panel
            ]

        veil_alpha = int(round(112 * sp_a))
        veil = Image.new("RGBA", (aw, ah), (252, 251, 250, veil_alpha))
        mask_l = Image.new("L", (aw, ah), veil_alpha)
        md = ImageDraw.Draw(mask_l)
        px_boxes = []
        for nx0, ny0, nx1, ny1, bcol in boxes:
            rx0, ry0 = int(round(nx0 * aw)), int(round(ny0 * ah))
            rx1, ry1 = int(round(nx1 * aw)), int(round(ny1 * ah))
            rad = 10 if (ry1 - ry0) < 90 else 14
            px_boxes.append((rx0, ry0, rx1, ry1, bcol, rad))
            md.rounded_rectangle([rx0, ry0, rx1, ry1], radius=rad, fill=0)
        veil.putalpha(mask_l)
        c.paste(veil, (ax0, ay0), veil)

        ov_b = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        obd = ImageDraw.Draw(ov_b)
        for rx0, ry0, rx1, ry1, bcol, rad in px_boxes:
            obd.rounded_rectangle([ax0 + rx0, ay0 + ry0, ax0 + rx1, ay0 + ry1],
                                  radius=rad, outline=rgba(bcol, 0.94 * sp_a), width=4)
        c.paste(ov_b, (0, 0), ov_b)

    return c


# ---------------------------------------------------------------------------
# ACT 5: 3D Hilbert Sparse Attention — Crystal-Clear 2-Part Motion (55.7 - 68.7s, 13.0s)
#   Part A (0.0 - 5.0s) : Live 3D Orbiting House -> 1D Hilbert Window Unfolding
#   Part B (5.0 - 13.0s): 4 HUGE Crisp ScanNet++ Views showing Coarse W=4096 (L17-20)
#                         -> Fine W=2048 (L21-23) -> Axis Flip (x,y,z) <-> (y,x,z)!
# ---------------------------------------------------------------------------
@torch.no_grad()
def _render_hilbert_part_a(assets, t):
    c = assets["paper_bg"].copy()
    sc = assets["house_3d"]

    p = ease_in_out_cubic(t / 5.0)
    az = math.radians(lerp(-52.0, -24.0, p))
    el = math.radians(lerp(47.0, 42.0, p))
    dist = lerp(1.78, 1.66, p)
    look_at = sc.center + np.array([0.0, 0.0, 0.02], dtype=np.float32)
    cam = look_at + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)], dtype=np.float32)

    sweep = ease_in_out_cubic((t - 0.40) / 3.7)
    mask = torch.clamp((sweep - sc.hilb_rank_t) * 20.0 + 0.5, 0.0, 1.0).unsqueeze(1)
    cols_t = sc.cols_rgb_t * (1.0 - mask) + sc.cols_hilb_t * mask

    vw, vh = 1080, 820
    im3d = sc.render(cam, look_at, cols_t, out_w=vw, out_h=vh, fov_deg=41.0, splat_r=3, bg=BG_F)
    im3d_np = np.array(im3d, dtype=np.int16)
    bg_diff = np.abs(im3d_np - np.array(BG_RGB, dtype=np.int16)).max(axis=2)
    pt_mask = Image.fromarray(((bg_diff > 3).astype(np.uint8) * 255))
    c.paste(im3d, (40, 210), pt_mask)

    if sweep > 0.02:
        pts_2d = sc.project_points(sc.curve_pts, cam, look_at, out_w=vw, out_h=vh, fov_deg=41.0)
        n_draw = max(2, int(round(sweep * (len(pts_2d) - 1))) + 1)
        poly_xy = [(40.0 + float(pts_2d[i, 0]), 210.0 + float(pts_2d[i, 1])) for i in range(n_draw)]
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.line(poly_xy, fill=rgba(CARD_RGB, 0.85), width=10, joint="curve")
        od.line(poly_xy, fill=rgba(INK_RGB, 0.88), width=4, joint="curve")
        hx, hy = poly_xy[-1]
        od.ellipse([hx - 14, hy - 14, hx + 14, hy + 14], fill=rgba(TEAL, 0.35))
        od.ellipse([hx - 7, hy - 7, hx + 7, hy + 7], fill=TEAL, outline=CARD_RGB, width=2)
        c.paste(ov, (0, 0), ov)

    d = ImageDraw.Draw(c)
    a_h = ease_out_cubic(t / 0.45)
    draw_text_alpha(c, (108, 72), "3D Hilbert Serialization", F(FONT_BOLD, 60), INK_RGB, alpha=a_h)

    rx0, rx1 = 1150, W - 108
    d.line([(1058, 560), (1126, 560)], fill=TEAL, width=4)
    d.polygon([(1138, 560), (1120, 549), (1120, 571)], fill=TEAL)
    d.text((1098, 530), "Hilbert", font=F(FONT_BOLD, 18), fill=TEAL, anchor="mb")

    draw_text_alpha(c, (rx0, 236), "1D Token Windows", F(FONT_BOLD, 34), INK_RGB, alpha=a_h)

    n_wins = 12
    revealed_f = sweep * n_wins
    for wi in range(n_wins):
        row, col_i = divmod(wi, 2)
        bw = (rx1 - rx0 - 18) // 2
        bh = 66
        wx0 = rx0 + col_i * (bw + 18)
        wy0 = 304 + row * (bh + 14)
        w_act = ease_out_cubic(revealed_f - wi)
        w_col = tuple(int(v) for v in HILB_PAL_U8[wi])
        fc = blend_rgb(PANEL_RGB, w_col, w_act)
        tc = blend_rgb(MUTED_RGB, CARD_RGB, w_act)
        d.rounded_rectangle([wx0, wy0, wx0 + bw, wy0 + bh], radius=12, fill=fc)
        d.text((wx0 + bw // 2, wy0 + bh // 2), f"Window W{wi}", font=F(FONT_BOLD, 24), fill=tc, anchor="mm")

    d.line([(rx0, 814), (rx1, 814)], fill=RULE_RGB, width=2)
    draw_text_alpha(c, (rx0, 844), "Global", F(FONT_REG, 24), MUTED_RGB, alpha=a_h)
    draw_text_alpha(c, (rx0 + 180, 844), "O(N²)  ·  18.43s", F(FONT_MONO_M, 24), SUB_RGB, alpha=a_h)
    draw_text_alpha(c, (rx0, 896), "3D Sparse", F(FONT_BOLD, 26), TEAL, alpha=a_h)
    draw_text_alpha(c, (rx0 + 180, 896), "O(N)   ·  0.91s  (18.2×)", F(FONT_MONO_B, 25), TEAL, alpha=a_h)
    return c


def _render_hilbert_part_b(assets, t_b):
    """4 HUGE crisp ScanNet++ views showing 3 distinct W=4,096 cross-view / cross-window interactions."""
    c = assets["paper_bg"].copy()
    d = ImageDraw.Draw(c)
    hw = assets["hw"]
    GW, GH, NP = hw["GW"], hw["GH"], hw["NP"]
    bw, bh = hw["big_size"]

    W_SIZE = 4096
    if t_b < 2.7:
        axis, anchor = "xyz", 12327
        q_name = "Cross-View Window · W = 4,096"
        hi_rgb, hi_lt = TEAL_BRIGHT, TEAL_LT
        cursor_p = ease_out_cubic(t_b / 0.70)
    elif t_b < 5.3:
        axis, anchor = "yxz", 12327
        q_name = "Cross-Window Shift · (x,y,z) → (y,x,z)"
        hi_rgb, hi_lt = AMBER, AMBER_LT
        cursor_p = 1.0
    else:
        axis, anchor = "xyz", 6320
        q_name = "Multi-View Interaction · W = 4,096"
        hi_rgb, hi_lt = (38, 128, 212), CERULEAN_LT
        cursor_p = ease_out_cubic((t_b - 5.3) / 0.65)

    pos_arr = hw["pos"][axis]
    n_wins_total = int(math.ceil(hw["M"] / float(W_SIZE)))
    win_id = int(pos_arr[anchor]) // W_SIZE
    win_grid = (pos_arr // W_SIZE).reshape(hw["Fn"], GH, GW)
    anchor_fi = anchor // NP
    anchor_r = (anchor % NP) // GW
    anchor_c = (anchor % NP) % GW

    a_h = ease_out_cubic(t_b / 0.40)
    draw_text_alpha(c, (108, 72), q_name, F(FONT_BOLD, 56), INK_RGB, alpha=a_h)

    gx0, gy0 = 108, 174
    gap_x, gap_y = 24, 22
    sel_views = hw["sel_views"]  # [0, 2, 4, 5]
    hi_arr = np.array(hi_rgb, dtype=np.float32)

    anchor_screen_xy = None
    per_view_counts = []

    for idx_v, fi in enumerate(sel_views):
        row, col_i = divmod(idx_v, 2)
        tx = gx0 + col_i * (bw + gap_x)
        ty = gy0 + row * (bh + gap_y)

        base = hw["big_frames"][fi]
        sel_small = (win_grid[fi] == win_id).astype(np.uint8)
        per_view_counts.append((fi, int(sel_small.sum())))

        sel_up = cv2.resize(sel_small, (bw, bh), interpolation=cv2.INTER_NEAREST)
        dil = cv2.dilate(sel_up, np.ones((7, 7), np.uint8), iterations=1)
        edge = (dil - sel_up).astype(np.float32)[..., None]
        sel_f = sel_up.astype(np.float32)[..., None]

        gray = base.mean(axis=2, keepdims=True)
        outside = (base * 0.38 + gray * 0.62) * 0.62 + 12.0
        inside = np.clip(base * 0.50 + hi_arr * 0.50, 0, 255)
        comp = outside * (1.0 - sel_f) + inside * sel_f
        comp = comp * (1.0 - edge) + (hi_arr * 0.45 + 255.0 * 0.55) * edge

        tile_im = Image.fromarray(np.clip(comp, 0, 255).astype(np.uint8))
        c.paste(tile_im, (tx, ty), get_rounded_mask(bw, bh, 14))
        d = ImageDraw.Draw(c)
        is_src = (fi == anchor_fi)
        d.rounded_rectangle([tx, ty, tx + bw, ty + bh], radius=14,
                            outline=hi_rgb if is_src else RULE_RGB, width=4 if is_src else 2)

        lbl_cam = f"V{fi} · Query" if is_src else f"V{fi}"
        badge_w = 136 if is_src else 64
        d.rounded_rectangle([tx + 14, ty + 14, tx + 14 + badge_w, ty + 52], radius=9,
                            fill=hi_rgb if is_src else (26, 28, 36))
        d.text((tx + 14 + badge_w // 2, ty + 33), lbl_cam, font=F(FONT_BOLD, 18), fill=CARD_RGB, anchor="mm")

        if is_src:
            ax_px = tx + int(round((anchor_c + 0.5) / GW * bw))
            ay_px = ty + int(round((anchor_r + 0.5) / GH * bh))
            anchor_screen_xy = (ax_px, ay_px)

    if anchor_screen_xy is not None:
        ax_px, ay_px = anchor_screen_xy
        gx = int(round(lerp(ax_px + 75, ax_px, cursor_p)))
        gy = int(round(lerp(ay_px + 55, ay_px, cursor_p)))
        pulse = 18 + 5 * math.sin(t_b * 7.5)
        ov = Image.new("RGBA", (W, H), (0, 0, 0, 0))
        od = ImageDraw.Draw(ov)
        od.ellipse([gx - pulse, gy - pulse, gx + pulse, gy + pulse],
                   fill=rgba(hi_rgb, 0.25), outline=rgba(CARD_RGB, 0.95), width=3)
        od.ellipse([gx - 8, gy - 8, gx + 8, gy + 8], fill=hi_rgb, outline=CARD_RGB, width=3)
        c.paste(ov, (0, 0), ov)
        d = ImageDraw.Draw(c)

    # Right Column: Clean, spacious, high-contrast readouts (no small clutter)
    rx0, rx1 = 1304, W - 108
    draw_text_alpha(c, (rx0, 184), f"Window W{win_id}", F(FONT_BOLD, 62), hi_rgb, alpha=a_h)
    p1w = draw_pill(c, rx0, 268, f"Axis ({','.join(axis)})", F(FONT_MONO_B, 19), hi_lt, hi_rgb, hi_rgb, pad_x=16, pad_y=10)
    draw_pill(c, rx0 + p1w + 14, 268, f"W = {W_SIZE:,}", F(FONT_MONO_B, 19), PANEL_RGB, INK_RGB, RULE_RGB, pad_x=16, pad_y=10)

    d = ImageDraw.Draw(c)
    d.text((rx0, 356), "1D Windows", font=F(FONT_BOLD, 24), fill=INK_RGB)
    w_gap = 6
    wb_w = (rx1 - rx0 - (n_wins_total - 1) * w_gap) // n_wins_total
    for wi in range(n_wins_total):
        wx = rx0 + wi * (wb_w + w_gap)
        is_sel = (wi == win_id)
        d.rounded_rectangle([wx, 398, wx + wb_w, 460], radius=8,
                            fill=hi_rgb if is_sel else PANEL_RGB,
                            outline=INK_RGB if is_sel else RULE_RGB, width=2 if is_sel else 1)
        d.text((wx + wb_w // 2, 429), f"{wi}", font=F(FONT_BOLD, 17), fill=CARD_RGB if is_sel else SUB_RGB, anchor="mm")

    d.text((rx0, 506), "Matched Views", font=F(FONT_BOLD, 24), fill=INK_RGB)
    max_cnt = max(450, max(cnt for _, cnt in per_view_counts))
    for i_b, (fi, cnt) in enumerate(per_view_counts):
        by = 552 + i_b * 48
        d.text((rx0, by + 13), f"V{fi}", font=F(FONT_BOLD, 20), fill=INK_RGB, anchor="lm")
        bar_x0, bar_x1 = rx0 + 52, rx1 - 82
        d.rounded_rectangle([bar_x0, by + 1, bar_x1, by + 27], radius=8, fill=PANEL_RGB)
        fw = max(12, int(round((bar_x1 - bar_x0) * clamp01(cnt / max_cnt))))
        d.rounded_rectangle([bar_x0, by + 1, bar_x0 + fw, by + 27], radius=8, fill=hi_rgb)
        d.text((bar_x1 + 14, by + 13), f"{cnt:3d}", font=F(FONT_MONO_B, 19), fill=SUB_RGB, anchor="lm")

    d.line([(rx0, 774), (rx1, 774)], fill=RULE_RGB, width=2)
    draw_text_alpha(c, (rx0, 804), "18.2×", F(FONT_BOLD, 86), TEAL, alpha=a_h)
    draw_text_alpha(c, (rx0, 902), "Faster Attention", F(FONT_BOLD, 28), INK_RGB, alpha=a_h)
    return c


def render_act5_hilbert_v4(assets, t):
    split = 5.0
    xf = 0.50
    if t < split - xf:
        return _render_hilbert_part_a(assets, t)
    elif t < split:
        im_a = _render_hilbert_part_a(assets, t)
        im_b = _render_hilbert_part_b(assets, max(0.0, (t - (split - xf)) * 0.4))
        return Image.blend(im_a, im_b, ease_in_out_cubic((t - (split - xf)) / xf))
    else:
        return _render_hilbert_part_b(assets, t - split)


# ---------------------------------------------------------------------------
# ACT 6: Apple-Keynote Live Scaling Race (66.7 - 74.7s, 8.0s)
# ---------------------------------------------------------------------------
def render_act6_scaling_race(assets, t):
    c = assets["paper_bg"].copy()
    d = ImageDraw.Draw(c)

    race_p = ease_in_out_cubic((t - 0.40) / 4.4)
    cur_frames = int(round(lerp(600, 2000, race_p)))

    a_h = ease_out_cubic(t / 0.45)
    draw_text_alpha(c, (110, 96), "Up to 2,000+ Frames on One GPU", F(FONT_BOLD, 66), INK_RGB, alpha=a_h)

    draw_text_alpha(c, (W - 110, 74), "SEQUENCE LENGTH", F(FONT_MONO_B, 16), MUTED_RGB, alpha=a_h, anchor="ra")
    draw_text_alpha(c, (W - 110, 102), f"{cur_frames:,}f", F(FONT_BOLD, 82), CERULEAN, alpha=a_h, anchor="ra")

    track_x0 = 380
    track_x1 = 1480
    track_w = track_x1 - track_x0

    for mf in [600, 1000, 1500, 2000]:
        mx = int(round(track_x0 + (mf / 2000.0) * track_w))
        d.line([(mx, 250), (mx, 795)], fill=blend_rgb(BG_RGB, RULE_RGB, 0.8), width=1)
        d.text((mx, 224), f"{mf:,}f", font=F(FONT_MONO_B, 18), fill=MUTED_RGB, anchor="ma")

    def interp_time(pts, fq):
        if fq <= pts[0][0]:
            return pts[0][1]
        for i in range(len(pts) - 1):
            if pts[i][0] <= fq <= pts[i + 1][0]:
                frac = (fq - pts[i][0]) / (pts[i + 1][0] - pts[i][0])
                return lerp(pts[i][1], pts[i + 1][1], frac)
        return pts[-1][1]

    rows = [
        ("WorldMirror 3", CERULEAN, [(600, 97.3), (1000, 238.7), (2000, 883.1)], None,                       True),
        ("π³",            AMBER,    [(600, 328.2), (1000, 893.2), (2000, 3520.0)], None,                     False),
        ("VGGT-Ω",        LAVENDER, [(600, 215.6), (1000, 583.2)],                 (1450, "× OOM @ 2,000f"), False),
        ("VGGT",          SUB_RGB,  [(600, 438.7)],                                (960,  "× OOM @ 1,000f"), False),
    ]

    bar_h, row_gap, y_start = 76, 134, 274
    for idx, (name, col, pts, oom_info, is_ours) in enumerate(rows):
        ry = y_start + idx * row_gap
        a_r = ease_out_cubic((t - 0.12 * idx) / 0.45)

        draw_text_alpha(c, (110, ry + bar_h // 2), name,
                        F(FONT_UNI_B if is_ours else FONT_UNI_R, 32 if is_ours else 28),
                        INK_RGB if is_ours else SUB_RGB, alpha=a_r, anchor="lm")
        d.rounded_rectangle([track_x0, ry, track_x1, ry + bar_h], radius=16, fill=PANEL_RGB)

        oom_f = oom_info[0] if oom_info else None
        hit_oom = (oom_f is not None and cur_frames >= oom_f)
        eff_f = min(cur_frames, oom_f) if oom_f is not None else cur_frames
        fill_w = max(28, int(round((eff_f / 2000.0) * track_w)))

        bar_col = col if not hit_oom else blend_rgb(col, (195, 192, 190), 0.55)
        d.rounded_rectangle([track_x0, ry, track_x0 + fill_w, ry + bar_h], radius=16, fill=bar_col)

        if hit_oom:
            draw_pill(c, track_x0 + fill_w + 20, ry + 11, oom_info[1], F(FONT_BOLD, 30),
                      CRIMSON, CARD_RGB, CRIMSON, pad_x=22, pad_y=12)
            d = ImageDraw.Draw(c)
        else:
            sec_now = interp_time(pts, eff_f)
            t_str = f"{sec_now:,.0f}s" if sec_now >= 100 else f"{sec_now:.1f}s"
            if is_ours:
                extra = "  ·  64.4 GiB" if cur_frames >= 1950 else ""
                d.text((track_x0 + fill_w - 26, ry + bar_h // 2), f"{t_str}{extra}",
                       font=F(FONT_MONO_B, 30), fill=CARD_RGB, anchor="rm")
                if cur_frames >= 1950:
                    a_win = ease_out_cubic((t - 4.6) / 0.50)
                    draw_pill(c, track_x1 + 22, ry + 11, "4.0× Faster vs. π³", F(FONT_UNI_B, 28),
                              CERULEAN_LT, CERULEAN, CERULEAN, pad_x=20, pad_y=12, alpha=a_win)
                    d = ImageDraw.Draw(c)
            else:
                d.text((track_x0 + fill_w - 26, ry + bar_h // 2), t_str,
                       font=F(FONT_MONO_B, 30), fill=CARD_RGB, anchor="rm")
                if cur_frames >= 1950 and name == "π³":
                    a_win = ease_out_cubic((t - 4.6) / 0.50)
                    draw_pill(c, track_x1 + 22, ry + 11, "4.0× Slower", F(FONT_UNI_B, 28),
                              AMBER_LT, AMBER, AMBER, pad_x=20, pad_y=12, alpha=a_win)
                    d = ImageDraw.Draw(c)

    div_y = 838
    d.line([(110, div_y), (W - 110, div_y)], fill=RULE_RGB, width=2)
    footer_stats = [
        ("4.0×",     "Faster than π³ at 2,000f",   CERULEAN),
        ("4.5×",     "Faster than VGGT at 600f",   TEAL),
        ("64.4 GiB", "Peak Memory at 2,000f",      LAVENDER),
    ]
    col_w = (W - 220) // 3
    for idx, (num, ttl, col) in enumerate(footer_stats):
        a_f = ease_out_cubic((t - 4.3 - idx * 0.18) / 0.50)
        fx = 110 + idx * col_w
        dy = int(round((1 - a_f) * 18))
        draw_text_alpha(c, (fx, div_y + 38 + dy), num, F(FONT_BOLD, 70), col, alpha=a_f)
        draw_text_alpha(c, (fx, div_y + 124 + dy), ttl, F(FONT_UNI_B, 26), INK_RGB, alpha=a_f)
    return c


# ---------------------------------------------------------------------------
# ACT 6B: Quantitative Results & Benchmarks — SpatialBench & Zero-Shot 360° (8.5s)
# ---------------------------------------------------------------------------
def render_act6b_benchmarks(assets, t):
    c = assets["paper_bg"].copy()
    d = ImageDraw.Draw(c)

    a_h = ease_out_cubic(t / 0.45)
    draw_text_alpha(c, (96, 52), "Results & Benchmarks", F(FONT_BOLD, 56), INK_RGB, alpha=a_h)
    draw_text_alpha(c, (96, 122), "SpatialBench (19 datasets, 546 scenes) & Zero-Shot 360° Panoramas without camera priors",
                    F(FONT_REG, 24), SUB_RGB, alpha=a_h)

    # Top-right compact shared color legend
    leg_items = [
        ("WorldMirror 3 (Ours)", CERULEAN),
        ("VGGT-Ω",               LAVENDER),
        ("DA3-Giant",            TEAL),
        ("π³ / WM 2.0 / FastVGGT", AMBER),
    ]
    lx = W - 96
    for lbl, col in reversed(leg_items):
        tw = _text_w(d, lbl, F(FONT_UNI_B if "Ours" in lbl else FONT_UNI_R, 17))
        lx -= tw
        draw_text_alpha(c, (lx, 84), lbl, F(FONT_UNI_B if "Ours" in lbl else FONT_UNI_R, 17),
                        INK_RGB if "Ours" in lbl else SUB_RGB, alpha=a_h, anchor="lm")
        lx -= 20
        if a_h > 0.05:
            d.rounded_rectangle([lx, 77, lx + 14, 91], radius=4, fill=col)
        lx -= 24

    # 3 spacious animated benchmark cards
    cards = [
        {
            "title": "SpatialBench Medium",
            "tag": "129 scenes · 1-GPU",
            "tag_col": CERULEAN,
            "tag_bg": CERULEAN_LT,
            "metrics": [
                ("Pose AUC@30° ↑", True, 0.85, [
                    ("WorldMirror 3", 0.810, CERULEAN, "0.810", True),
                    ("VGGT-Ω",        0.795, LAVENDER, "0.795", False),
                    ("DA3-Giant",     0.776, TEAL,     "0.776", False),
                    ("π³",            0.749, AMBER,    "0.749", False),
                ]),
                ("Depth AbsRel ↓", False, 0.105, [
                    ("WorldMirror 3", 0.062, CERULEAN, "0.062", True),
                    ("VGGT-Ω",        0.067, LAVENDER, "0.067", False),
                    ("π³",            0.082, AMBER,    "0.082", False),
                    ("DA3-Giant",     0.086, TEAL,     "0.086", False),
                ]),
                ("Trajectory ATE ↓", False, 1.30, [
                    ("WorldMirror 3", 0.517, CERULEAN, "0.517", True),
                    ("π³",            0.565, AMBER,    "0.565", False),
                    ("VGGT-Ω",        0.659, LAVENDER, "0.659", False),
                    ("DA3-Giant",     1.161, TEAL,     "1.161", False),
                ]),
            ],
        },
        {
            "title": "SpatialBench Dense",
            "tag": "100–1,800f · 1-GPU vs 8-GPU",
            "tag_col": TEAL,
            "tag_bg": TEAL_LT,
            "metrics": [
                ("Pose AUC@30° ↑", True, 0.82, [
                    ("WM 3 (1-GPU)",   0.757, CERULEAN, "0.757", True),
                    ("VGGT-Ω (8-GPU)", 0.679, LAVENDER, "0.679", False),
                    ("FastVGGT",       0.588, AMBER,    "0.588", False),
                    ("π³",             0.524, (172, 134, 96), "0.524", False),
                ]),
                ("3D F-Score ↑", True, 0.80, [
                    ("WM 3 (1-GPU)",   0.724, CERULEAN, "0.724", True),
                    ("VGGT-Ω (8-GPU)", 0.561, LAVENDER, "0.561", False),
                    ("FastVGGT",       0.479, AMBER,    "0.479", False),
                    ("π³",             0.332, (172, 134, 96), "0.332", False),
                ]),
                ("Depth AbsRel ↓", False, 0.140, [
                    ("WM 3 (1-GPU)",   0.072, CERULEAN, "0.072", True),
                    ("VGGT-Ω (8-GPU)", 0.084, LAVENDER, "0.084", False),
                    ("π³",             0.109, (172, 134, 96), "0.109", False),
                    ("FastVGGT",       0.120, AMBER,    "0.120", False),
                ]),
            ],
        },
        {
            "title": "Zero-Shot 360° Panoramas",
            "tag": "Cubemap · No Priors",
            "tag_col": LAVENDER,
            "tag_bg": LAVENDER_LT,
            "metrics": [
                ("PanoCity AUC@30° ↑", True, 1.05, [
                    ("WorldMirror 3",   0.993, CERULEAN, "0.993", True),
                    ("WorldMirror 2.0", 0.851, AMBER,    "0.851", False),
                    ("VGGT-Ω",          0.845, LAVENDER, "0.845", False),
                    ("DA3-Giant",       0.580, TEAL,     "0.580", False),
                ]),
                ("Stanford2D3D AUC@30° ↑", True, 1.05, [
                    ("WorldMirror 3",   0.988, CERULEAN, "0.988", True),
                    ("VGGT-Ω",          0.911, LAVENDER, "0.911", False),
                    ("WorldMirror 2.0", 0.821, AMBER,    "0.821", False),
                    ("DA3-Giant",       0.751, TEAL,     "0.751", False),
                ]),
                ("Matterport3D AUC@30° ↑", True, 1.05, [
                    ("WorldMirror 3",   0.937, CERULEAN, "0.937", True),
                    ("VGGT-Ω",          0.874, LAVENDER, "0.874", False),
                    ("WorldMirror 2.0", 0.821, AMBER,    "0.821", False),
                    ("DA3-Giant",       0.758, TEAL,     "0.758", False),
                ]),
            ],
        },
    ]

    card_gap = 28
    card_w = (W - 192 - 2 * card_gap) // 3   # 557 px each
    cy0, cy1 = 178, 996

    for ci, spec in enumerate(cards):
        cx0 = 96 + ci * (card_w + card_gap)
        cx1 = cx0 + card_w
        a_c = ease_out_cubic((t - 0.15 * ci) / 0.50)
        dy_c = int(round((1.0 - a_c) * 18))

        d.rounded_rectangle([cx0, cy0 + dy_c, cx1, cy1 + dy_c], radius=18,
                            fill=CARD_RGB, outline=RULE_RGB, width=2)
        draw_text_alpha(c, (cx0 + 26, cy0 + 24 + dy_c), spec["title"], F(FONT_BOLD, 28), INK_RGB, alpha=a_c)
        draw_pill(c, cx0 + 26, cy0 + 66 + dy_c, spec["tag"], F(FONT_MONO_B, 14),
                  spec["tag_bg"], spec["tag_col"], spec["tag_col"], pad_x=12, pad_y=5, alpha=a_c)
        d = ImageDraw.Draw(c)
        d.line([(cx0 + 26, cy0 + 114 + dy_c), (cx1 - 26, cy0 + 114 + dy_c)], fill=RULE_RGB, width=1)

        # 3 metric sub-blocks inside each card
        m_y0 = cy0 + 132 + dy_c
        m_step = 224
        for mi, (m_title, higher, vmax, entries) in enumerate(spec["metrics"]):
            my = m_y0 + mi * m_step
            if mi > 0:
                d.line([(cx0 + 26, my - 12), (cx1 - 26, my - 12)], fill=(238, 234, 230), width=1)
            draw_text_alpha(c, (cx0 + 26, my), m_title, F(FONT_UNI_B, 19), INK_RGB, alpha=a_c)

            lbl_w = 152
            val_w = 64
            bx0 = cx0 + 26 + lbl_w
            bx1 = cx1 - 26 - val_w
            bw_max = bx1 - bx0

            for ri, (m_name, val, col, vstr, is_ours) in enumerate(entries):
                ry = my + 34 + ri * 40
                bar_p = ease_out_cubic((t - (0.35 + ci * 0.25 + mi * 0.20 + ri * 0.08)) / 0.85)
                frac = clamp01(val / vmax) * bar_p
                bh = 24 if is_ours else 20
                by_top = ry + (26 - bh) // 2

                # Method name
                draw_text_alpha(c, (cx0 + 26, ry + 13), m_name,
                                F(FONT_UNI_B if is_ours else FONT_UNI_R, 16 if is_ours else 15),
                                INK_RGB if is_ours else SUB_RGB, alpha=a_c, anchor="lm")
                # Track + bar
                d.rounded_rectangle([bx0, by_top, bx1, by_top + bh], radius=7, fill=PANEL_RGB)
                fw = max(8, int(round(bw_max * frac)))
                bar_fill = col if is_ours else blend_rgb(PANEL_RGB, col, 0.72)
                d.rounded_rectangle([bx0, by_top, bx0 + fw, by_top + bh], radius=7, fill=bar_fill)
                # Numeric value
                draw_text_alpha(c, (cx1 - 26, ry + 13), vstr,
                                F(FONT_MONO_B if is_ours else FONT_MONO_M, 17 if is_ours else 16),
                                col if is_ours else SUB_RGB, alpha=a_c * clamp01(bar_p * 1.4), anchor="rm")
    return c


# ---------------------------------------------------------------------------
# ACT 6C: Multi-Resolution Generalization (512 -> 768 -> 1024 px, 7.5s)
#         Refined 1x4 balanced editorial layout (matching paper & project page)
# ---------------------------------------------------------------------------
def render_act6c_multires(assets, t):
    c = assets["paper_bg"].copy()
    d = ImageDraw.Draw(c)

    a_h = ease_out_cubic(t / 0.45)
    # Smooth sweep across 512 -> 768 -> 1024 px over t = 0.55 .. 4.35s, then hold
    sweep = ease_in_out_cubic((t - 0.55) / 3.80)
    cur_res = int(round(lerp(512, 1024, sweep)))

    draw_text_alpha(c, (108, 72), "Multi-Resolution Generalization", F(FONT_BOLD, 58), INK_RGB, alpha=a_h)
    draw_text_alpha(c, (108, 146), "Zero-shot evaluation across 512 → 768 → 1024 px on SpatialBench Medium (trained at ≤512 px)",
                    F(FONT_REG, 24), SUB_RGB, alpha=a_h)

    # Top-right live resolution readout
    draw_text_alpha(c, (W - 108, 62), "INPUT RESOLUTION", F(FONT_MONO_B, 15), MUTED_RGB, alpha=a_h, anchor="ra")
    draw_text_alpha(c, (W - 108, 86), f"{cur_res} px", F(FONT_BOLD, 58), CERULEAN, alpha=a_h, anchor="ra")

    # Shared Legend Strip (cleanly aligned below header)
    methods = [
        ("Ours",       "WorldMirror 3 (Ours)", CERULEAN, False, 7),
        ("VGGT-Omega", "VGGT-Ω",               LAVENDER, True,  5),
        ("DA3-Giant",  "DA3-Giant",            TEAL,     True,  5),
        ("Pi3",        "π³",                   AMBER,    True,  5),
    ]
    lx = 108
    ly_leg = 216
    for _k, lbl, col, is_dash, lw in methods:
        if is_dash:
            d.line([(lx, ly_leg), (lx + 12, ly_leg)], fill=col, width=lw)
            d.line([(lx + 24, ly_leg), (lx + 36, ly_leg)], fill=col, width=lw)
            d.ellipse([lx + 13, ly_leg - 5, lx + 23, ly_leg + 5], fill=CARD_RGB, outline=col, width=2)
        else:
            d.line([(lx, ly_leg), (lx + 36, ly_leg)], fill=col, width=lw)
            d.ellipse([lx + 12, ly_leg - 6, lx + 24, ly_leg + 6], fill=col)
        is_ours = ("Ours" in lbl)
        f_l = F(FONT_UNI_B if is_ours else FONT_UNI_R, 20)
        d.text((lx + 44, ly_leg), lbl, font=f_l, fill=INK_RGB if is_ours else SUB_RGB, anchor="lm")
        lx += 44 + _text_w(d, lbl, f_l) + 42

    # 4 balanced ~square plots in a clean 1x4 horizontal row (matching paper aesthetics!)
    plots = [
        {
            "title": "Depth AbsRel ↓",
            "ylim": (0.052, 0.124),
            "ticks": [0.06, 0.08, 0.10, 0.12],
            "fmt": lambda v: f"{v:.2f}",
            "end_fmt": lambda v: f"{v:.3f}",
            "vals": {
                "Ours":       [0.0622, 0.0621, 0.0632],
                "VGGT-Omega": [0.0715, 0.0683, 0.0733],
                "DA3-Giant":  [0.0854, 0.0801, 0.0870],
                "Pi3":        [0.0820, 0.0890, 0.1146],
            },
        },
        {
            "title": "Pose AUC@30° ↑",
            "ylim": (0.56, 0.85),
            "ticks": [0.60, 0.70, 0.80],
            "fmt": lambda v: f"{v:.2f}",
            "end_fmt": lambda v: f"{v:.3f}",
            "vals": {
                "Ours":       [0.8095, 0.8133, 0.8098],
                "VGGT-Omega": [0.7640, 0.7885, 0.7783],
                "DA3-Giant":  [0.7719, 0.7865, 0.7724],
                "Pi3":        [0.7502, 0.7251, 0.6000],
            },
        },
        {
            "title": "Trajectory ATE ↓",
            "ylim": (0.35, 1.88),
            "ticks": [0.4, 0.8, 1.2, 1.6],
            "fmt": lambda v: f"{v:.1f}",
            "end_fmt": lambda v: f"{v:.3f}",
            "vals": {
                "Ours":       [0.5178, 0.5331, 0.5284],
                "VGGT-Omega": [0.7353, 0.6475, 0.6627],
                "DA3-Giant":  [1.1453, 1.7134, 1.6347],
                "Pi3":        [0.6019, 0.6159, 0.8113],
            },
        },
        {
            "title": "3D F-Score ↑",
            "ylim": (0.30, 0.80),
            "ticks": [0.4, 0.5, 0.6, 0.7],
            "fmt": lambda v: f"{v:.1f}",
            "end_fmt": lambda v: f"{v:.3f}",
            "vals": {
                "Ours":       [0.7285, 0.7285, 0.7103],
                "VGGT-Omega": [0.6438, 0.6489, 0.5857],
                "DA3-Giant":  [0.7505, 0.7028, 0.5574],
                "Pi3":        [0.6496, 0.6138, 0.3615],
            },
        },
    ]

    gap_x = 24
    pw_card = (W - 216 - 3 * gap_x) // 4   # 408 px each
    ph_card = 472
    cy0, cy1 = 264, 264 + ph_card          # 264 .. 736

    for idx_p, spec in enumerate(plots):
        cx0 = 108 + idx_p * (pw_card + gap_x)
        cx1 = cx0 + pw_card

        a_c = ease_out_cubic((t - 0.10 * idx_p) / 0.45)
        dy_c = int(round((1.0 - a_c) * 14))

        d.rounded_rectangle([cx0, cy0 + dy_c, cx1, cy1 + dy_c], radius=16,
                            fill=CARD_RGB, outline=RULE_RGB, width=2)
        d.text(((cx0 + cx1) // 2, cy0 + 26 + dy_c), spec["title"],
               font=F(FONT_UNI_B, 23), fill=INK_RGB, anchor="ma")

        # Balanced near-square inner plot area (~278 x 318 px)
        px0, py0 = cx0 + 64, cy0 + 78 + dy_c
        px1, py1 = cx1 - 66, cy1 - 62 + dy_c
        xs = [px0 + 16, (px0 + px1) * 0.5, px1 - 16]
        y_lo, y_hi = spec["ylim"]

        def sy(v):
            return py1 - ((v - y_lo) / (y_hi - y_lo)) * (py1 - py0)

        # Horizontal grid + Y ticks
        for tv in spec["ticks"]:
            yy = int(round(sy(tv)))
            d.line([(px0, yy), (px1, yy)], fill=(234, 237, 241), width=1)
            d.text((px0 - 10, yy), spec["fmt"](tv), font=F(FONT_MONO_M, 14), fill=SUB_RGB, anchor="rm")

        # Vertical subtle guides + X ticks
        for xi, xlbl in zip(xs, ["512", "768", "1024"]):
            d.line([(xi, py0), (xi, py1)], fill=(244, 241, 239), width=1)
            d.text((xi, py1 + 14), xlbl, font=F(FONT_MONO_B, 15), fill=SUB_RGB, anchor="ma")
        d.text(((px0 + px1) // 2, py1 + 36), "Resolution (px)", font=F(FONT_REG, 13), fill=MUTED_RGB, anchor="ma")

        # Axes spines
        d.line([(px0, py0), (px0, py1), (px1, py1)], fill=(140, 148, 162), width=2)

        # Active vertical sweep cursor
        cur_x = lerp(xs[0], xs[2], sweep)
        d.line([(cur_x, py0), (cur_x, py1)], fill=blend_rgb(CARD_RGB, AMBER, 0.55), width=2)

        # Plot baselines first, WorldMirror 3 cleanly on top
        seg_u = sweep * 2.0
        for mkey, _lbl, col, is_dash, lw in reversed(methods):
            vals = spec["vals"][mkey]
            pts = [(xs[0], sy(vals[0]))]
            if seg_u <= 1.0:
                pts.append((lerp(xs[0], xs[1], seg_u), sy(lerp(vals[0], vals[1], seg_u))))
            else:
                pts.append((xs[1], sy(vals[1])))
                u2 = seg_u - 1.0
                pts.append((lerp(xs[1], xs[2], u2), sy(lerp(vals[1], vals[2], u2))))

            if is_dash:
                draw_dashed_polyline(d, pts, col, width=lw, dash=11, gap=6)
            else:
                d.line(pts, fill=col, width=lw, joint="curve")

            r_dot = 8 if mkey == "Ours" else 6
            reached = [0] + ([1] if seg_u >= 0.99 else []) + ([2] if seg_u >= 1.99 else [])
            for ni in reached:
                mx, my = xs[ni], sy(vals[ni])
                d.ellipse([mx - r_dot, my - r_dot, mx + r_dot, my + r_dot],
                          fill=col if mkey == "Ours" else CARD_RGB,
                          outline=CARD_RGB if mkey == "Ours" else col,
                          width=2 if mkey == "Ours" else 3)

            # Crisp 1024px end-point values (Ours + most-degraded baseline)
            if seg_u >= 1.98:
                if mkey == "Ours":
                    d.text((xs[2] + 10, sy(vals[2])), spec["end_fmt"](vals[2]),
                           font=F(FONT_MONO_B, 14), fill=col, anchor="lm")
                elif mkey == "Pi3" and idx_p in (0, 1, 3):
                    d.text((xs[2] + 10, sy(vals[2])), spec["end_fmt"](vals[2]),
                           font=F(FONT_MONO_M, 13), fill=col, anchor="lm")
                elif mkey == "DA3-Giant" and idx_p == 2:
                    d.text((xs[2] + 10, sy(vals[2])), spec["end_fmt"](vals[2]),
                           font=F(FONT_MONO_M, 13), fill=col, anchor="lm")

    # Refined editorial summary strip below (matches Act 6 visual language!)
    div_y = 804
    d.line([(108, div_y), (W - 108, div_y)], fill=RULE_RGB, width=2)
    mr_stats = [
        ("0.063", "Depth AbsRel at 1024 px",   CERULEAN),
        ("0.810", "Pose AUC@30° at 1024 px",   TEAL),
        ("0.710", "3D F-Score at 1024 px",     LAVENDER),
    ]
    col_w = (W - 216) // 3
    for idx, (num, ttl, col) in enumerate(mr_stats):
        a_f = ease_out_cubic((t - 4.1 - idx * 0.16) / 0.45)
        fx = 108 + idx * col_w
        dy = int(round((1.0 - a_f) * 16))
        draw_text_alpha(c, (fx, div_y + 34 + dy), num, F(FONT_BOLD, 66), col, alpha=a_f)
        draw_text_alpha(c, (fx, div_y + 114 + dy), ttl, F(FONT_BOLD, 25), INK_RGB, alpha=a_f)
    return c


# ---------------------------------------------------------------------------
# ACT 7: Atmospheric 3D Campus Drift + WorldMirror 3 Closing (74.7 - 79.2s, 4.5s)
# ---------------------------------------------------------------------------
@torch.no_grad()
def render_act7_outro(assets, t, dur):
    sc = assets["campus_3d"]
    p = t / dur
    az = math.radians(lerp(-62.0, -44.0, p))
    el = math.radians(lerp(40.0, 36.0, p))
    dist = lerp(2.45, 2.25, p)
    cam = sc.center + dist * np.array([math.cos(el) * math.cos(az), math.cos(el) * math.sin(az), math.sin(el)], dtype=np.float32)
    bg_3d = sc.render(cam, sc.center, sc.cols_rgb_t, fov_deg=40.0, splat_r=2, bg=BG_F)

    a_out = clamp01((dur - t) / 1.0)
    c = Image.blend(assets["paper_bg"], bg_3d, 0.16 * a_out)

    a_in = ease_out_quart(t / 0.65)
    a = a_in * a_out
    draw_text_alpha(c, (W // 2, 248 + int((1 - a_in) * 20)), "WorldMirror 3",
                    F(FONT_BOLD, 126), INK_RGB, alpha=a, anchor="ma")
    draw_text_alpha(c, (W // 2, 406 + int((1 - a_in) * 14)),
                    "Scalable Feed-Forward 3D Reconstruction with Geometry-Aware Sparse Attention",
                    F(FONT_REG, 29), SUB_RGB, alpha=a, anchor="ma")

    # Subtle divider + Authors, Affiliations & 5 Official Institutional Logos
    a_cred = ease_out_cubic((t - 0.25) / 0.60) * a_out
    if a_cred > 0.01:
        d = ImageDraw.Draw(c)
        rw = int(round(860 * a_cred))
        d.line([(W // 2 - rw // 2, 476), (W // 2 + rw // 2, 476)],
               fill=blend_rgb(BG_RGB, RULE_RGB, a_cred), width=2)
        draw_authors_line(c, W // 2, 514, AUTHORS_ROW1,
                          F(FONT_REG, 23), F(FONT_UNI_R, 15), INK_RGB, CERULEAN,
                          alpha=a_cred, gap=30, sup_dy=-5)
        draw_authors_line(c, W // 2, 556, AUTHORS_ROW2,
                          F(FONT_REG, 23), F(FONT_UNI_R, 15), INK_RGB, CERULEAN,
                          alpha=a_cred, gap=32, sup_dy=-5)
        draw_affils_line(c, W // 2, 616, AFFILS_ROW1,
                         F(FONT_REG, 19), F(FONT_UNI_B, 13), SUB_RGB, CERULEAN,
                         alpha=a_cred, gap=38, sup_dy=-4)
        draw_affils_line(c, W // 2, 648, AFFILS_ROW2,
                         F(FONT_REG, 19), F(FONT_UNI_B, 13), SUB_RGB, CERULEAN,
                         alpha=a_cred, gap=38, sup_dy=-4)
        draw_logo_strip(c, assets["logos"], W // 2, 774, logo_size=92, spacing=182,
                        base_alpha=a_cred)
    return c


# ---------------------------------------------------------------------------
# Master Timeline & Smooth Cross-Dissolves (108.3s)
# ---------------------------------------------------------------------------
SEGMENTS = [
    ("act0",          0.0,   5.0),   # Title + Authors + 5 Affiliations + 5 Institutional Logos
    ("act1a",         5.0,  18.0),   # Demo I  — 960-Frame Multi-Room Residence
    ("act1b",        18.0,  27.5),   # Demo II — Large-Scale Campus Aerial FPV (outdoor only, smooth deceleration)
    ("act2",         27.5,  31.8),   # Bridge 1: Question Hook -> 24-Layer Probing
    ("act3",         31.8,  43.8),   # Pure 24-layer probing emergence (heatmap + pose + 3D clouds)
    ("bridge_arch",  43.8,  46.8),   # Bridge 2: Three stages emerge -> Align attention to each stage
    ("act4",         46.8,  58.3),   # Exact 7R+10G+7S schedule + steady Figure 2 architecture
    ("bridge_hilb",  58.3,  61.1),   # Bridge 3: Serialize 3D tokens into 1D windows (Hilbert O(N))
    ("act5",         61.1,  74.1),   # 3D Hilbert unfolding + ScanNet++ multi-view (W=4096)
    ("bridge_scale", 74.1,  76.7),   # Bridge 4: Linear attention unlocks massive scale -> 2,000+ frames
    ("act6",         76.7,  84.7),   # 2,000f single-GPU scaling race
    ("bridge_bench", 84.7,  87.3),   # Bridge 5: Speed without compromise -> SOTA accuracy across scales
    ("act6b",        87.3,  95.8),   # Quantitative Results & Benchmarks (SpatialBench Medium/Dense + 360°)
    ("act6c",        95.8, 103.3),   # Multi-Resolution Generalization (512 -> 768 -> 1024 px)
    ("act7",        103.3, 108.3),   # 3D campus drift & closing with authors + 5 institutional logos
]
XFADE = 0.50
CUSTOM_XFADE = {
    "act1a": 0.65,   # Silky transition between Demo I and Demo II
    "act1b": 0.95,   # Unhurried cinematic dissolve from outdoor campus demo to Question Hook
    "act2":  0.60,   # Smooth glide from Question Hook into 24-layer Probing
}


def render_segment_frame(seg_id, assets, readers, t_local, dur):
    if seg_id == "act0":
        return render_act0_title(assets, t_local)
    elif seg_id == "act1a":
        return render_act1_demo(assets, readers["c2"], t_local, dur,
                                "960-Frame Multi-Room Residence",
                                "DRIFT-FREE GLOBAL FLOORPLAN  ·  SINGLE GPU", TEAL)
    elif seg_id == "act1b":
        return render_act1_demo(assets, readers["c1"], t_local, dur,
                                "Large-Scale Campus Aerial FPV",
                                "FEED-FORWARD 3D  ·  SINGLE GPU  ·  ZERO PRIORS", CERULEAN,
                                tail_ease=True)
    elif seg_id == "act2":
        return render_act2_question(assets, t_local)
    elif seg_id == "act3":
        return render_act3_emergence_v4(assets, t_local)
    elif seg_id == "bridge_arch":
        return render_bridge_arch(assets, t_local)
    elif seg_id == "act4":
        return render_act4_arch_v4(assets, t_local)
    elif seg_id == "bridge_hilb":
        return render_bridge_hilbert(assets, t_local)
    elif seg_id == "act5":
        return render_act5_hilbert_v4(assets, t_local)
    elif seg_id == "bridge_scale":
        return render_bridge_scaling(assets, t_local)
    elif seg_id == "act6":
        return render_act6_scaling_race(assets, t_local)
    elif seg_id == "bridge_bench":
        return render_bridge_benchmarks(assets, t_local)
    elif seg_id == "act6b":
        return render_act6b_benchmarks(assets, t_local)
    elif seg_id == "act6c":
        return render_act6c_multires(assets, t_local)
    elif seg_id == "act7":
        return render_act7_outro(assets, t_local, dur)
    raise ValueError(seg_id)


def render_timeline_frame(assets, readers, global_t):
    idx = len(SEGMENTS) - 1
    for i, (_, s0, s1) in enumerate(SEGMENTS):
        if s0 <= global_t < s1:
            idx = i
            break
    seg_id, s0, s1 = SEGMENTS[idx]
    img = render_segment_frame(seg_id, assets, readers, global_t - s0, s1 - s0)

    xf = CUSTOM_XFADE.get(seg_id, XFADE)
    if idx + 1 < len(SEGMENTS) and (s1 - global_t) < xf:
        nid, n0, n1 = SEGMENTS[idx + 1]
        alpha = ease_in_out_cubic(1.0 - (s1 - global_t) / xf)
        # Render next segment cleanly at t=0.0 so crossing s1 never snaps backwards in time
        img_next = render_segment_frame(nid, assets, readers, 0.0, n1 - n0)
        img = Image.blend(img, img_next, alpha)
    return img


def preview_keyframes():
    out_dir = "/tmp/wm3_promo/keyframes_v4"
    os.makedirs(out_dir, exist_ok=True)
    assets = load_assets()
    readers = {"c1": ClipReader(CLIP1_PATH, end_frame=CLIP1_END_FRAME), "c2": ClipReader(CLIP2_PATH)}
    samples = [
        ("00_title_authors.jpg",    3.5),
        ("01_demo1_multiroom.jpg",  7.3),
        ("02_demo2_fpv.jpg",       20.3),
        ("03_emerge_early.jpg",    37.3),
        ("04_emerge_mid.jpg",      41.0),
        ("05_emerge_full.jpg",     45.0),
        ("06_arch_overview.jpg",   47.2),
        ("07_arch_reg.jpg",        49.8),
        ("08_arch_global.jpg",     52.4),
        ("09_arch_sparse.jpg",     55.8),
        ("10_hilb_unfold.jpg",     61.0),
        ("11_hilb_w4096.jpg",      64.0),
        ("12_hilb_w2048.jpg",      66.8),
        ("13_outro_authors.jpg",   80.8),
    ]
    for fn, gt in samples:
        im = render_timeline_frame(assets, readers, gt)
        p = os.path.join(out_dir, fn)
        im.save(p, quality=92)
        print(f"Saved {p} (t={gt:.1f}s)")
    readers["c1"].close()
    readers["c2"].close()


def render_full_video():
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from synth_bgm import generate_bgm
    generate_bgm(BGM_WAV)

    assets = load_assets()
    readers = {"c1": ClipReader(CLIP1_PATH, end_frame=CLIP1_END_FRAME), "c2": ClipReader(CLIP2_PATH)}
    ff = imageio_ffmpeg.get_ffmpeg_exe()
    tmp_mp4 = "/tmp/wm3_promo/worldmirror3_promo_v4_1080p.mp4"

    cmd = [
        ff, "-y",
        "-f", "rawvideo", "-vcodec", "rawvideo",
        "-s", f"{W}x{H}", "-pix_fmt", "rgb24", "-r", str(FPS),
        "-i", "-",
        "-i", BGM_WAV,
        "-c:v", "libx264", "-preset", "medium", "-crf", "18",
        "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
        "-shortest", "-movflags", "+faststart",
        tmp_mp4,
    ]
    print(f"Rendering V4: {TOTAL_FRAMES} frames ({TOTAL_DUR:.1f}s @ {FPS}fps) on {DEVICE}...")
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    t0 = time.time()
    try:
        for fi in range(TOTAL_FRAMES):
            gt = fi / float(FPS)
            im = render_timeline_frame(assets, readers, gt)
            proc.stdin.write(im.tobytes())
            if (fi + 1) % 150 == 0 or fi == TOTAL_FRAMES - 1:
                el = time.time() - t0
                print(f"  Rendered {fi + 1}/{TOTAL_FRAMES} ({100*(fi+1)/TOTAL_FRAMES:.1f}%) · {(fi+1)/max(el,1e-6):.1f} fps · {el:.1f}s", flush=True)
        proc.stdin.close()
        err = proc.stderr.read().decode("utf-8", errors="replace")
        ret = proc.wait()
        if ret != 0:
            raise RuntimeError(f"ffmpeg failed ({ret}):\n{err[-1500:]}")
    finally:
        readers["c1"].close()
        readers["c2"].close()

    os.makedirs(os.path.dirname(OUT_MP4_ASSETS), exist_ok=True)
    shutil.copy2(tmp_mp4, OUT_MP4_ROOT)
    shutil.copy2(tmp_mp4, OUT_MP4_ASSETS)

    # Lightweight web-optimized copy (~60-85 MB)
    subprocess.run([
        ff, "-y", "-i", tmp_mp4,
        "-c:v", "libx264", "-preset", "medium", "-crf", "26", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", OUT_MP4_WEB,
    ], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    print(f"SUCCESS!\n  Master: {OUT_MP4_ROOT} ({os.path.getsize(OUT_MP4_ROOT)/1024/1024:.1f} MB)\n  Web:    {OUT_MP4_WEB} ({os.path.getsize(OUT_MP4_WEB)/1024/1024:.1f} MB)")


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--preview-keyframes", action="store_true")
    ap.add_argument("--render", action="store_true")
    args = ap.parse_args()
    if args.preview_keyframes:
        preview_keyframes()
    elif args.render:
        render_full_video()
    else:
        ap.print_help()
