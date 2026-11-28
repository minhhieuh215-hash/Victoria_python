"""
tools/fix_sea_map.py
Căn chỉnh chính xác kích thước & vị trí của data/vic2_gfx/map/colormap_water.png
cho khớp 100% với bản đồ data/map_data/provinces.png (8192x3616), đồng thời khử viền
bóng lục địa lệch màu bị lem ra biển.
"""
import os
import sys
import shutil
import numpy as np
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)
os.chdir(BASE_DIR)

WATER_PATH = os.path.join(BASE_DIR, "data", "vic2_gfx", "map", "colormap_water.png")
WATER_BAK = WATER_PATH + ".bak"
PROV_PATH = os.path.join(BASE_DIR, "data", "map_data", "provinces.png")

TARGET_W, TARGET_H = 2048, 904  # Đúng tỷ lệ 1:4 của provinces.png (8192 x 3616)


def main():
    if not os.path.exists(WATER_BAK):
        shutil.copy2(WATER_PATH, WATER_BAK)
        print(f"[BACKUP] Saved original water image to {WATER_BAK}")
    else:
        print(f"[BACKUP] Using existing backup {WATER_BAK}")

    # Luôn đọc từ bản gốc .bak để chạy lại nhiều lần không bị suy giảm chất lượng
    w_im = Image.open(WATER_BAK).convert("RGB")
    w_arr = np.array(w_im)
    wh, ww = w_arr.shape[:2]

    # Nhận diện phần nền lục địa đồng nhất trong ảnh biển (màu xám xanh ~121,160,170 ở tâm châu Phi)
    afr_rgb = w_arr[int(wh * 0.55), int(ww * 0.52)].astype(np.int32)
    land_w = np.abs(w_arr.astype(np.int32) - afr_rgb).sum(axis=2) < 22

    # Tạo mặt nạ đất liền thực từ provinces.png (thu nhỏ 8x: 1024 x 452 để tìm tham số khớp cực nhanh)
    from engine.map_loader import load_sea_colors
    sea_c, lake_c = load_sea_colors()
    p_im = Image.open(PROV_PATH).convert("RGB")
    pw, ph = p_im.size
    sw, sh = pw // 8, ph // 8
    p_small = np.array(p_im.resize((sw, sh), Image.Resampling.NEAREST))
    sea_all = sea_c | lake_c | {(0, 0, 0)}
    land_p = np.ones((sh, sw), dtype=bool)
    for r, g, b in sea_all:
        land_p &= ~((p_small[:, :, 0] == r) & (p_small[:, :, 1] == g) & (p_small[:, :, 2] == b))

    # Bước 1: Tìm tham số tỉ lệ (scale_y, offset_y, scale_x, offset_x) khớp lục địa tối đa (IoU cao nhất!)
    best_iou = -1.0
    best_params = (1.0, 0.0, 1.0, 0.0)
    lw_img = Image.fromarray((land_w * 255).astype(np.uint8))

    # Tìm thô theo trục Y trước (lệch chủ yếu theo vĩ độ Bắc-Nam)
    for sy in np.linspace(0.84, 1.06, 23):
        for oy in np.linspace(-0.08, 0.10, 19):
            # Tính vị trí crop/paste trên hệ tọa độ chuẩn hóa [0..1]
            canvas = np.zeros((sh, sw), dtype=bool)
            nh = max(1, int(round(sh * sy)))
            nw = sw
            rs = np.array(lw_img.resize((nw, nh), Image.Resampling.NEAREST)) > 128
            dy = int(round(sh * oy))
            y0_dst = max(0, dy)
            y1_dst = min(sh, dy + nh)
            y0_src = max(0, -dy)
            y1_src = y0_src + (y1_dst - y0_dst)
            if y1_dst > y0_dst:
                canvas[y0_dst:y1_dst, :] = rs[y0_src:y1_src, :]
                inter = (canvas & land_p).sum()
                union = (canvas | land_p).sum()
                iou = inter / max(1, union)
                if iou > best_iou:
                    best_iou = iou
                    best_params = (1.0, 0.0, sy, oy)

    # Tinh chỉnh cả X và Y xung quanh điểm tối ưu
    _, _, b_sy, b_oy = best_params
    for sx in np.linspace(0.96, 1.04, 9):
        for ox in np.linspace(-0.03, 0.03, 13):
            for sy in np.linspace(b_sy - 0.03, b_sy + 0.03, 13):
                for oy in np.linspace(b_oy - 0.025, b_oy + 0.025, 11):
                    canvas = np.zeros((sh, sw), dtype=bool)
                    nw = max(1, int(round(sw * sx)))
                    nh = max(1, int(round(sh * sy)))
                    rs = np.array(lw_img.resize((nw, nh), Image.Resampling.NEAREST)) > 128
                    dx = int(round(sw * ox))
                    dy = int(round(sh * oy))
                    x0_d, x1_d = max(0, dx), min(sw, dx + nw)
                    y0_d, y1_d = max(0, dy), min(sh, dy + nh)
                    x0_s, y0_s = max(0, -dx), max(0, -dy)
                    if x1_d > x0_d and y1_d > y0_d:
                        canvas[y0_d:y1_d, x0_d:x1_d] = rs[y0_s:y0_s + (y1_d - y0_d), x0_s:x0_s + (x1_d - x0_d)]
                        inter = (canvas & land_p).sum()
                        union = (canvas | land_p).sum()
                        iou = inter / max(1, union)
                        if iou > best_iou:
                            best_iou = iou
                            best_params = (sx, ox, sy, oy)

    sx, ox, sy, oy = best_params
    print(f"[ALIGN] Best IoU={best_iou:.4f} with sx={sx:.4f}, ox={ox:.4f}, sy={sy:.4f}, oy={oy:.4f}")

    # Bước 2: Khử sạch màu lục địa xám-xanh bằng Gaussian blur mượt kết hợp lan truyền màu biển thật
    from PIL import ImageFilter
    clean_w = w_arr.astype(np.float32).copy()
    # Mở rộng nhận diện lục địa (cả vùng sáng màu lục địa ở Bắc bán cầu)
    land_w = (np.abs(w_arr.astype(np.int32) - afr_rgb).sum(axis=2) < 34) | (
        (w_arr[:, :, 0].astype(np.int32) > 98) & (w_arr[:, :, 1].astype(np.int32) > 138)
    )
    valid = ~land_w
    for _ in range(3):
        inv = ~valid
        nxt = inv.copy()
        nxt[:-1, :] |= inv[1:, :]
        nxt[1:, :] |= inv[:-1, :]
        nxt[:, :-1] |= inv[:, 1:]
        nxt[:, 1:] |= inv[:, :-1]
        valid = ~nxt
    orig_ocean = valid.copy()

    # Lan truyền mượt màu biển thật vào vùng lục địa đã xóa
    for _ in range(140):
        missing = ~valid
        if not missing.any():
            break
        acc = np.zeros_like(clean_w)
        cnt = np.zeros((wh, ww), dtype=np.float32)
        for dy_s, dx_s in [(-1, 0), (1, 0), (0, -1), (0, 1)]:
            v_sh = np.roll(valid, (dy_s, dx_s), axis=(0, 1))
            c_sh = np.roll(clean_w, (dy_s, dx_s), axis=(0, 1))
            if dy_s == 1: v_sh[0, :] = False
            elif dy_s == -1: v_sh[-1, :] = False
            acc += c_sh * v_sh[:, :, None]
            cnt += v_sh.astype(np.float32)
        fillable = missing & (cnt > 0)
        if not fillable.any():
            break
        clean_w[fillable] = acc[fillable] / cnt[fillable, None]
        valid[fillable] = True

    # Làm mịn nhẹ phần mới lấp để chuyển sắc đại dương hoàn toàn tự nhiên không bị ô vuông
    raw_clean_im = Image.fromarray(np.clip(clean_w, 0, 255).astype(np.uint8))
    blur_arr = np.array(raw_clean_im.filter(ImageFilter.GaussianBlur(radius=6)), dtype=np.float32)
    clean_w = np.where(orig_ocean[:, :, None], clean_w, blur_arr)
    clean_im = Image.fromarray(np.clip(clean_w, 0, 255).astype(np.uint8))

    # Bước 3: Áp đúng phép biến đổi (sx, ox, sy, oy) vào kích thước chuẩn TARGET_W x TARGET_H (2048 x 904)
    nw_t = max(1, int(round(TARGET_W * sx)))
    nh_t = max(1, int(round(TARGET_H * sy)))
    rs_clean = np.array(clean_im.resize((nw_t, nh_t), Image.Resampling.BICUBIC))

    dx_t = int(round(TARGET_W * ox))
    dy_t = int(round(TARGET_H * oy))
    # Dùng màu đại dương trung bình ở mép trên/dưới để lấp phần mở rộng (cực Bắc / Nam Cực) mượt mà
    top_edge = rs_clean[0:1, :, :]
    bot_edge = rs_clean[-1:, :, :]
    out = np.zeros((TARGET_H, TARGET_W, 3), dtype=np.uint8)
    out[:max(0, dy_t), :, :] = np.array(Image.fromarray(top_edge).resize((TARGET_W, max(1, dy_t))))[:max(0, dy_t)] if dy_t > 0 else 0
    bot_start = min(TARGET_H, dy_t + nh_t)
    if bot_start < TARGET_H:
        out[bot_start:, :, :] = np.array(Image.fromarray(bot_edge).resize((TARGET_W, TARGET_H - bot_start)))

    x0_d, x1_d = max(0, dx_t), min(TARGET_W, dx_t + nw_t)
    y0_d, y1_d = max(0, dy_t), min(TARGET_H, dy_t + nh_t)
    x0_s, y0_s = max(0, -dx_t), max(0, -dy_t)
    out[y0_d:y1_d, x0_d:x1_d] = rs_clean[y0_s:y0_s + (y1_d - y0_d), x0_s:x0_s + (x1_d - x0_d)]
    # Điền mép trái/phải nếu có dịch X
    if x0_d > 0:
        out[:, :x0_d] = out[:, x0_d:x0_d + 1]
    if x1_d < TARGET_W:
        out[:, x1_d:] = out[:, x1_d - 1:x1_d]

    Image.fromarray(out).save(WATER_PATH)
    print(f"[OK] Saved aligned ocean texture ({TARGET_W}x{TARGET_H}) to {WATER_PATH}!")


if __name__ == "__main__":
    main()
