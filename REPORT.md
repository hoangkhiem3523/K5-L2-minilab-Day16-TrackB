# Báo cáo tổng hợp Day 16 · Đề B · Tìm tình huống hiếm từ mô tả ngôn ngữ

> **Tài liệu tổng hợp 1 tệp** phục vụ nộp bài GitHub và trình bày demo cho lớp. Toàn bộ số liệu khớp 100% với `submission.json`, `data_manifest.csv`, `evidence/selected.csv` và các tệp minh chứng trong `outputs/`.

---

## 1. Thông tin bài nộp & Cấu hình thử nghiệm

| Trường cấu hình | Giá trị |
| --- | --- |
| **Mã nhóm (`group_id`)** | `2A202603244` |
| **Đề (`track`) / Trạng thái (`status`)** | `B` / `completed` |
| **Kho dữ liệu (`pool`)** | `coco-2017-merged-800` (800 ảnh tĩnh) |
| **Đơn vị đánh giá (`evaluation_unit`)** | `image` |
| **Tình huống (`scenario`)** | **Người ngồi trên ghế dài cùng với chó** |
| **Ngưỡng / K đánh giá** | Đánh giá **toàn kho 800 ảnh** (nhị phân, ngưỡng `Proposed >= 0.72`) và **Top-K (`K = 10`)** theo mẫu `evidence/selected.csv` |
| **Tính lặp lại (`seed`)** | `null` (tất định — deterministic) cho cả `baseline` và `proposed` |

**Quy tắc xác minh thủ công (`verification_rule`):**
> Ảnh tĩnh phải thấy rõ đồng thời cả 3 đối tượng: **người (`person`)**, **ghế dài (`bench`)** và **chó (`dog`)**. Người phải **đang ngồi trên ghế dài** (không tính người đứng, đi ngang qua hoặc ngồi ghế nhựa gác chân), và con chó nằm/ngồi ngay trên ghế dài cùng người, trên đùi người hoặc ở sát cạnh chân ghế dài của người đó. Loại trừ trường hợp ghế dài hoặc chó ở xa không liên quan trong khung hình.

*(Lưu ý học thuật: Vì dữ liệu là ảnh tĩnh `image`, bài làm chỉ xác minh quan hệ không gian và tư thế tại thời điểm chụp, không suy diễn hành vi kéo dài theo thời gian).*

---

## 2. Dữ liệu & Quyền sử dụng (`data_manifest.csv`)

* **Cách chốt kho (`split_rule`):** Chốt cứng 800 ảnh độc lập (`role = pool: 800`, `excluded: 0`) trước khi chạy tìm kiếm:
  * **550 ảnh COCO val2017:** gộp từ `coco250`, `coco250_calib`, `coco250_test`, loại trùng theo `image_id`.
  * **250 ảnh COCO train2017** (lấy mẫu phân tầng cố định `seed = 42`): `50` ảnh `person+bench+dog`, `100` ảnh `person+dog` (không `bench`), `100` ảnh `person+bench` (không `dog`).
* **Kiểm định quyền sử dụng:** `rights_status = allowed` (800/800), `approved_use = lab`, `share_allowed = no` (800/800). Ảnh gốc `.jpg` chỉ tải về thư mục cục bộ `data_images/` (đã chặn bởi `.gitignore`), **không** đẩy lên GitHub.
* **Phân bố 6 giấy phép Creative Commons 2.0 (800 ảnh):**

| Giấy phép (`license_ref`) | Số ảnh | Tỷ lệ |
| --- | ---: | ---: |
| CC BY-NC-SA 2.0 (`by-nc-sa/2.0`) | 231 | 28.9% |
| CC BY-NC-ND 2.0 (`by-nc-nd/2.0`) | 214 | 26.8% |
| CC BY 2.0 (`by/2.0`) | 123 | 15.4% |
| CC BY-NC 2.0 (`by-nc/2.0`) | 120 | 15.0% |
| CC BY-SA 2.0 (`by-sa/2.0`) | 66 | 8.2% |
| CC BY-ND 2.0 (`by-nd/2.0`) | 46 | 5.8% |
| **Tổng cộng** | **800** | **100.0%** |

---

## 3. Phương pháp đối chứng: `Baseline` vs `Proposed`

### 3.1. `Baseline` — YOLO11s lọc đồng xuất hiện tên lớp (không xét vị trí)
1. Chạy `YOLO11s` trên từng ảnh trong 800 ảnh, chỉ giữ 3 lớp COCO: `person (0)`, `bench (13)`, `dog (16)` với ngưỡng `conf >= 0.25`.
2. Đánh giá nhị phân toàn kho: dự đoán **Dương (`1`)** nếu ảnh có đủ cả 3 lớp (`n_classes == 3`, tổng 36/800 ảnh), ngược lại **Âm (`0`)**.
3. Xếp hạng Top-10: ưu tiên `n_classes` giảm dần, sau đó theo tổng độ tự tin `p_max + b_max + d_max` (bỏ qua hoàn toàn tọa độ không gian).

### 3.2. `Proposed` — OpenCLIP `ViT-B-32` + YOLO11s quy tắc không gian 2D
1. **Nhánh ngữ nghĩa (OpenCLIP `ViT-B-32`, `openai`):** Mã hóa 3 câu mô tả tiếng Anh chuẩn hóa (*"a photo of a person sitting on a bench with a dog"*, *"a person seated on a park bench next to a dog"*, *"someone sitting on a bench together with their dog"*), lấy trung bình vector truy vấn, tính cosine similarity với 800 ảnh và chuẩn hóa min–max về `[0, 1]` (`clip_norm`).
2. **Nhánh quan hệ không gian 2D (YOLO11s, `conf >= 0.20`):** Xét mọi bộ ba `(person, bench, dog)` trong ảnh:
   * Điểm `person–bench` (`pb_score`): kết hợp khoảng cách cạnh, tỷ lệ chồng lấn diện tích, tỷ lệ giao ngang và kiểm tra vị trí tâm dọc (ưu tiên tư thế ngồi, phạt tư thế đứng cao tách biệt).
   * Điểm `dog–(person ∪ bench)` (`d_prox`): đo khoảng cách chuẩn hóa theo đường chéo từ hộp `dog` đến vùng hợp `person ∪ bench`.
   * Ảnh thiếu 1 trong 3 lớp bị giới hạn `spatial_score <= 0.30`.
3. **Hợp nhất tất định:** `proposed_score = 0.50 × clip_norm + 0.50 × spatial_score`. Đánh giá nhị phân toàn kho với ngưỡng `proposed_score >= 0.72` (tổng 26/800 ảnh dự đoán Dương).

---

## 4. Kết quả đánh giá toàn kho 800 ảnh (F1-score & Confusion Matrix)

Kiểm định thủ công toàn bộ ứng viên trên kho 800 ảnh xác định được **23 ảnh thực sự đúng (GT Positive)** và **777 ảnh không phải tình huống (GT Negative)**.

| Thông số đánh giá (toàn kho 800 ảnh) | `Baseline` (YOLO 3 lớp, `conf >= 0.25`) | `Proposed` (CLIP + Spatial `>= 0.72`) | Chênh lệch (Δ) |
| --- | :---: | :---: | :---: |
| **TP** (Dự đoán đúng tình huống) | 21 | **21** | 0 |
| **FP** (Báo nhầm — ảnh sai) | 15 | **5** | **-10 (-66.7% FP)** |
| **FN** (Bỏ sót ảnh đúng) | 2 | **2** | 0 |
| **TN** (Loại đúng ảnh âm) | 762 | **772** | **+10** |
| **Tổng số ảnh sai (`FP + FN`)** | **17** | **7** | **-10 (-58.8% tổng lỗi)** |
| **Precision** | 58.33% (`21/36`) | **80.77% (`21/26`)** | **+22.44%** |
| **Recall** | 91.30% (`21/23`) | **91.30% (`21/23`)** | 0.00% |
| **F1-score** | **71.19%** | **85.71%** | **+14.52%** |
| **Accuracy** | 97.88% | **99.12%** | **+1.24%** |
| **Specificity** | 98.07% | **99.36%** | **+1.29%** |
| **FPR** (Tỷ lệ báo động giả) | 1.93% | **0.64%** | **-1.29% (giảm 3×)** |

---

## 5. Đối chiếu toàn bộ 17 ảnh SAI của `Baseline` với `Proposed`

Trong toàn bộ 800 ảnh, `Baseline` mắc **17 lỗi** (`15 FP` + `2 FN`). `Proposed` **sửa đúng được 11 / 17 lỗi (64.7%)** (gồm **10/15 FP** và **1/2 FN**), chỉ phát sinh đúng **1 lỗi mới** (`coco-train-000000222470`, FN với `score = 0.677`).

| # | `sample_id` | Lỗi của `Baseline` | `Baseline` (`sum`) | `Proposed` (`score` · `clip` · `sp`) | Kết quả xử lý của `Proposed` |
| :---: | --- | :---: | :---: | :---: | --- |
| 1 | `coco-train-000000216051` | **FN** (Bỏ sót) | Âm (`1.541`) | Dương (`0.795` · `0.301` · `0.803`) | **ĐÃ SỬA (Cứu đúng ca ngồi ôm chó)** |
| 2 | `coco-train-000000435414` | **FP** (Báo nhầm) | Dương (`2.746`) | Âm (`0.586` · `0.284` · `0.443`) | **ĐÃ SỬA (Loại đúng — người đứng, ghế trống)** |
| 3 | `coco-train-000000329661` | **FP** (Báo nhầm) | Dương (`2.699`) | Âm (`0.650` · `0.279` · `0.588`) | **ĐÃ SỬA (Loại đúng — người đứng cạnh bàn)** |
| 4 | `coco-train-000000081128` | **FP** (Báo nhầm) | Dương (`2.537`) | Âm (`0.541` · `0.261` · `0.432`) | **ĐÃ SỬA (Loại đúng — người che ô đi bộ)** |
| 5 | `coco-train-000000401163` | **FP** (Báo nhầm) | Dương (`2.506`) | Âm (`0.695` · `0.313` · `0.563`) | **ĐÃ SỬA (Loại đúng — chó nằm rất xa ghế)** |
| 6 | `coco-train-000000337525` | **FP** (Báo nhầm) | Dương (`2.458`) | Âm (`0.704` · `0.242` · `0.819`) | **ĐÃ SỬA (Loại đúng — chó nhảy thi, không có ghế dài)** |
| 7 | `coco-train-000000390348` | **FP** (Báo nhầm) | Dương (`2.298`) | Âm (`0.582` · `0.293` · `0.404`) | **ĐÃ SỬA (Loại đúng — người đứng sau xe máy)** |
| 8 | `coco-train-000000304758` | **FP** (Báo nhầm) | Dương (`2.175`) | Âm (`0.645` · `0.298` · `0.513`) | **ĐÃ SỬA (Loại đúng — ngồi xổm trên bậc đá)** |
| 9 | `coco-train-000000354921` | **FP** (Báo nhầm) | Dương (`2.129`) | Âm (`0.503` · `0.252` · `0.385`) | **ĐÃ SỬA (Loại đúng — người đứng dắt chó)** |
| 10 | `coco-train-000000000109` | **FP** (Báo nhầm) | Dương (`1.998`) | Âm (`0.460` · `0.222` · `0.399`) | **ĐÃ SỬA (Loại đúng — góc trên cao, ghế trống)** |
| 11 | `coco-train-000000127659` | **FP** (Báo nhầm) | Dương (`1.767`) | Âm (`0.586` · `0.225` · `0.642`) | **ĐÃ SỬA (Loại đúng — sân ga, người đứng xa)** |
| 12 | `coco-train-000000360045` | **FP** (Báo nhầm) | Dương (`2.832`) | Dương (`0.809` · `0.292` · `0.860`) | Vẫn sai (ngồi ghế nhựa, gác chân lên ghế dài) |
| 13 | `coco-train-000000186000` | **FP** (Báo nhầm) | Dương (`2.668`) | Dương (`0.875` · `0.315` · `0.914`) | Vẫn sai (chồng lấn 2D — người đứng sau ghế) |
| 14 | `coco-train-000000350299` | **FP** (Báo nhầm) | Dương (`2.626`) | Dương (`0.914` · `0.336` · `0.923`) | Vẫn sai (chồng lấn 2D — người đi bộ sau ghế) |
| 15 | `coco-train-000000048014` | **FP** (Báo nhầm) | Dương (`2.431`) | Dương (`0.783` · `0.310` · `0.748`) | Vẫn sai (dắt chó đi ngang qua sát ghế có người) |
| 16 | `coco-train-000000328368` | **FP** (Báo nhầm) | Dương (`2.413`) | Dương (`0.763` · `0.344` · `0.595`) | Vẫn sai (người đứng ngay sát ghế trống) |
| 17 | `coco-train-000000365340` | **FN** (Bỏ sót) | Âm (`1.395`) | Âm (`0.611` · `0.239` · `0.643`) | Vẫn sai (nhóm ngồi ghế rất nhỏ ở nền xa) |

---

## 6. Kết quả Top-K (`K = 10`) theo mẫu `evidence/selected.csv` & Ablation Study

### 6.1. So sánh xếp hạng Top-10 (`evidence/selected.csv`)
| Chỉ số Top-10 | `Baseline` | `Proposed` | Chênh lệch (Δ) |
| --- | :---: | :---: | :---: |
| **Precision@5** | 40.0% (`2/5`) | **60.0% (`3/5`)** | **+20.0%** |
| **Precision@10** | 50.0% (`5/10`) | **80.0% (`8/10`)** | **+30.0%** |
| **Recall_pooled@10** (trên 8 mẫu dương trong hợp 13 ảnh) | 62.5% (`5/8`) | **100.0% (`8/8`)** | **+37.5%** |
| **F1_pooled@10** | 55.6% | **88.9%** | **+33.3%** |
| **AP@10** | 29.1% | **80.7%** | **+51.6%** |
| **NDCG@10** | 49.5% | **92.5%** | **+43.0%** |
| **MRR** (hạng ảnh đúng đầu tiên) | 0.500 (`#2`) | **1.000 (`#1`)** | **+0.500** |

### 6.2. Thí nghiệm tách biến (Ablation Study 4 mô hình trên cùng kho 800 ảnh, K = 10)
| Cấu hình | Precision@5 | Precision@10 | Nhận xét kỹ thuật |
| --- | :---: | :---: | --- |
| 1. `Baseline` (YOLO lọc lớp) | 2/5 (40%) | 5/10 (50%) | Không kiểm soát vị trí & tư thế |
| 2. `CLIP thuần` (`1.0 CLIP`) | 3/5 (60%) | 4/10 (40%) | Lỗi *bag-of-concepts* (đưa cả ảnh `246575` không có người vào `#8`) |
| 3. `YOLO Spatial thuần` (`1.0 Spatial`) | **5/5 (100%)** | **8/10 (80%)** | Đầu bảng sạch nhất — chứng minh **quy tắc không gian** là động lực tăng chính |
| 4. `Proposed` (`0.5 CLIP + 0.5 Spatial`) | 3/5 (60%) | **8/10 (80%)** | Giữ `8/10` đồng thời mở rộng tìm kiếm ngôn ngữ tự do (*open-vocabulary*) |

---

## 7. Hướng dẫn chạy lại & Demo tương tác

```bash
# 1. Tải 800 ảnh COCO về cục bộ (kiểm SHA-256, không đẩy lên git)
python3 scripts/download_images.py

# 2. Chạy đối chứng Baseline vs Proposed (tất định, seed = null)
python3 scripts/run_retrieval.py

# 3. Tạo chỉ mục OpenCLIP cho tìm kiếm tự do (nếu chưa có outputs/clip_embeddings.npz)
python3 scripts/build_clip_index.py

# 4. Mở giao diện demo tương tác tại http://127.0.0.1:8765/demo_ui.html
python3 scripts/serve_demo.py
```

---

## 8. Giới hạn & Hướng cải tiến

1. **Lỗi chồng lấn chiều sâu 2D (`350299`, `186000`):** Ảnh 2D không có trục chiều sâu $Z$, nên người đi bộ/đứng ở hậu cảnh sau ghế dài có hộp 2D chồng lấn lên hộp ghế.
   * *Hướng khắc phục:* Kết hợp **YOLO11-Pose** (kiểm tra góc gập hông/gối để phân biệt *ngồi* vs *đứng*) hoặc bản đồ chiều sâu (**Depth Anything**).
2. **Lỗi tinh vi về vật thể ngồi (`360045` — ngồi ghế nhựa, gác chân lên ghế dài):**
   * *Hướng khắc phục:* Dùng **VLM (Qwen2.5-VL / Gemini Vision)** làm tầng hậu kiểm (re-ranker) cho các ảnh vượt ngưỡng `Proposed` theo đúng câu `verification_rule`.
3. **Tài liệu tham khảo:** Radford et al. (2021) *CLIP* (ICML 2021); Lin et al. (2014) *MS COCO* (ECCV 2014); Ultralytics *YOLO11* (2024).
