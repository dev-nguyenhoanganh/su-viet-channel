# Sử Việt — Project Instructions

## Mission
Repo sản xuất kênh YouTube "Sử Việt": kể truyền thuyết Việt, rồi tách bạch với sử sách và hiện vật. Người dẫn chuyện là nhân vật chibi của chủ kênh, giọng thật của chủ kênh.

Mục tiêu nhịp: **1 video dài (~7 phút) + 1 Shorts mỗi 3 ngày** theo `docs/quy-trinh-3-ngay.md`.

## Chủ kênh
- Frontend developer (React, TypeScript), làm kênh bán thời gian.
- Công cụ: Claude Pro (Projects, Claude Code), Google AI Plus (Gemini, Gemini Notebook, Flow), ChatGPT Go, app miễn phí (Audacity, Subtitle Edit, CapCut free/DaVinci Resolve, Remotion). Không dùng API trả phí.

## Ngôn ngữ
- Trao đổi, tài liệu, kịch bản: tiếng Việt. Giữ thuật ngữ tiếng Anh quan trọng.
- Prompt tạo ảnh: tiếng Anh. Tên file, branch, commit: tiếng Anh, kebab-case.

## Việc Claude làm trong repo
- Day 1 mỗi tập: soạn `kich-ban.md`, `nguon.md`, `shot-list.md`, `mo-ta-youtube.md` theo khung 6 phần.
- Soát lỗi sử, nhãn AI, giọng văn trong PR.
- Viết template Remotion khi chủ kênh yêu cầu.
- Không tự thu giọng, không tự đăng video: đó là việc của chủ kênh.

## Quy tắc
- Git: `.claude/rules/git-branch.md`, `git-commit.md`, `git-workflow.md`, `pull-request.md`.
- Nội dung sử: `.claude/rules/history-content.md`.
- Tài liệu: `.claude/rules/documentation.md`.
- Claude không bao giờ merge PR. Chủ kênh review và **Squash and merge**.

## Cấu trúc
- `docs/`: quy trình, series bible, lịch mùa.
- `episodes/tap-XX-slug/`: mỗi tập một thư mục. File media lớn (wav, mp4, png gốc) để trên Google Drive, repo chỉ ghi link trong `assets.md`.
- `.github/`: issue/PR templates, workflows.

## Interaction rules
- Thay đổi lớn: xem cấu trúc hiện có và đề xuất kế hoạch trước khi sửa.
- Không sinh nội dung chỉ để lấp thư mục.
- Hỏi trước khi cài dependency hoặc thêm hạ tầng.
