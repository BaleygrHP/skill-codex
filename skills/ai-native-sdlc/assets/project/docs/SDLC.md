# Quy trình AI-Native SDLC

Bắt đầu mọi việc bằng `/sdlc-feature "<mô tả>"` trong Claude Code.

## Luồng làm việc

| Giai đoạn | Đầu ra | Ai quyết định |
| --- | --- | --- |
| Plan | `intent.md` | Người yêu cầu |
| Design | `spec.md` | Người yêu cầu, thêm chủ sở hữu chính sách nếu có rủi ro |
| Build | `plan.md`, code, test | Kỹ sư duyệt plan |
| Test | Kết quả `verify` và agent `verifier` | CI |
| Deploy | PR, kết quả của agent `reviewer` | Người merge; người phụ trách release |
| Maintain | `docs/incidents/`, rồi intent mới | Chủ dịch vụ |

## Chọn nhánh

| Nhánh | Dùng khi | Yêu cầu |
| --- | --- | --- |
| `feature/F001-ten` | Feature thông thường | Intent, spec và plan được duyệt trước khi code |
| `design/F001-ten` | Rủi ro cao | Duyệt intent và spec bằng PR riêng, rồi mới tạo `feature/` |
| `fix/ten` | Sửa bug | Commit test tái hiện lỗi trước |
| `chore/ten` | Thay đổi nhỏ | Chỉ cần PR |

## Phê duyệt

Claude tóm tắt tài liệu rồi sửa trạng thái thành `Approved`. Claude Code hiện hộp xác nhận; **bấm cho phép chính là phê duyệt**. Sửa một tài liệu đã duyệt cũng phải xác nhận lại.

## Lệnh

```
python .claude/sdlc/sdlc.py new "Tên feature" [--high-risk]
python .claude/sdlc/sdlc.py check      # tài liệu của nhánh hiện tại đã đủ và được duyệt chưa
python .claude/sdlc/sdlc.py verify     # build, test, lint
python .claude/sdlc/sdlc.py doctor     # bộ cài đặt đã đầy đủ chưa
python .claude/sdlc/sdlc.py eval       # chạy evals, có tính phí model
```

## Điều gì thực sự được bảo đảm

| Lớp | Tác dụng | Giới hạn |
| --- | --- | --- |
| `CLAUDE.md`, skills | Hướng dẫn | Claude có thể bỏ sót |
| Hook `guard.sh` | Chặn code khi chưa duyệt plan, chặn push nhánh chính, merge và release production | Chỉ có tác dụng trong Claude Code; lệnh shell viết khác đi có thể lọt |
| CI và branch protection | Chặn merge khi tài liệu chưa duyệt hoặc test lỗi | Chỉ có hiệu lực khi bạn bật trên GitHub |

Cần làm một lần trên GitHub: bảo vệ nhánh `{{DEFAULT_BRANCH}}`, bắt buộc PR và hai check `gate`, `verify`. Nếu làm một mình, đặt số approval bắt buộc là 0, vì GitHub không cho tự duyệt PR của mình.

CI không biết một nhánh `chore/` có thực sự là việc nhỏ hay không. Người merge phải tự đánh giá điều đó.

## Bật sau khi quy trình đã ổn định

- **Evals:** thêm tác vụ thật vào `evals/cases/` (xem `evals/README.md`), rồi mới chạy tự động.
- **Maintain:** khi có dịch vụ và số liệu, chọn một metric ổn định, dùng script xác định ngưỡng, và cho Claude điều tra ở chế độ chỉ đọc.
- **Production:** tập rollback ở staging trước khi tự động hóa thêm.

Nguồn: [The AI-native SDLC playbook](https://claude.com/resources/articles/the-ai-native-sdlc-playbook). Cách đặt tên nhánh và cơ chế phê duyệt là lựa chọn của bộ cài đặt này.
