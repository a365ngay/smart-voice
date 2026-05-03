DOCS TÍNH NĂNG: XỬ LÝ FILE GHI ÂM SMART-VOICE
1. Mục tiêu tính năng

Tính năng cho phép người dùng tải lên file ghi âm/audio/video, hệ thống tự động xử lý bằng AI để:

Tách người nói trong file ghi âm.
Cắt audio thành các đoạn giọng nói đạt chuẩn.
Loại bỏ khoảng lặng, nhiễu, đoạn không hợp lệ.
Đánh giá chất lượng âm thanh theo SNR.
Sinh transcript tiếng Việt/tiếng Anh.
Tạo mẫu giọng nói/voiceprint cho từng người nói.
Xuất dữ liệu đầu ra gồm file audio .wav/.mp3 và metadata .json.
2. Luồng xử lý tổng thể
Upload file ghi âm
→ Kiểm tra định dạng file
→ Tạo task xử lý
→ Đưa task vào hàng đợi
→ AI Worker xử lý
   → VAD: phát hiện giọng nói
   → Diarization: tách người nói
   → SNR: đánh giá chất lượng âm thanh
   → ASR: sinh transcript
   → VoiceBio: tạo/xác thực voiceprint
→ Lưu kết quả
→ Hiển thị trên Web
→ Cho phép đăng ký mẫu giọng hoặc xuất dữ liệu
PHẦN A. WEB FUNCTION
3. Màn hình Upload file ghi âm
Mục đích

Cho phép người dùng tải lên file audio/video để hệ thống xử lý lấy mẫu giọng nói.

Thành phần giao diện
Thành phần	Mô tả
Upload file	Cho phép chọn file WAV, MP3, MP4
Mode xử lý	Manual Sampling / Auto Ingest
Số điện thoại	Nhập SĐT gắn với mẫu giọng nếu có
Tên người dùng	Nhập tên người nói nếu có
Nút Upload	Gửi file lên hệ thống
Progress bar	Hiển thị tiến trình upload
Thông báo lỗi	Hiển thị lỗi file sai định dạng, quá dung lượng, upload thất bại
Quy tắc xử lý
Chỉ cho phép upload các định dạng: .wav, .mp3, .mp4.
File upload thành công sẽ tạo một task_id.
Trạng thái task ban đầu là Pending.
Sau khi upload, hệ thống tự động đưa task vào queue xử lý.
4. Màn hình Task History
Mục đích

Theo dõi danh sách file đã xử lý và trạng thái xử lý.

Thành phần giao diện
Cột	Mô tả
Task ID	Mã task xử lý
File name	Tên file ghi âm
Mode	Manual / API / FTP
Phone	Số điện thoại liên quan
Status	Trạng thái xử lý
Duration	Thời lượng file
Processing time	Thời gian xử lý
Created at	Thời điểm tạo task
Action	Xem chi tiết / Tải kết quả / Xóa
Trạng thái task
Trạng thái	Ý nghĩa
Pending	Đã tạo task, chờ xử lý
Processing	Đang xử lý
Done - Samples	Xử lý thành công, có mẫu đạt chuẩn
Done - No Samples	Xử lý xong nhưng không có mẫu đạt chuẩn
Done - Temp	Dữ liệu tạm
Failed	Xử lý lỗi
5. Màn hình Chi tiết kết quả xử lý
Mục đích

Hiển thị kết quả AI sau khi xử lý file ghi âm.

Thành phần giao diện
Thành phần	Mô tả
Thông tin file	Tên file, thời lượng, định dạng
Danh sách speaker	Speaker A, Speaker B, speaker khác
Transcript	Nội dung nhận dạng giọng nói
Segment audio	Các đoạn audio đã được cắt
SNR score	Điểm chất lượng âm thanh
Language	vi / en
Checkbox chọn segment	Chọn đoạn đạt chuẩn để đăng ký voiceprint
Button Register	Đăng ký mẫu giọng
Button Export	Xuất file audio + JSON
6. Màn hình Voice Sampling
Mục đích

Cho phép người dùng chọn các segment đạt chuẩn và đăng ký thành mẫu giọng.

Luồng thao tác
Người dùng mở chi tiết task
→ Xem danh sách speaker đã tách
→ Nghe lại từng segment
→ Chọn segment đạt chuẩn
→ Nhập SĐT và tên speaker
→ Kiểm tra trùng voiceprint
→ Đăng ký mẫu giọng
→ Lưu vào kho voiceprint
Dữ liệu cần nhập
Trường	Bắt buộc	Mô tả
phone	Có	Số điện thoại người nói
full_name	Không	Tên người nói
speaker_label	Có	AGENT / CTM / Speaker A / Speaker B
selected_segments	Có	Danh sách segment được chọn
7. Màn hình Quản lý mẫu giọng nói
Chức năng chính
Chức năng	Mô tả
Danh sách user	Hiển thị user đã đăng ký voiceprint
Tìm kiếm	Tìm theo SĐT hoặc tên
Xem chi tiết	Xem danh sách mẫu giọng của user
Add Voice	Thêm mẫu giọng mới
Verify	Xác thực giọng nói 1:1
Delete sample	Xóa mẫu không đạt
Update user	Cập nhật thông tin người dùng
8. Màn hình Voice Verify
Chức năng Verify 1:1

So sánh file giọng nói đầu vào với voiceprint của một user cụ thể.

Upload file test
→ Chọn user cần xác thực
→ Hệ thống trích xuất voiceprint
→ So sánh với voiceprint đã lưu
→ Trả về score
→ Kết luận Match / Not Match
Chức năng Identify 1:N

Tìm kiếm người nói trong toàn bộ kho voiceprint.

Upload file test
→ Trích xuất voiceprint
→ So khớp với toàn bộ CSDL
→ Trả về Top-N user giống nhất
PHẦN B. API FUNCTION
9. API Upload file ghi âm
Endpoint
POST /api/v1/audio/upload
Content-Type
multipart/form-data
Request
Field	Type	Required	Description
file	File	Yes	File WAV/MP3/MP4
mode	String	Yes	manual / api / ftp
phone	String	No	Số điện thoại
full_name	String	No	Tên người dùng
Response
{
  "task_id": "20260421091747-f58914af",
  "status": "Pending",
  "message": "Upload file successfully"
}
10. API tạo task xử lý
POST /api/v1/tasks
Request
{
  "file_id": "file_123",
  "mode": "manual",
  "phone": "097****423",
  "options": {
    "vad": true,
    "diarization": true,
    "snr": true,
    "asr": true,
    "voice_bio": true
  }
}
Response
{
  "task_id": "20260421091747-f58914af",
  "status": "Pending"
}
11. API lấy danh sách task
GET /api/v1/tasks
Query params
Param	Type	Description
page	Number	Trang hiện tại
page_size	Number	Số bản ghi/trang
status	String	Pending / Processing / Done / Failed
phone	String	Lọc theo SĐT
mode	String	manual / api / ftp
from_date	Date	Từ ngày
to_date	Date	Đến ngày
Response
{
  "items": [
    {
      "task_id": "20260421091747-f58914af",
      "file_name": "call_001.mp3",
      "mode": "manual",
      "phone": "097****423",
      "status": "Done - Samples",
      "duration": 120.5,
      "processing_time": 32.1,
      "created_at": "2026-04-21T09:17:47"
    }
  ],
  "total": 178
}
12. API lấy chi tiết task
GET /api/v1/tasks/{task_id}
Response
{
  "task_id": "20260421091747-f58914af",
  "status": "Done - Samples",
  "file": {
    "file_name": "call_001.mp3",
    "duration": 120.5,
    "format": "mp3"
  },
  "speakers": [
    {
      "speaker_label": "Speaker A",
      "role": "AGENT",
      "segments": [
        {
          "segment_id": "seg_001",
          "audio_url": "/files/segments/seg_001.wav",
          "duration": 2.3,
          "lang": "vi",
          "transcript": "xin chào anh chị",
          "snr": 15.2,
          "is_valid": true
        }
      ]
    }
  ]
}
13. API đăng ký voiceprint
POST /api/v1/voiceprints/enroll
Request
{
  "task_id": "20260421091747-f58914af",
  "phone": "097****423",
  "full_name": "Nguyen Van A",
  "speaker_label": "Speaker A",
  "segment_ids": ["seg_001", "seg_002", "seg_003"]
}
Response
{
  "voiceprint_id": "vp_001",
  "phone": "097****423",
  "status": "Enrolled",
  "message": "Voiceprint enrolled successfully"
}
14. API xác thực giọng nói 1:1
POST /api/v1/voiceprints/verify
Request
multipart/form-data
Field	Type	Required
file	File	Yes
phone	String	Yes
Response
{
  "phone": "097****423",
  "score": 0.87,
  "threshold": 0.75,
  "result": "MATCH"
}
15. API nhận dạng giọng nói 1:N
POST /api/v1/voiceprints/identify
Request
multipart/form-data
Field	Type	Required
file	File	Yes
top_n	Number	No
Response
{
  "results": [
    {
      "phone": "097****423",
      "full_name": "Nguyen Van A",
      "score": 0.91,
      "cosine": 0.89
    }
  ]
}
16. API export kết quả xử lý
GET /api/v1/tasks/{task_id}/export
Response
{
  "task_id": "20260421091747-f58914af",
  "audio_files": [
    "/exports/seg_001.wav",
    "/exports/seg_002.wav"
  ],
  "metadata_file": "/exports/metadata.json"
}
PHẦN C. CẤU TRÚC DỮ LIỆU ĐẦU RA
17. Metadata JSON
[
  {
    "task_id": "20260421091747-f58914af",
    "speaker_id": "097****423",
    "segment_id": "seg_001",
    "duration": 2.3,
    "lang": "vi",
    "transcript": "xin chào anh chị",
    "snr": 15.2,
    "audio_path": "/segments/seg_001.wav"
  }
]
PHẦN D. MODULE HỆ THỐNG
18. Danh sách module chính
Module	Mô tả
Web Dashboard	Quản trị, upload, xem task, xem báo cáo
Audio Upload Service	Nhận file audio/video
Task Service	Quản lý task xử lý
Queue Service	Đưa task vào RabbitMQ/Kafka
AI Worker - VAD	Phát hiện đoạn có tiếng nói
AI Worker - Diarization	Tách người nói
AI Worker - SNR	Đánh giá chất lượng âm thanh
AI Worker - ASR	Sinh transcript
VoiceBio Service	Tạo, xác thực, tìm kiếm voiceprint
Export Service	Xuất file .wav và .json
Storage Service	Lưu audio lên S3/MinIO
Metadata DB	Lưu task, user, segment, voiceprint
PHẦN E. TIÊU CHUẨN NGHIỆM THU
19. Điều kiện mẫu giọng đạt chuẩn
Tiêu chí	Điều kiện
Định dạng	WAV/MP3 hợp lệ
Có tiếng nói	VAD phát hiện voice
Thời lượng segment	Khoảng 1.5s - 15s
Chất lượng âm thanh	SNR ≥ 10 dB
Speaker rõ ràng	Không lẫn nhiều người nói
Transcript	Có transcript hợp lệ
Voiceprint	Tạo được embedding
20. Kết luận

Tính năng xử lý file ghi âm của SMART-VOICE gồm 2 nhóm chính:

Web: Upload file, theo dõi task, xem kết quả xử lý, chọn segment, đăng ký voiceprint, verify/identify giọng nói.
API: Upload audio, tạo task, lấy trạng thái, lấy kết quả, enroll voiceprint, verify 1:1, identify 1:N và export dữ liệu.