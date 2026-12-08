# Series bible: Sử Việt
> Dán toàn bộ file này vào phần Instructions/Knowledge của Project "Sử Việt" trên Claude, và vào custom GPT/Project trên ChatGPT Go.

## Lời hứa kênh
"Mỗi tập, mình kể một truyền thuyết Việt, rồi cùng bạn tách xem đâu là chuyện kể, đâu là sử sách ghi, đâu là dấu vết thật còn lại."

## Bốn lớp kể
1. **Truyền thuyết kể gì**: chuyện chính, giàu hình ảnh, có thoại.
2. **Sử sách ghi gì**: sách nào chép, chép thời nào.
3. **Hiện vật cho thấy gì**: chỉ nói điều có nguồn.
4. **Còn lại gì hôm nay**: phong tục, lễ hội, từ ngữ.

## Khung 6 phần (~7 phút, 1.000–1.200 chữ)
| Phần | Thời lượng | Nội dung |
|---|---|---|
| 1. Mở | 0:00–0:30 | Narrator đặt câu hỏi + hình mạnh nhất. Không chào dài |
| 2. Bối cảnh | 0:30–1:15 | Ở đâu, thời nào theo truyền thuyết; bản đồ đơn giản |
| 3. Truyền thuyết | 1:15–4:30 | 3 hồi: khởi đầu, biến cố, kết cục |
| 4. Sử sách & hiện vật | 4:30–5:45 | "Đây là truyền thuyết, còn đây là điều có bằng chứng" |
| 5. Hôm nay | 5:45–6:30 | Phong tục, lễ hội, từ ngữ còn lại |
| 6. Kết | 6:30–7:00 | Rút ý, hỏi khán giả, hé lộ tập sau |

## Narrator chibi
- Vai: người bạn tò mò, ấm áp, hơi hài hước; không phải giáo sư.
- Xuất hiện 3 điểm: mở, giữa tập (một câu bình), kết.
- Câu chào cố định: **"Chào bạn, mình là [tên], và đây là Sử Việt, nơi truyền thuyết gặp sử sách."** (bạn chốt tên)
- Đạo cụ cố định: chiếc trống đồng nhỏ.
- Bộ ảnh PNGtuber: 4 biểu cảm (bình thường, cười, ngạc nhiên, suy nghĩ) × miệng ngậm/mở + 1 ảnh nhắm mắt.

## Giọng văn
Câu ngắn, dễ đọc thành tiếng, mỗi đoạn một ý. Gần gũi nhưng tôn trọng nhân vật được thờ. Xưng "mình – bạn".

## Phong cách hình ảnh (một phong cách cho cả mùa)
Minh hoạ 2D nét mềm, bảng màu đất nung, xanh lục, màu đồng; hoa văn trống đồng làm khung, viền, chuyển cảnh. Tỉ lệ 16:9.

**Hậu tố prompt chung (dán cuối mọi prompt):**
```
Soft 2D storybook illustration, gentle linework, palette of terracotta, jade green and bronze, subtle Dong Son bronze drum patterns (sun star with rays, flying egrets) as decorative border, warm light, 16:9. Setting: ancient Vietnam, {ERA}. Clothing: loincloths, simple wrap skirts, feathered headdresses. Architecture: stilt houses with boat-shaped curved roofs. NO modern ao dai, NO Chinese imperial palaces, NO Chinese armor, NO dragons in Chinese style with long whiskers unless specified, NO text.
```

**`{ERA}` theo tập:** Tập 1–9 dùng `Hung King era, Van Lang (Dong Son culture)`. Tập 10 dùng `Au Lac kingdom under An Duong Vuong, Co Loa citadel (late Dong Son culture, ~3rd century BC)`. Mỗi tập ghi rõ `{ERA}` ở đầu `shot-list.md`.

**Tránh:** áo dài hiện đại, cung điện/mũ áo triều đại sau, giáp kiểu phim cổ trang Trung Quốc.

## Thẻ nhân vật
> Ngoại hình, bảng màu và đạo cụ dưới đây là **quy ước minh hoạ** để giữ nhân vật nhất quán, không phải khẳng định lịch sử. Không đưa vào `nguon.md` hay lời dẫn như chi tiết sử.

| Nhân vật | Ngoại hình | Bảng màu | Đạo cụ cố định |
|---|---|---|---|
| Lạc Long Quân | Nam trẻ, khoẻ, tóc dài buộc, hoạ tiết vảy và sóng nước trên khố/vai | Xanh biển, xanh lục, ánh đồng | Vòng tay đồng hình sóng |
| Âu Cơ | Nữ trẻ, dịu dàng, trang phục đính lông chim trắng | Trắng, xanh lục, đất nung nhạt | Mũ lông chim |
| Kinh Dương Vương | Nam trung niên, uy nghi, trang phục đơn giản đính lông chim | Nâu đồng | Gậy đồng |
| Hùng Vương (con trưởng) | Thanh niên, mũ lông chim cao | Đồng, đất nung | Rìu đồng nghi lễ |
| Narrator chibi | Theo ảnh chibi gốc của bạn | Như ảnh gốc | Trống đồng nhỏ |

Mỗi nhân vật cần một **model sheet** (trước, nghiêng, sau) được duyệt; lần tạo ảnh nào cũng đính kèm ảnh chuẩn.
