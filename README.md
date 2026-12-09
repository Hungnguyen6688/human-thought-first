# Human Thought First 🧠

**Version 3.0.0-rc.2** — expanded local profile storage, multi-genre routing, interview state and model-mediated review controller. Release candidate; see benchmarks/REPORT.md.

Local profile commands (Python 3, no dependencies): `python scripts/profile.py enable`, `python scripts/profile.py context literary`, `python scripts/profile.py learn vocabulary "Use plain terms" literary --scope durable`, `python scripts/profile.py disable`. Agent hosts must invoke these commands; no automatic ChatGPT memory integration. Actual profiles and future feedback stay outside public Git.

Modes: QUICK, STANDARD, DEEP, RESEARCH, AUDIT. See rules/MASTER-RULES.md and rules/rule-router.md. Structural tests: `python -m unittest discover -s tests -p 'test_*.py' -v`. Local model runner: `python tests/run_benchmark.py --model MODEL --limit 1 --output benchmarks/results/run.jsonl`.

RC2: import an authorized profile with `python scripts/profile.py import PATH --evidence SURVEY_PREFERENCE` after enabling local storage. Import creates provisional passages; semantic preference extraction and authenticity still require review. CLI transactions serialize concurrent mutations. The model classifies tasks, while Python selects modules and tracks explicit interview events. Use `python tests/benchmark_v2.py --model MODEL --variant v3 --limit 200 --output benchmarks/results/v3.jsonl`; resume with the same configuration and `--resume`. Variants: baseline, v2, v3, v3+profile. Use `--review` for applicable model review passes. Judge saved responses with `python tests/evaluate_results.py RESULTS JUDGMENTS`. Semantic evaluation is not automatic. CI template remains at benchmarks/validation.workflow.yml pending authorized workflow permissions.

**A source-first, interview-first AI skill for genuine personal reflection, literary analysis, art appreciation, and academic writing.**

Skill này hỏi và phân tích cùng bạn **trước khi viết**. Nó đọc nguồn, hỏi cảm nhận của bạn, thử thách một góc nhìn thông thường bằng dẫn chứng, đề xuất các liên hệ có giải thích, rồi mới soạn bài dựa trên ý bạn đã chọn.

## Tính năng

- Đọc đề, tác phẩm, PDF, hình ảnh hoặc đoạn trích trước khi hỏi.
- Mỗi lượt chỉ hỏi **1–2 câu theo đúng chi tiết nguồn**, dừng khi đã đủ thông tin.
- Gợi ý liên hệ với đời sống, tác phẩm khác, điện ảnh, triết học, tâm lý, lịch sử, văn hóa; giải thích cả điểm tương đồng lẫn khác biệt.
- Tách riêng **[Nguồn] / [Người dùng] / [Gợi ý] / [Ngoài nguồn]**.
- Tích hợp có điều kiện 9 nguyên tắc từ [emotion-skill](https://github.com/MinhQuan805/emotion-skill) và 16 kỹ thuật từ PDF 23 trang của người dùng.
- Chế độ reflect, analyze, connect, outline, write, edit, audit và quick.
- Giữ citation, hạn chế suy luận không có chứng cứ; không hứa điểm detector.

## Cài đặt

Hồ sơ cá nhân là tùy chọn và phải giữ riêng. Xem `profile-template/README.md` để tạo hồ sơ ngoài thư mục Git. Không đưa bài viết cá nhân hay câu trả lời khảo sát lên repo công khai.

Thư mục `human-thought-first` là một agent skill có file `SKILL.md` ở gốc. Clone repo và chép **cả thư mục** vào nơi nền tảng đọc skills:

```bash
git clone https://github.com/Hungnguyen6688/human-thought-first.git
mkdir -p ~/.claude/skills/human-thought-first
cp -R human-thought-first/SKILL.md human-thought-first/references human-thought-first/examples human-thought-first/profile-template human-thought-first/rules human-thought-first/evaluators human-thought-first/scripts human-thought-first/schemas ~/.claude/skills/human-thought-first/
```

Trong một công cụ hỗ trợ tải skill dạng ZIP, nén thư mục skill và tải theo hướng dẫn của công cụ. Có thể dùng cùng ChatGPT/Codex hoặc hệ thống agent hỗ trợ đọc `SKILL.md` (cách cài phụ thuộc công cụ).

## Cách dùng

```text
/htf reflect
Đây là bức tranh và yêu cầu của thầy. Hãy đọc rồi hỏi tôi cảm nhận trước khi viết.

/htf analyze
Đọc đoạn Medea này. Hỏi tôi góc nhìn và giúp tôi chọn dẫn chứng.

/htf connect
Từ chi tiết hai đứa trẻ, gợi ý 3 liên hệ sâu sắc với đời sống và văn học.

/htf edit
Giữ quan điểm của tôi, sửa thành tiếng Anh học thuật B2, kiểm tra dẫn chứng.
```

Các lệnh trên là gợi ý cách yêu cầu trong chat; khả năng gọi trực tiếp tuỳ nền tảng.

## Cấu trúc

Ngoài 7 module v1, v2 bổ sung 11 module trong `references/`: anti-anchoring, emotional-depth, critical-thinking, common-interpretation, personal-thinking-profile, personal-voice-engine, meaning-preservation, source-conflict-resolver, adaptive-depth, source-security, independent-critic. Bộ tình huống hồi quy nằm trong `tests/`.

```text
human-thought-first/
├── SKILL.md
├── README.md
├── references/
│   ├── interview-engine.md
│   ├── association-engine.md
│   ├── source-and-evidence.md
│   ├── emotion-integration.md
│   ├── pdf-writing-methods.md
│   ├── genre-and-voice.md
│   └── quality-and-integrity.md
└── examples/
    └── worked-conversations.md
```

## Tài liệu được nghiên cứu

1. [Emotion Skill — MinhQuan805](https://github.com/MinhQuan805/emotion-skill), giấy phép MIT, gồm 9 nguyên tắc.
2. **HƯỚNG DẪN GIẢM ĐẠO VĂN VÀ GIẢM AI.docx(2).pdf** do người dùng cung cấp, 23 trang, gồm hai nhóm tám phương pháp. PDF **không được công bố lại** trong repo.
3. [blader/humanizer](https://github.com/blader/humanizer)
4. [Anbeeld/WRITING.md](https://github.com/Anbeeld/WRITING.md)
5. [AIScientists-Dev/academic-humanizer](https://github.com/AIScientists-Dev/academic-humanizer)
6. [matsuikentaro1/humanizer_academic](https://github.com/matsuikentaro1/humanizer_academic)

Các nguồn bên ngoài truyền cảm hứng cho nguyên tắc chung; tài liệu skill được biên soạn mới. Ví dụ hội thoại là giả định, không đại diện cho trải nghiệm thực của bất kỳ cá nhân nào.

## Kiểm thử v2

Chạy `python tests/validate.py` để kiểm tra cấu trúc, liên kết và 40 tình huống hồi quy. Các tình huống có tiêu chí pass/fail trong `tests/`; cần chạy riêng với model đích và ghi kết quả theo `tests/evaluation-rubric.md`. Kiểm tra tĩnh không chứng minh chất lượng hội thoại.

## Tính trung thực học thuật

Văn viết có cảm nhận riêng phải phản ánh quan điểm thật của người viết. Thay đổi câu chữ không xoá nghĩa vụ dẫn nguồn; similarity cũng không phải bằng chứng kết luận đạo văn. Không có bảo đảm điểm AI Detection hoặc Similarity.

## License

MIT. Xem [LICENSE](LICENSE).
