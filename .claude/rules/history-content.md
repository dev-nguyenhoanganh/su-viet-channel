# Quy tắc nội dung sử

Áp dụng cho mọi file trong `episodes/`.

## Nguồn và độ chính xác
- Mỗi chi tiết sử, niên đại, tên sách, tên người trong `kich-ban.md` phải có một dòng trong `nguon.md` (chi tiết | nguồn | đã kiểm).
- Ưu tiên nguồn gốc (Đại Việt sử ký toàn thư, Lĩnh Nam chích quái, Bảo tàng Lịch sử Quốc gia, UNESCO), rồi báo chính thống. Ghi URL và ngày truy cập.
- Không bịa chi tiết, trích dẫn hay niên đại. Chưa kiểm được thì đánh dấu `UNVERIFIED` và không đưa vào lời dẫn.
- Luôn tách lớp: **truyền thuyết kể** ≠ **sử sách ghi** ≠ **hiện vật cho thấy**. Không trình bày truyền thuyết như sự thật.

## Nhãn AI và pháp lý
- `mo-ta-youtube.md` của mọi tập phải có dòng "Hình minh hoạ được tạo bằng AI" (Luật AI 134/2025/QH15, Điều 18 NĐ 142/2026/NĐ-CP).
  - Nguồn (truy cập 1/12/2026, chưa đối chiếu văn bản gốc trên Cổng thông tin pháp luật): [Vietcetera](https://vietcetera.com/amp/vn/luat-ai-co-hieu-luc-can-biet-gi-de-tranh-boc-hoi-2-ty), [Luật Long Phan](https://luatlongphan.vn/?p=90894), [LSVN](https://lsvn.vn/thong-bao-va-gan-nhan-nhan-biet-noi-dung-do-ai-tao-ra-the-nao-a172678.html). `UNVERIFIED` cho tới khi đối chiếu văn bản gốc.
- Shot list phải có cảnh end screen/đầu video hiển thị nhãn AI.
- Nhạc: chỉ tự hát hoặc YouTube Audio Library. Ảnh hiện vật: tự minh hoạ lại hoặc giấy phép mở, ghi nguồn.

## Tôn trọng
- Không đùa cợt nhân vật được thờ cúng (Hùng Vương, Lạc Long Quân, Âu Cơ, Thánh Gióng...). Hài hước chỉ đặt ở narrator.

## Hình ảnh
- `shot-list.md` là bảng Markdown, mỗi cảnh một dòng bắt đầu bằng `| S## |`; kịch bản đánh dấu cảnh bằng `[S##]`. Workflow `episode-check.yml` dựa vào định dạng này để đối chiếu hai chiều.
- Theo phong cách và hậu tố prompt trong `docs/series-bible.md`. Không áo dài hiện đại, không cung điện/giáp kiểu Trung Quốc cho thời Hùng Vương.
