# auto-edit: tự dựng bản nháp từ kịch bản, giọng và ảnh

Công cụ đọc `kich-ban.md` của một tập, ghép giọng đọc, ảnh cảnh, narrator chibi, nhạc nền, nhãn AI và phụ đề thành một bản dựng nháp (rough cut). Bạn mở bản nháp trong CapCut hoặc DaVinci Resolve để chỉnh nốt, thay vì kéo từng cảnh bằng tay.

Miễn phí hoàn toàn: chỉ cần Python 3.9 trở lên và ffmpeg, không cài thêm thư viện Python nào.

## Cài một lần

**Windows** (PowerShell):

```powershell
winget install Python.Python.3.12
winget install Gyan.FFmpeg
```

**macOS**:

```bash
brew install python ffmpeg
```

Mở lại terminal, rồi kiểm tra:

```bash
python --version
ffmpeg -version
```

## Cách dùng nhanh

Chạy từ thư mục gốc của repo.

1. Xem kế hoạch và asset còn thiếu (không dựng gì):

```bash
python tools/auto-edit/auto_edit.py episodes/tap-01-dong-bao --plan
```

2. Dựng bản xem nhanh 640x360 để soi nhịp (vài chục giây):

```bash
python tools/auto-edit/auto_edit.py episodes/tap-01-dong-bao --preview
```

3. Dựng bản nháp 1080p:

```bash
python tools/auto-edit/auto_edit.py episodes/tap-01-dong-bao --burn-subs
```

4. Chất lượng cao nhất cho YouTube (4K; tải bản 4K lên thường cho hình nét hơn cả khi người xem chọn 1080p):

```bash
python tools/auto-edit/auto_edit.py episodes/tap-01-dong-bao --resolution 2160 --burn-subs
```

Kết quả nằm trong `episodes/<tập>/assets/export/`:

| File | Dùng để |
|---|---|
| `<tập>-rough.mp4` | Bản nháp (h264, AAC 320k, âm lượng chuẩn -14 LUFS) |
| `voice-mix.wav` | Giọng đã ghép, đưa vào Whisper hoặc Subtitle Edit để làm phụ đề khớp thời gian |
| `chapters.txt` | Chương (0:00 Mở, ...) dán vào mô tả YouTube |

Thời gian dựng thử: 70 giây video 1080p mất khoảng 1 phút 40 giây trên máy chủ thử, nên một tập 7 phút ước 10 đến 12 phút. Bản 4K lâu hơn khoảng 3 đến 4 lần.

## Xếp asset

Mọi asset để trong `episodes/<tập>/assets/` (đã có trong `.gitignore`, không đẩy lên git; bản gốc giữ trên Google Drive).

```
assets/
  voice/take-1.wav        giọng phần 1 (đánh số theo "## 1." trong kịch bản)
  voice/take-2.wav        ...
  scenes/S03.png          ảnh tĩnh, tự có chuyển động Ken Burns (zoom, lia)
  motion/S07.mp4          cảnh động (Flow, Gemini), tự cắt cho vừa khung
  graphics/S27.png        đồ hoạ, bản đồ, màn hình kết: hiện đứng yên, không zoom
  narrator/binh-thuong-ngam.png   biểu cảm + miệng ngậm
  narrator/binh-thuong-mo.png     biểu cảm + miệng mở
  narrator/cuoi-ngam.png, cuoi-mo.png, ngac-nhien-*.png, suy-nghi-*.png
  narrator/nham-mat.png   ảnh nhắm mắt để chớp mắt
  music/nen.mp3           nhạc nền (lấy file đầu tiên, lặp cho đủ dài)
  subtitles/phu-de.srt    phụ đề (dùng khi có --burn-subs)
  labels/take-1.txt       nhãn Audacity cho thời điểm chính xác (không bắt buộc)
```

Quy tắc tên:
- Mã cảnh lấy từ `[S##]` trong kịch bản. Thứ tự ưu tiên: `motion/` rồi `graphics/` rồi `scenes/`.
- Cảnh chưa có file sẽ hiện ô chữ cam "S## · chưa có ảnh", để bạn biết còn thiếu gì mà vẫn xem được nhịp.
- Tên biểu cảm narrator là `[N:biểu cảm]` bỏ dấu, nối gạch ngang: `[N:ngạc nhiên]` thành `ngac-nhien`. Thiếu biểu cảm nào thì dùng `binh-thuong`.
- Ảnh narrator nên là PNG nền trong suốt, cùng kích thước cho mọi biểu cảm.

## Kịch bản được đọc thế nào

- Mỗi `## N. Tên phần` là một phần, khớp với `take-N`. Phần trong ngoặc như `(0:00–0:30)` bị bỏ khỏi tên chương.
- `[S##]` đổi cảnh tại vị trí chữ đó. Cảnh giữ nguyên cho tới mốc `[S##]` kế tiếp, kể cả sang phần sau.
- `[N:biểu cảm]` cho narrator hiện ở góc phải dưới, nhép miệng theo giọng và thỉnh thoảng chớp mắt. Narrator tự ẩn ở mốc `[S##]` kế tiếp, nên đặt `[N:...]` **sau** `[S##]` nếu muốn narrator hiện cùng cảnh đó. `[N:off]` để ẩn sớm.
- Dòng chỉ dẫn `*(...)*`, dòng `###` và phần sau `---` không được đọc thành lời.

## Thời điểm chính xác bằng nhãn Audacity (không bắt buộc)

Mặc định, công cụ ước thời điểm đổi cảnh theo tỉ lệ số chữ trong phần, thường lệch 1 đến 2 giây. Muốn khớp tuyệt đối:

1. Mở `take-N.wav` trong Audacity, đặt con trỏ ở chỗ muốn đổi cảnh, bấm Ctrl+B, gõ `S05` (hoặc `N:cười`, `N:off`).
2. File > Export Other > Export Labels, lưu thành `assets/labels/take-N.txt`.

Mốc nào có nhãn thì dùng nhãn, mốc nào không có thì vẫn ước theo chữ.

## Tuỳ chọn

| Tuỳ chọn | Ý nghĩa |
|---|---|
| `--plan` | Chỉ in dòng thời gian, chương và asset còn thiếu |
| `--preview` | Bản 640x360 dựng rất nhanh |
| `--resolution 720/1080/1440/2160` | Chiều cao khung hình, mặc định 1080 |
| `--fps 30` | Số khung hình mỗi giây |
| `--gap 0.5` | Giây nghỉ giữa các phần |
| `--end-hold 10` | Giây giữ thêm ở cuối cho màn hình kết của YouTube |
| `--burn-subs` | In phụ đề lên hình (YouTube vẫn nên có thêm file phụ đề riêng) |
| `--no-music`, `--music-db -26` | Bỏ nhạc hoặc chỉnh âm lượng nhạc |
| `--no-loudnorm` | Không chuẩn hoá âm lượng |
| `--font Arial` | Font cho nhãn AI và phụ đề, cần có dấu tiếng Việt |
| `--keep-work` | Giữ thư mục tạm `.work` để soi lỗi |

## Những gì công cụ chưa làm

- Chuyển cảnh kiểu wipe, chữ chạy, chú thích: làm trong CapCut ở bước chỉnh, hoặc vẽ sẵn thành `graphics/S##.png`.
- Tách take tự động từ một file thu dài: hiện cần thu hoặc cắt mỗi phần thành một `take-N`.
- Dòng "Hình minh hoạ được tạo bằng AI" luôn hiện 5 giây đầu. Mô tả video vẫn cần ghi nhãn này.

## Chạy test

```bash
python -m unittest discover -s tools/auto-edit/tests
```
