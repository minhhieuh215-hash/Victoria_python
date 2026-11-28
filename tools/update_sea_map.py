"""
tools/update_sea_map.py
Cập nhật bản đồ lịch sử 1836 chuẩn Victoria 3 (luôn đọc từ bản gốc compiled_states.json.bak):
- Đông Nam Á: Xiêm (SIA) + chư hầu CMI/CHP, Miến Điện (BUR), Johore (JOH) + Singapore của GBR,
  Aceh (ACE 21/21), Kutai mở rộng (KTI 41, DEI 7), Đông Timor (POR 3), Lanfang/Brunei/Bulungan/DEI/PHI/PPU
- Đông Bắc Ấn Độ: gộp toàn bộ Assam/Manipur/Naga/Kuki/Meghalaya/Tripura vào East India Company (BIC)
- Afghanistan (AFG) & Ba Tư (PER) & Kalat (KAL gồm cả Quetta!) & Makran (MAK) & Đế chế Sikh (PAN)
- Úc: gộp đất hoang nội địa vào NSW/SAS/WAS, chỉ giữ lại Noongar (NNG) góc Tây Nam cần khai phá
- Trung Á & Kazakhs: Syrdarya (phần Kokand) -> Bukhara (BUK); Kirghizia -> Kokand (KOK);
  Khiva (KHI) gồm Khiva + Turkmenia + Merz + phần Uralsk; gộp KZH/OZH/UZH thành Kazakhs (KZH, decentralized cần khai phá)
- Ả Rập: Yemen thống nhất (YEM) giữ 5 tỉnh Asir của Hedjaz; xóa bỏ Jabal Shammar (JAB) chia lại STATE_HAIL cho
  Ai Cập (EGY), Ottoman (TUR), Hedjaz (HDJ) và Nejd (NEJ) khớp chuẩn bản đồ mẫu!
"""
import json
import os
import shutil
from collections import Counter
import numpy as np
from PIL import Image

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
STATES_PATH = os.path.join(BASE_DIR, "data", "compiled_states.json")
BACKUP_PATH = os.path.join(BASE_DIR, "data", "compiled_states.json.bak")
COUNTRIES_FULL_PATH = os.path.join(BASE_DIR, "data", "countries_full.json")
PROV_IMG_PATH = os.path.join(BASE_DIR, "data", "map_data", "provinces.png")

# 1. Quy tắc gộp theo TAG cũ cho từng bang
SEA_REMAP = {
    # Đông Nam Á
    "STATE_LAOS":                 {},  # Giữ SIA / CHP / LUA (CMI & CHP là chư hầu của Siam)
    "STATE_SHAN_STATES":          {"SHS": "BUR"},
    "STATE_MANDALAY":             {"KKI": "BUR"},
    "STATE_ARAKAN":               {"KKI": "BIC"},
    "STATE_PEGU":                 {"DEN": "BIC"},
    "STATE_MALAYA":               {"SEL": "JOH", "PRK": "JOH"},
    "STATE_ACEH":                 {"SAK": "ACE", "DEI": "ACE"},
    "STATE_NORTH_SUMATRA":        {"SAK": "DEI", "JMB": "DEI"},
    "STATE_CENTRAL_JAVA":         {"SRK": "DEI", "YOG": "DEI"},
    "STATE_SUNDA_ISLANDS":        {"BAL": "DEI"},
    "STATE_WEST_BORNEO":          {"STG": "LAN", "SMB": "LAN", "PON": "LAN", "DEI": "LAN"},
    "STATE_EAST_BORNEO":          {"DEI": "KTI", "BNJ": "KTI"},
    "STATE_NORTH_BORNEO":         {"SUL": "BRU"},
    "STATE_CELEBES":              {"SLW": "DEI", "TID": "DEI", "BTN": "DEI"},
    "STATE_MOLUCCAS":             {"TID": "DEI"},
    "STATE_WESTERN_NEW_GUINEA":   {"PPU": "DEI", "TID": "DEI"},
    "STATE_LUZON":                {"SUL": "PHI"},
    "STATE_MINDANAO":             {"SUL": "PHI", "MGD": "PHI"},
    # Đông Bắc Ấn Độ
    "STATE_ASSAM":                {"MGH": "BIC", "NGA": "BIC", "KKI": "BIC", "ASM": "BIC", "TIP": "BIC", "MNP": "BIC"},
    "STATE_WEST_BENGAL":          {"COO": "BIC"},
    # Afghanistan, Kalat (gồm Quetta!), Ba Tư & Đế chế Sikh
    "STATE_KABUL":                {"KAB": "AFG", "KAF": "AFG"},
    "STATE_KANDAHAR":             {"KAN": "AFG"},
    "STATE_HERAT":                {"HER": "AFG"},
    "STATE_CENTRAL_HIGHLANDS":    {"KAB": "AFG", "HER": "AFG", "KAN": "AFG"},
    "STATE_BALKH":                {"KUN": "AFG", "MAI": "AFG", "BUK": "AFG"},
    "STATE_NORTHERN_BALUCHISTAN": {"KAN": "AFG"},
    "STATE_QUETTA":               {"KAN": "KAL", "KAB": "KAL"},  # Quetta thuộc Kalat!
    "STATE_PASHTUNISTAN":         {"KAB": "AFG", "CHT": "PAN"},
    "STATE_KASHMIR":              {"CHT": "PAN", "LAD": "PAN", "KAS": "PAN"},
    "STATE_BALUCHISTAN":          {"KAN": "KAL", "OMA": "MAK"},
    "STATE_SISTAN":               {"MAK": "PER", "KAN": "PER", "OMA": "PER"},
    "STATE_LARISTAN":             {"OMA": "PER", "BHN": "PER"},
    # Úc (gộp đất nội địa, chỉ giữ Noongar NNG ở góc Tây Nam cần khai phá!)
    "STATE_NORTHERN_TERRITORY":   {"WTI": "NSW"},
    "STATE_SOUTH_AUSTRALIA":      {"WTI": "SAS", "KAU": "SAS"},
    "STATE_WESTERN_AUSTRALIA":    {"WTI": "WAS", "MRN": "WAS"},
    # Trung Á & Kazakhs (KZH decentralized)
    "STATE_TURKMENIA":            {"TRM": "KHI"},
    "STATE_MERZ":                 {"TRM": "KHI"},
    "STATE_KHIVA":                {"TRM": "KHI", "KZH": "KHI"},
    "STATE_URALSK":               {"TRM": "KHI"},  # KZH giữ phần phía Bắc Uralsk, RUS giữ phần Nga, KHI giữ phần Turkmen/Uralsk!
    "STATE_SYRDARYA":             {"KOK": "BUK", "OZH": "KZH", "UZH": "KZH"},  # Syrdarya thuộc Bukhara + phần thảo nguyên cho Kazakhs!
    "STATE_KIRGHIZIA":            {"CHI": "KOK"},  # Toàn bộ Kirghizia thuộc Kokand!
    "STATE_AKMOLINSK":            {"OZH": "KZH"},
    "STATE_SEMIRECHE":            {"OZH": "KZH"},
    "STATE_CHELYABINSK":          {"OZH": "KZH"},
    "STATE_AKTOBE":               {},
    "STATE_SAMARA":               {},
    # Ả Rập: Yemen thống nhất (giữ 5 tỉnh HDJ) & xóa bỏ Jabal Shammar (STATE_HAIL chia động bên dưới!)
    "STATE_YEMEN":                {"ZAI": "YEM", "MAH": "YEM", "KAT": "YEM", "LAH": "YEM"},
    "STATE_HAIL":                 {},
}

# 2. Quy tắc chính xác tới từng mã màu Hex tỉnh
PROVINCE_HEX_OVERRIDES = {
    "STATE_MALAYA": {
        "08673B": "JOH",  # Penang -> Johore
        "8080B0": "JOH",  # Malacca -> Johore
        "C00130": "GBR",  # Singapore -> United Kingdom (GBR)!
    },
    "STATE_EAST_BORNEO": {
        "EA35E9": "DEI", "0ED6AA": "DEI", "DB778E": "DEI", "496AEF": "DEI",
        "DF0BCF": "DEI", "9B7A4D": "DEI", "E9E984": "DEI",
    },
    "STATE_SUNDA_ISLANDS": {
        "908090": "DEI", "929145": "DEI", "7D205E": "DEI",
        "7F4592": "POR", "3CCE91": "POR", "4EE71E": "POR",
    },
}


def compute_hail_split(hail_po):
    """Chia toàn bộ các tỉnh JAB trong STATE_HAIL cho EGY / TUR / HDJ / NEJ khớp sát ảnh mẫu #5 (không còn Jabal Shammar!)."""
    p_arr = np.array(Image.open(PROV_IMG_PATH).convert("RGB"))
    u32 = (p_arr[:, :, 0].astype(np.uint32) << 16) | (p_arr[:, :, 1].astype(np.uint32) << 8) | p_arr[:, :, 2].astype(np.uint32)
    x0, x1, y0, y1 = 4880, 5240, 1250, 1560
    sub = u32[y0:y1, x0:x1]

    res = {}
    for hx, old_ow in hail_po.items():
        if old_ow != "JAB":
            res[hx.upper()] = old_ow
            continue
        k = int(hx, 16)
        ys, xs = np.nonzero(sub == k)
        if len(xs) == 0:
            res[hx.upper()] = "NEJ"
            continue
        cx = float(xs.mean() + x0)
        cy = float(ys.mean() + y0)

        # Đường biên giới chuẩn theo tọa độ ảnh mẫu #5 trên lưới diag_hail.png:
        # 1. Mũi Đông Bắc của Ai Cập (Syrian Desert salient): từ (4935, 1395) hướng lên phải tới (5025, 1345) và phía trên (y < 1385)
        egy_south_y = 1398.0 - 0.52 * (cx - 4935.0)
        # 2. Biên giới phía Nam của Ottoman Iraq (TUR): chéo từ (4970, 1372) xuống phải tới (5150, 1455)
        tur_south_y = 1372.0 + 0.46 * (cx - 4970.0)

        if cx < 5028.0 and cy < egy_south_y and cy < 1395.0:
            res[hx.upper()] = "EGY"
        elif cy < tur_south_y:
            res[hx.upper()] = "TUR"
        elif cx < 4982.0 and cy < 1485.0:
            # 1 phần phía Tây Hail (giáp vịnh Aqaba / Bắc Hedjaz) thuộc Hedjaz (HDJ)!
            res[hx.upper()] = "HDJ"
        else:
            # Phần lõi rộng phía Nam/Đông Nam nhập thẳng vào Nejd (NEJ)!
            res[hx.upper()] = "NEJ"
    return res


def main():
    if not os.path.exists(BACKUP_PATH):
        shutil.copy2(STATES_PATH, BACKUP_PATH)
        print(f"[BACKUP] Created backup at {BACKUP_PATH}")
    else:
        print(f"[BACKUP] Reading clean baseline from {BACKUP_PATH}")

    with open(BACKUP_PATH, "r", encoding="utf-8") as f:
        data = json.load(f)

    # Tính trước chia tỉnh STATE_HAIL (xóa Jabal Shammar!)
    hail_overrides = compute_hail_split(data["STATE_HAIL"]["province_owners"])
    PROVINCE_HEX_OVERRIDES["STATE_HAIL"] = hail_overrides

    total_provs_changed = 0
    for st_name, remap in SEA_REMAP.items():
        st = data.get(st_name)
        if not st:
            print(f"[WARN] Missing state: {st_name}")
            continue
        po = st.get("province_owners", {})
        before = dict(Counter(po.values()))
        changed = 0
        hex_ov = PROVINCE_HEX_OVERRIDES.get(st_name, {})
        for pid, old_owner in list(po.items()):
            pid_u = pid.upper()
            new_owner = old_owner
            if old_owner in remap:
                new_owner = remap[old_owner]
            if pid_u in hex_ov:
                new_owner = hex_ov[pid_u]
            if new_owner != old_owner:
                po[pid] = new_owner
                changed += 1
        total_provs_changed += changed
        after_cnt = Counter(po.values())
        if after_cnt:
            st["owner"] = after_cnt.most_common(1)[0][0]
        print(f"  {st_name:26s}: {before} -> {dict(after_cnt)} (owner={st['owner']}, changed={changed})")

    with open(STATES_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)

    # Cập nhật Kazakhs (KZH) là nước cần phải khai phá (decentralized) trong data/countries_full.json!
    if os.path.exists(COUNTRIES_FULL_PATH):
        with open(COUNTRIES_FULL_PATH, "r", encoding="utf-8") as f_cf:
            cf = json.load(f_cf)
        if "KZH" in cf:
            cf["KZH"]["type"] = "decentralized"
            with open(COUNTRIES_FULL_PATH, "w", encoding="utf-8") as f_cf:
                json.dump(cf, f_cf, ensure_ascii=False, indent=2)
            print("[OK] Marked KZH (Kazakhs) as decentralized (colonizable) in countries_full.json")

    overrides = {}
    for st_name in SEA_REMAP:
        st = data.get(st_name)
        if not st:
            continue
        for hex_pid, new_owner in st.get("province_owners", {}).items():
            overrides[hex_pid.upper()] = new_owner

    overrides_path = os.path.join(BASE_DIR, "data", "sea_map_overrides.json")
    with open(overrides_path, "w", encoding="utf-8") as f:
        json.dump(overrides, f, ensure_ascii=False, indent=2)

    print(f"[OK] Updated {len(SEA_REMAP)} states ({total_provs_changed} provinces reassigned).")
    print(f"[OK] Wrote {len(overrides)} province overrides to {overrides_path}.")


if __name__ == "__main__":
    main()
