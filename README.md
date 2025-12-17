# VNPT AI - Age of Alnicorns - Track 2 The Builder

## Team Information
- **Team Name**: [Your Team Name]
- **Members**: [List your team members]

---

## Solution Overview

Giải pháp sử dụng **Multi-Model Pipeline** với chiến lược phân loại câu hỏi thông minh để tối ưu hóa việc sử dụng tài nguyên LLM:

- **LLM Large**: Dùng cho câu hỏi phức tạp (toán học, vật lý, nhiều lựa chọn A-Z, đọc hiểu dài)
- **LLM Small**: Dùng cho câu hỏi đơn giản (kiến thức cơ bản, tra cứu thông tin)

---

## Pipeline Flow

```
┌─────────────────────────────────────────────────────────────────┐
│                    INPUT: private_test.json                      │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                  1. QUESTION CLASSIFICATION                      │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ Criteria for LARGE model:                                │    │
│  │   • Math/Physics formulas (LaTeX: $...$, \frac, etc.)   │    │
│  │   • Long context (> 1000 chars)                         │    │
│  │   • Many choices (> 4 options, A-Z)                     │    │
│  │   • Complex topics (economics, statistics, algorithms)  │    │
│  │   • Reasoning keywords (analyze, compare, explain)      │    │
│  └─────────────────────────────────────────────────────────┘    │
└─────────────────────────────────────────────────────────────────┘
                                │
                ┌───────────────┴───────────────┐
                ▼                               ▼
┌───────────────────────────┐   ┌───────────────────────────────┐
│       LLM SMALL           │   │          LLM LARGE            │
│  • Fast inference         │   │  • Deep reasoning             │
│  • Simple prompts         │   │  • Step-by-step analysis      │
│  • Low temperature (0.0)  │   │  • Temperature (0.1)          │
└───────────────────────────┘   └───────────────────────────────┘
                │                               │
                └───────────────┬───────────────┘
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                    2. ANSWER EXTRACTION                          │
│  • Support A-Z choices (up to 26 options)                       │
│  • Regex-based letter extraction                                 │
│  • Fallback mechanism if small model fails                      │
└─────────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────────┐
│                         OUTPUT                                   │
│  • submission.csv: qid, answer                                  │
│  • submission_time.csv: qid, answer, time, model, reason        │
└─────────────────────────────────────────────────────────────────┘
```

---

## Data Processing

### Input Format
File `private_test.json` chứa danh sách câu hỏi với cấu trúc:
```json
[
  {
    "qid": "test_0001",
    "question": "Câu hỏi...",
    "choices": ["A", "B", "C", "D"]
  }
]
```

### Output Format

**submission.csv**:
```csv
qid,answer
test_0001,A
test_0002,B
```

**submission_time.csv**:
```csv
qid,answer,time,model,reason
test_0001,A,0.523456,small,
test_0002,B,1.234567,large,math/formula
```

---

## Project Structure

```
├── predict.py           # Main entry point (End-to-End pipeline)
├── inference.sh         # Bash script to run pipeline
├── requirements.txt     # Python dependencies
├── Dockerfile          # Docker configuration
├── api-keys.json       # API credentials (mounted at runtime)
├── README.md           # This file
└── data/
    └── test.json       # Sample test data (for local testing)
```

---

## Quick Start

### Local Development

1. **Install dependencies**:
```bash
pip install -r requirements.txt
```

2. **Run prediction**:
```bash
python predict.py
```

### Docker

1. **Build image**:
```bash
docker build -t team_submission .
```

2. **Run container**:
```bash
docker run -v /path/to/data:/code team_submission
```

---

## Model Classification Logic

| Criteria | Model Used | Reason |
|----------|------------|--------|
| Contains LaTeX formulas ($...$, \frac, etc.) | LARGE | math/formula |
| Long context (>1000 chars) + many choices | LARGE | long_context+many_choices |
| Long context + complex topic | LARGE | long_context+complex |
| Many choices (>4) + complex topic | LARGE | many_choices+complex |
| More than 6 choices (A-G+) | LARGE | too_many_choices |
| Simple questions | SMALL | default |

---

## API Endpoints Used

| Model | Endpoint |
|-------|----------|
| LLM Large | `https://api.idg.vnpt.vn/data-service/v1/chat/completions/vnptai-hackathon-large` |
| LLM Small | `https://api.idg.vnpt.vn/data-service/v1/chat/completions/vnptai-hackathon-small` |
| Embeddings | `https://api.idg.vnpt.vn/data-service/v1/embeddings/vnptai-hackathon-embedding` |

---

## Performance Optimization

1. **Smart Model Selection**: Tự động phân loại câu hỏi để chọn model phù hợp
2. **Fallback Mechanism**: Nếu LLM Small thất bại, tự động chuyển sang LLM Large
3. **Efficient Prompting**: Prompt ngắn gọn cho model small, chi tiết cho model large
4. **Support A-Z Choices**: Xử lý được câu hỏi có từ 4 đến 26 lựa chọn

---

## License

This project is created for VNPT AI Hackathon 2025.
