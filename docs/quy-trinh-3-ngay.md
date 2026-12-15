# Quy trình 3 ngày / 1 tập

Tài liệu gốc ước lượng 2 tuần/tập. Để rút còn 3 ngày, ta (1) dùng chung khung 6 phần và series bible, (2) Claude làm sẵn kịch bản + shot list + prompt từ Day 1, (3) giới hạn cảnh động AI ở 3–4 cảnh "đinh", còn lại là ảnh tĩnh có chuyển động Ken Burns, (4) narrator kiểu PNGtuber chỉ xuất hiện ở 3 điểm.

Ước lượng thời gian của bạn (ước đoán của Claude, chỉnh sau tập đầu): Day 1 ~1,5 giờ, Day 2 ~3 giờ, Day 3 ~3 giờ.

## Day 1: Tiền kỳ (kịch bản đã khoá)
| # | Việc | Ai làm | Đầu ra |
|---|---|---|---|
| 1.1 | Kiểm chứng nguồn, ghi vào `nguon.md` | Claude soạn, bạn đối chiếu trong Gemini Notebook | `nguon.md` |
| 1.2 | Viết kịch bản 6 phần, 1.000–1.200 chữ | Claude | `kich-ban.md` |
| 1.3 | Phản biện kịch bản (biên tập khó tính) | Bạn dán vào ChatGPT Go | Ghi chú sửa |
| 1.4 | Đọc thử thành tiếng, bấm giờ, sửa theo giọng mình | Bạn | Kịch bản bản chốt |
| 1.5 | Shot list + prompt ảnh cho từng cảnh | Claude | `shot-list.md` |
| 1.6 | Mô tả YouTube, tiêu đề, ý thumbnail | Claude | `mo-ta-youtube.md` |

**Cổng duyệt 1:** bạn chốt kịch bản cuối ngày. Sau đó không sửa lời nữa.

## Day 2: Sản xuất (tiếng và hình song song)
| # | Việc | Ai làm | Đầu ra |
|---|---|---|---|
| 2.1 | Thu giọng toàn bộ kịch bản, lọc ồn + cân âm lượng trong Audacity | Bạn | `voice.wav` |
| 2.2 | Tạo ảnh cảnh theo `shot-list.md` (Gemini Nano Banana, dự phòng ChatGPT Go) | Bạn | `assets/scenes/*.png` |
| 2.3 | Tạo 3–4 cảnh động (Gemini Omni trong Gemini app hoặc Flow) | Bạn | `assets/motion/*.mp4` |
| 2.4 | Phụ đề: Whisper trong Subtitle Edit lấy mốc thời gian, dán chữ từ kịch bản | Bạn | `phu-de.srt` |
| 2.5 | Claude/ChatGPT soi ảnh: lệch thời đại, lệch nhân vật | Bạn gửi ảnh, AI soi | Danh sách ảnh làm lại |

(Chỉ tập đầu: làm bộ ảnh narrator chibi 4 biểu cảm × 2 miệng + nhắm mắt, và model sheet nhân vật.)

## Day 3: Hậu kỳ + đăng
| # | Việc | Ai làm | Đầu ra |
|---|---|---|---|
| 3.1 | Chạy `tools/auto-edit` để có bản nháp tự động, rồi chỉnh trong CapCut free hoặc DaVinci Resolve; narrator nhép miệng đã có sẵn | Bạn (+ Claude Code nếu Remotion) | Bản dựng 1 |
| 3.2 | Nhạc nền thư viện YouTube, dòng nhãn AI ở đầu video, phụ đề | Bạn | Bản dựng 2 |
| 3.3 | **Cổng duyệt 2:** xem toàn bộ, soi biểu tượng Pro của CapCut trước khi xuất | Bạn | `final.mp4` |
| 3.4 | Thumbnail | Bạn (prompt từ Claude) | `thumbnail.png` |
| 3.5 | Đăng: tiêu đề, mô tả, nguồn, nhãn AI, khai báo khán giả | Bạn | Link video |
| 3.6 | Cắt Shorts 45–60 giây (phần Mở + 1 đoạn truyền thuyết) | Bạn | Link Shorts |
| 3.7 | Claude chuẩn bị Day 1 của tập sau | Claude | Thư mục tập kế |

## Nguồn về công cụ
Tên và hạn mức gói thay đổi thường xuyên. Các nguồn dưới được truy cập ngày 1/12/2026, nên kiểm tra lại khi dùng.
- Gói Google AI Plus tại Việt Nam (Gemini, Flow, Gemini Notebook): https://gemini.google/vn/subscriptions/?hl=vi
- Gemini Omni (cảnh động): https://blog.google/innovation-and-ai/models-and-research/gemini-models/gemini-omni/
- NotebookLM đổi tên thành Gemini Notebook: https://blog.google/innovation-and-ai/products/gemini-notebook/notebooklm-gemini-notebook/
- Subtitle Edit có tích hợp Whisper (speech to text): https://www.nikse.dk/subtitleedit/help#speech-to-text. `TBD`: kiểm lại link khi cài.
- "Nano Banana" là tên gọi công cụ tạo ảnh trong Gemini app, lấy theo tài liệu kế hoạch kênh. `TBD`: chưa có link chính thức.
