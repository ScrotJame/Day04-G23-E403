---
name: wiki_summary
track: team
kind: live_api
provider: Wikipedia REST API
requires_env: []
inputs: [topic, lang]
outputs: [items]
side_effect: false
---
# wiki_summary

Lấy đoạn tóm tắt bách khoa (encyclopedic summary) cho một tên riêng hoặc khái
niệm cụ thể qua Wikipedia REST API. Không cần API key.

Dùng khi người dùng cần định nghĩa/background nhanh, gọn cho một thực thể đã
biết rõ tên (người, tổ chức, công nghệ, sự kiện lịch sử...). KHÔNG dùng khi
cần tin tức mới nhất, nhiều nguồn để đối chiếu, hoặc chủ đề còn mơ hồ chưa rõ
tên cụ thể — những trường hợp đó dùng `lookup` thay thế.

`lang` mặc định `en`; đổi sang `vi` nếu người dùng muốn bản tóm tắt tiếng Việt.
