# Sử Việt: kể truyền thuyết, rồi tách bạch với sử

Kênh YouTube kể chuyện lịch sử Việt Nam, người dẫn chuyện chibi (giọng thật của Hoàng Anh).
Kế hoạch gốc: tài liệu "Kênh kể chuyện lịch sử Việt Nam: định hướng nội dung và workflow miễn phí" (Claude Doc, 1/12/2026).

**Mục tiêu nhịp sản xuất: 1 video dài (~7 phút) + 1 Shorts mỗi 3 ngày.**

## Cấu trúc repo

| Đường dẫn | Nội dung |
|---|---|
| `docs/quy-trinh-3-ngay.md` | Quy trình chuẩn cho mỗi tập: Day 1 tiền kỳ, Day 2 sản xuất, Day 3 hậu kỳ + đăng |
| `docs/series-bible.md` | Lời hứa kênh, khung 6 phần, giọng văn, quy tắc hình ảnh, thẻ nhân vật. Dán vào Project "Sử Việt" trên Claude |
| `docs/lich-mua-1.md` | 10 tập Mùa 1 xếp theo nhịp 3 ngày |
| `episodes/tap-XX-slug/` | Mỗi tập một thư mục: `kich-ban.md`, `shot-list.md`, `nguon.md`, `mo-ta-youtube.md` |
| `tools/auto-edit/` | Công cụ tự dựng bản nháp video từ kịch bản, giọng và ảnh (Python + ffmpeg, miễn phí). Xem `tools/auto-edit/README.md` |

## Quy tắc bắt buộc mọi tập
- Ghi "Hình minh hoạ được tạo bằng AI" ở mô tả và một dòng nhỏ trên màn hình đầu video (Luật AI 134/2025/QH15, Điều 18 NĐ 142/2026/NĐ-CP; căn cứ còn `UNVERIFIED`, xem nguồn trong `.claude/rules/history-content.md`).
- Mọi chi tiết sử có nguồn trong `nguon.md`; nguồn chép lại vào mô tả video.
- Không đùa cợt nhân vật được thờ (Hùng Vương, Lạc Long Quân, Âu Cơ); hài hước chỉ ở narrator.
- Nhạc: tự hát hoặc thư viện miễn phí của YouTube.
