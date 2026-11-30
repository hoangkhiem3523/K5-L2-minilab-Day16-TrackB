# Day 16 · Đề B · Tìm tình huống hiếm từ mô tả

Biến mô tả tình huống thành tiêu chí để kiểm từng kết quả tìm kiếm. So sánh hai cách tìm trên cùng kho. Đây là bài làm theo nhóm.

## Nộp bài theo 4 bước

1. Sao chép cả thư mục mẫu của đề B. Giữ nguyên tên tệp và tiêu đề cột CSV.
2. Mở `submission.json`. Điền mã nhóm vào `group_id` và cấu hình thử nghiệm vào mục `protocol`. Giữ nguyên `schema` và `track`. Đổi `status` thành `completed` nếu đã hoàn thành, hoặc `partial` nếu nộp phần đã làm. Với bài chạy lỗi, ghi bước lỗi, log và hướng sửa trong báo cáo.
3. Điền `data_manifest.csv` và các bảng trong `evidence/` rồi lưu CSV dạng UTF-8. Hoàn thành phần **Khung báo cáo nộp bài** bên dưới.
4. Chuẩn bị một link repo hoặc notebook mà người chấm có quyền xem. Đặt README, JSON và CSV cùng bài nộp. Nếu dùng notebook, đính kèm hoặc liên kết tới các tệp minh chứng từ notebook. Xem thông báo của Lab Coach về kênh nộp, thời hạn và ai cần gửi link.

## Cách làm và ghi kết quả

- Viết tình huống trong `protocol.scenario` và cách xác nhận một kết quả đúng trong `protocol.verification_rule`. Chọn `image` hoặc `clip` cho `evaluation_unit`. Dùng clip nếu tiêu chí đòi bằng chứng theo thời gian.
- Điền `evidence/selected.csv` với `method=baseline` cho cách tìm đơn giản và `method=proposed` cho cách của nhóm. Dùng cùng kho và cùng `K` (số kết quả cần kiểm mỗi cách). Đánh `rank` từ 1 đến `K` cho mỗi cách.
- Kiểm thủ công từng kết quả. Điền `verified=true` nếu đúng tình huống và `false` nếu đã kiểm và kết quả sai. Một mẫu xuất hiện ở cả hai danh sách dùng cùng kết quả xác minh.
- Tính **precision@K = số kết quả đúng trong K kết quả đầu ÷ K**. Ghi tử số, mẫu số, số nhóm cảnh và một ví dụ sai. Nếu chưa xác minh đủ K, nộp các dòng đã kiểm và ghi rõ phần còn thiếu.

## Các cột dễ nhầm

| Trường | Cách điền |
| --- | --- |
| `group_id` | Trong `submission.json` là mã **nhóm học viên**. Trong `data_manifest.csv` là mã **cảnh, chuyến, phiên thu hoặc người tham gia** dùng để gom mẫu liên quan. Dùng `unknown` khi chưa xác định. |
| `sample_id`, `source_item_id` | `sample_id` là mã nhóm đặt để nối manifest với các bảng minh chứng. `source_item_id` là mã mẫu tại nguồn. |
| `role` | `train` = huấn luyện, `dev` = phát triển, `pool` = kho ứng viên hoặc nguồn đang phân tích, `test` = kiểm tra độc lập, `excluded` = loại khỏi thử nghiệm. Mẫu trong danh sách đã chọn phải thuộc `pool`. Tách các nhóm mẫu liên quan khi chúng thuộc những tập cần độc lập. |
| Quyền sử dụng | Ghi nguồn, URL, giấy phép hoặc điều khoản dùng, mục đích dùng, ngày và người kiểm quyền. `rights_status` dùng `allowed`, `review` hoặc `blocked`. `share_allowed` dùng `yes`, `no` hoặc `review`. Đưa mẫu chưa rõ quyền dùng vào `excluded`. Chỉ chia sẻ tư liệu gốc khi có quyền chia sẻ. |
| `seed`, `reference` | `seed` là số nguyên để có thể lặp lại lựa chọn ngẫu nhiên. Dùng `null` cho cách chạy tất định. `reference` ghi vị trí bằng chứng đã kiểm trong báo cáo hoặc tệp được phép chia sẻ. Các cờ trong CSV dùng `true` hoặc `false`. |

## Ví dụ điền mẫu

Các ID, số liệu và nguồn dưới đây là dữ liệu giả lập. Khi nộp, thay bằng dữ liệu của nhóm.

`submission.json`

```json
{
  "schema": "day16-codex-v1",
  "group_id": "NHOM-DEMO",
  "track": "B",
  "status": "completed",
  "protocol": {
    "pool": "kho-demo-v1",
    "evaluation_unit": "clip",
    "baseline": {
      "name": "Lọc theo metadata",
      "seed": null
    },
    "proposed": {
      "name": "Tìm theo mô tả",
      "seed": null
    },
    "split_rule": "Chốt kho clip trước khi tìm.",
    "verification_rule": "Xem từng clip và xác minh người đi bộ di chuyển từ bên này sang bên kia đường.",
    "k": 2,
    "scenario": "Một người đi bộ băng qua đường."
  }
}
```

`data_manifest.csv` minh họa một dòng. Thêm một dòng cho mỗi mẫu dùng trong các bảng minh chứng.

```csv
sample_id,source_name,source_url,source_version,source_item_id,access_date,license_ref,rights_status,approved_use,rights_checked_on,rights_checked_by,share_allowed,transformations,checksum,role,group_id
clip-01,DuLieuDemo,https://example.org/day16-demo,v1,goc-01,2026-11-29,Giay-phep-demo,allowed,lab,2026-11-29,Nguoi-kiem-demo,no,none,,pool,scene-01
```

`evidence/selected.csv`

```csv
method,rank,sample_id,verified,reference
baseline,1,clip-02,false,README.md
baseline,2,clip-03,true,README.md
proposed,1,clip-01,true,README.md
proposed,2,clip-03,true,README.md
```

Kết quả ví dụ: precision@2 của đối chứng là **1/2 (50%)** và của cách nhóm đề xuất là **2/2 (100%)**.

## Khung báo cáo nộp bài

> Xem bản tổng hợp đầy đủ (gồm bảng **F1-score toàn kho 800 ảnh**, đối chiếu **toàn bộ 17 ảnh sai của Baseline** và **Ablation Study 4 mô hình**) tại [REPORT.md](REPORT.md).

Điền nội dung thật dưới từng mục sau.

### Vấn đề và nghiên cứu

- **Phạm vi & tình huống:** Tìm kiếm tình huống hiếm *"Người ngồi trên ghế dài cùng với chó"* từ mô tả ngôn ngữ tự nhiên trên kho ảnh tĩnh `coco-2017-merged-800` (800 ảnh). Vì đơn vị đánh giá là ảnh tĩnh (`evaluation_unit = image`), tiêu chí chỉ xác minh **quan hệ không gian và tư thế tĩnh** tại thời điểm chụp, không suy diễn hành vi kéo dài theo thời gian.
- **Câu hỏi nghiên cứu & giả thuyết:** Chỉ lọc theo sự xuất hiện đồng thời của tên lớp (`person`, `bench`, `dog`) có đủ để tìm đúng tình huống không? Giả thuyết của nhóm là **không đủ**, vì 3 đối tượng có thể xuất hiện rời rạc trong cùng khung hình (người đứng, ghế dài trống ở xa, hoặc chó chạy riêng). Kết hợp **tương đồng ngữ nghĩa ngôn ngữ–ảnh (CLIP)** với **quy tắc quan hệ không gian 2D từ Object Detection (YOLO11s)** sẽ cải thiện rõ rệt `precision@10`.
- **Tài liệu kỹ thuật tham khảo:**
  1. Radford et al. (2021), *Learning Transferable Visual Models From Natural Language Supervision (CLIP)*, ICML 2021 — nền tảng đối sánh trực tiếp mô tả ngôn ngữ tự nhiên với ảnh.
  2. Lin et al. (2014), *Microsoft COCO: Common Objects in Context*, ECCV 2014 — bộ dữ liệu chuẩn cho bài toán phát hiện đối tượng và ngữ cảnh đời thực.
  3. Ultralytics YOLO11 (2024) — bộ phát hiện vật thể một giai đoạn nhanh, cung cấp tọa độ bounding box cho 3 lớp COCO (`person=0`, `bench=13`, `dog=16`).

### Dữ liệu và quyền sử dụng

- **Nguồn dữ liệu & cách chốt kho (`split_rule`):** Kho `coco-2017-merged-800` gồm **800 ảnh** độc lập (`role = pool: 800`, `excluded: 0`), được chốt cứng trước khi chạy tìm kiếm:
  - 550 ảnh từ **COCO val2017** (gộp `coco250`, `coco250_calib`, `coco250_test`, loại trùng theo `image_id`).
  - 250 ảnh từ **COCO train2017** lấy mẫu phân tầng cố định với `seed = 42` (50 ảnh có `person+bench+dog`, 100 ảnh có `person+dog` không có `bench`, 100 ảnh có `person+bench` không có `dog`).
  - Lưu ý về `group_id` trong `data_manifest.csv`: COCO không cung cấp siêu dữ liệu phiên chụp/cảnh, nên các mẫu ghi `group_id = unknown` (mỗi mẫu là một `image_id` duy nhất).
- **Quyền sử dụng & giấy phép:** Toàn bộ 800/800 mẫu có `rights_status = allowed`, `approved_use = lab`, và `share_allowed = no` (kiểm quyền ngày `2026-11-30`). Phân bố 6 giấy phép Creative Commons 2.0:
  - CC BY-NC-SA 2.0: 231 ảnh | CC BY-NC-ND 2.0: 214 ảnh | CC BY 2.0: 123 ảnh | CC BY-NC 2.0: 120 ảnh | CC BY-SA 2.0: 66 ảnh | CC BY-ND 2.0: 46 ảnh.
- **Bảo vệ bản quyền khi nộp bài:** Do `share_allowed = no`, ảnh gốc `.jpg` chỉ tải cục bộ vào `data_images/` để chạy và demo, **không** đưa lên repository (`.gitignore` chặn `*.jpg`, `*.png`).
- **Quyền mô hình:** OpenAI CLIP `ViT-B-32` (MIT License) và Ultralytics `YOLO11s` (AGPL-3.0, dùng cho mục đích học thuật/lab).

### Cài đặt và chạy lại

- **Môi trường đã chạy:** macOS (Apple Silicon MPS), Python `3.9.6`, `torch 2.8.0`, `torchvision 0.23.0`, `ultralytics 8.4.215`, `open-clip-torch`, `Pillow 11.3.0`, `numpy 1.26.4`, `requests 2.32.5`.
- **Các bước tái lập hoàn chỉnh (tất định, `seed = null`):**
  1. Tải 800 ảnh từ URL trong `data_manifest.csv` và kiểm tra SHA-256:
     ```bash
     python3 scripts/download_images.py
     ```
  2. Chạy đối chứng `baseline` (YOLO11s lọc tên lớp, `conf >= 0.25`) và `proposed` (OpenCLIP `ViT-B-32` + YOLO11s quy tắc không gian, `final_score = 0.50 * clip_norm + 0.50 * spatial_score`):
     ```bash
     python3 scripts/run_retrieval.py
     ```
  3. Mở giao diện demo tương tác trực tiếp cho lớp học:
     ```bash
     python3 scripts/serve_demo.py
     ```
     (Mở trình duyệt tại `http://127.0.0.1:8765` để xem bảng so sánh Top-10, bật/tắt khung YOLO, xem điểm CLIP/Spatial và kiểm tra từng ca đúng/sai).

### Đối chứng và kết quả

- **Điều kiện so sánh công bằng:** Cùng kho `coco-2017-merged-800` (800 ảnh), cùng `K = 10`, cùng quy tắc xác minh thủ công `verification_rule`, chạy tất định (`seed = null`). Các mẫu xuất hiện ở cả hai danh sách (7 mẫu trùng) dùng chung một nhãn `verified`.
- **Đơn vị đếm:** ảnh (`image`). Trong toàn kho 800 ảnh, YOLO11s phát hiện 36 ảnh có đồng thời cả 3 lớp `person + bench + dog` (`conf >= 0.25`).
- **Bảng so sánh chi tiết chỉ số đánh giá (`evidence/selected.csv`, `Recall_pooled` & `F1_pooled` tính trên tập hợp nhất 13 ảnh đã kiểm định thủ công gồm 8 mẫu dương theo chuẩn TREC pooling):**

| Chỉ số đánh giá | `baseline` (YOLO lọc lớp) | `proposed` (CLIP + YOLO không gian) | Chênh lệch (Δ) |
| --- | :---: | :---: | :---: |
| **TP@10** (số ảnh đúng) | 5 | **8** | **+3** |
| **FP@10** (số ảnh sai) | 5 | **2** | **-3 (-60% lỗi)** |
| **FN_pooled@10** (bỏ sót trong 8 mẫu đúng) | 3 | **0** | **-3** |
| **Precision@5** | 40.0% (2/5) | **60.0% (3/5)** | **+20.0%** |
| **Precision@10** | 50.0% (5/10) | **80.0% (8/10)** | **+30.0%** |
| **Error Rate@10** | 50.0% | **20.0%** | **-30.0%** |
| **Recall_pooled@10** | 62.5% (5/8) | **100.0% (8/8)** | **+37.5%** |
| **F1-score (`F1_pooled@10`)** | 55.6% | **88.9%** | **+33.3%** |
| **AP@10** (Average Precision@10) | 29.1% | **80.7%** | **+51.6%** |
| **NDCG@10** | 49.5% | **92.5%** | **+43.0%** |
| **MRR** (hạng ảnh đúng đầu tiên) | 0.500 (#2) | **1.000 (#1)** | **+0.500** |
| **Số nhóm cảnh (`group_id`)** | 10 ảnh độc lập (`unknown`) | 10 ảnh độc lập (`unknown`) | — |

- **Bảng so sánh từng ảnh SAI (FP) giữa `baseline` và `proposed`:**

| `sample_id` | Hạng Baseline | Hạng Proposed | Loại lỗi | Thông số (Baseline → Proposed) | Kết quả xử lý |
| --- | :---: | :---: | --- | --- | --- |
| `coco-train-000000360045` | #1 (FP) | #15 (Loại) | Ngồi ghế nhựa, chỉ gác chân lên ghế dài | `sum=2.832` → `prop=0.809 (clip=0.293, sp=0.860)` | **Đã loại (-14 bậc)** |
| `coco-train-000000435414` | #3 (FP) | #35 (Loại) | Người đứng, ghế dài trống ở góc xa | `sum=2.746` → `prop=0.586 (clip=0.284, sp=0.443)` | **Đã loại (-32 bậc)** |
| `coco-train-000000329661` | #4 (FP) | #30 (Loại) | Người đứng cạnh bàn/ghế, không ngồi | `sum=2.699` → `prop=0.650 (clip=0.278, sp=0.588)` | **Đã loại (-26 bậc)** |
| `coco-train-000000350299` | #9 (FP) | #3 (FP) | Chồng lấn 2D hậu cảnh (người đi sau ghế) | `sum=2.626` → `prop=0.914 (clip=0.336, sp=0.923)` | Còn lỗi (giới hạn 2D) |
| `coco-train-000000186000` | #6 (FP) | #5 (FP) | Chồng lấn 2D hậu cảnh (người đứng sau ghế) | `sum=2.668` → `prop=0.875 (clip=0.315, sp=0.914)` | Còn lỗi (giới hạn 2D) |

- **Kiểm chứng tách biến (Ablation Study trên cùng 800 ảnh, K = 10):** `Baseline` (5/10 = 50%) vs `CLIP thuần` (4/10 = 40%) vs `YOLO Spatial thuần` (8/10 = 80%, P@5 = 100%) vs `Proposed kết hợp` (8/10 = 80%, P@5 = 60%).

- **Bằng chứng chi tiết:** Xem [evidence/selected.csv](evidence/selected.csv) và kết quả điểm chi tiết tại `outputs/retrieval_results.json`.

### Phân tích lỗi và bước tiếp theo

- **Ca sai điển hình của `baseline` (đã được `proposed` loại bỏ thành công):**
  1. `coco-train-000000435414` (Baseline #3, `verified = false`): Ảnh có đủ `person`, `bench`, `dog` với độ tự tin rất cao (`sum = 2.746`), nhưng người đang **đứng**, còn ghế dài **trống ở góc trái**. `proposed` loại khỏi Top-10 nhờ điểm quan hệ không gian thấp.
  2. `coco-train-000000329661` (Baseline #4, `verified = false`): Người đang **đứng** cạnh bàn/ghế công viên, không ngồi trên ghế dài.
  3. `coco-train-000000360045` (Baseline #1, `verified = false`): Người ngồi trên **ghế nhựa trắng**, chỉ gác chân lên ghế dài màu xanh, không ngồi trên ghế dài.
- **Ca sai còn lại của `proposed` (giới hạn phương pháp):**
  1. `coco-train-000000350299` (Proposed #3, `verified = false`): Con chó nằm một mình trên ghế dài, trong khi 2 người đang **đi bộ phía sau ghế**. Do góc chụp 2D, bounding box của người đi bộ ở hậu cảnh chồng lấn với ghế dài (lỗi mất thông tin chiều sâu 3D), đồng thời CLIP cũng chấm cao (`0.336`) vì ảnh có đủ 3 khái niệm trong bối cảnh công viên.
  2. `coco-train-000000186000` (Proposed #5, `verified = false`): Chó chạy trên ghế dài hình lục giác quanh gốc cây, còn người đứng ngay phía sau ghế → hộp 2D vẫn chồng lấn với ghế.
- **Hướng cải tiến tiếp theo:**
  1. Bổ sung **ước lượng tư thế (Pose Estimation — YOLO11-Pose)** để kiểm tra góc gập hông/đầu gối phân biệt chính xác *ngồi* với *đứng/đi bộ*.
  2. Dùng **VLM (như Qwen2.5-VL / Gemini Vision)** làm tầng tái xếp hạng (re-ranker) cho Top-20 ứng viên với câu hỏi xác minh đúng tiêu chí `verification_rule`, hoặc kết hợp bản đồ chiều sâu (Depth Anything) để loại bỏ chồng lấn 2D giữa tiền cảnh và hậu cảnh.

### Demo và đóng góp

- **Nhóm thực hiện (`group_id = 2A202603244`):**
  - Chuẩn bị kho dữ liệu 800 ảnh (`data_manifest.csv`), kiểm tra giấy phép Creative Commons và cấu hình `submission.json`.
  - Xây dựng pipeline tải ảnh + kiểm tra SHA-256 (`scripts/download_images.py`) và chạy đối chứng `baseline` vs `proposed` (`scripts/run_retrieval.py`).
  - Kiểm tra thủ công toàn bộ Top-10 của hai phương pháp, ghi nhận `evidence/selected.csv` và phân tích ca sai (`360045`, `435414`, `350299`, `186000`).
  - Xây dựng giao diện web tương tác (`demo_ui.html` / `scripts/serve_demo.py`) để trình chiếu trực tiếp cho lớp.
- **Kịch bản demo cho lớp (3 phút):**
  1. Chạy `python3 scripts/serve_demo.py` và mở giao diện trình chiếu Light Theme.
  2. Trình bày sự khác biệt **Precision@10: 5/10 (50%) vs 8/10 (80%)** trên cùng kho 800 ảnh.
  3. Bật chế độ **So sánh trực quan + Khung YOLO** để chỉ rõ 3 ca sai của `baseline` (`#1 360045`, `#3 435414`, `#4 329661`) đã bị loại và phân tích trực tiếp 2 ca sai chồng lấn chiều sâu 2D của `proposed` (`#3 350299`, `#5 186000`).
