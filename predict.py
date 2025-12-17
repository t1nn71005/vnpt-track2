import json
import os
import time
import re
import requests
import pandas as pd
from tqdm import tqdm

# --- CONFIGURATION ---
# Track 2: Multi-Model Pipeline

# API Endpoints
API_URL_LARGE = "https://api.idg.vnpt.vn/data-service/v1/chat/completions/vnptai-hackathon-large"
API_URL_SMALL = "https://api.idg.vnpt.vn/data-service/v1/chat/completions/vnptai-hackathon-small"
API_URL_EMBEDDING = "https://api.idg.vnpt.vn/data-service/v1/embeddings/vnptai-hackathon-embedding"

MODEL_LARGE = "vnptai_hackathon_large"
MODEL_SMALL = "vnptai_hackathon_small"

API_KEYS_FILE = "api-keys.json"

# On grading server, this file will be mounted at /code/private_test.json
INPUT_FILE = "private_test.json"
OUTPUT_FILE = "submission.csv"
OUTPUT_TIME_FILE = "submission_time.csv"


class MultiModelPipeline:
    def __init__(self):
        self.credentials = {}
        self.load_all_credentials()
        self.stats = {"large": 0, "small": 0}

    def load_all_credentials(self):
        """Load API credentials for all models"""
        if not os.path.exists(API_KEYS_FILE):
            raise FileNotFoundError(f"API keys file '{API_KEYS_FILE}' not found.")

        with open(API_KEYS_FILE, "r", encoding="utf-8") as f:
            keys = json.load(f)

        for k in keys:
            api_name = k.get("llmApiName", "")
            self.credentials[api_name] = {
                "authorization": k.get("authorization"),
                "token_id": k.get("tokenId"),
                "token_key": k.get("tokenKey"),
            }

        required = ["LLM large", "LLM small", "LLM embedings"]
        for r in required:
            if r not in self.credentials:
                print(f"Warning: {r} credentials not found")

    def get_headers(self, model_type):
        """Get headers for a specific model type"""
        cred = self.credentials.get(model_type, {})
        return {
            "Authorization": cred.get("authorization", ""),
            "Token-id": cred.get("token_id", ""),
            "Token-key": cred.get("token_key", ""),
            "Content-Type": "application/json",
            "Accept": "application/json",
        }

    def classify_question_difficulty(self, question, choices):
        """
        Classify question difficulty to determine which model to use.
        Returns: 'large' or 'small'
        
        Criteria for using LARGE model:
        1. Math/Physics/Chemistry with formulas (contains $, LaTeX, equations)
        2. Long context questions (reading comprehension with long passages)
        3. Questions with many choices (> 4 choices, A-Z range)
        4. Complex reasoning questions
        """
        # Check for LaTeX/Math formulas
        has_math = bool(re.search(r'\$.*\$|\\frac|\\sqrt|\\int|\\sum|\\log|\\sin|\\cos|\\tan', question))
        
        # Check for many choices (more than 4)
        num_choices = len(choices)
        many_choices = num_choices > 4
        
        # Check for long context (reading comprehension)
        is_long_context = len(question) > 1000
        
        # Check for specific complex topics
        complex_keywords = [
            'phương trình', 'tính toán', 'xác suất', 'tích phân', 'đạo hàm',
            'vector', 'ma trận', 'hàm số', 'giới hạn', 'chuỗi',
            'nhiệt động', 'lượng tử', 'điện từ', 'sóng', 'quang học',
            'phản ứng hóa học', 'cân bằng', 'nồng độ', 'mol',
            'thuật toán', 'độ phức tạp', 'cấu trúc dữ liệu',
            'kinh tế vĩ mô', 'tài chính', 'thống kê',
        ]
        has_complex_topic = any(kw in question.lower() for kw in complex_keywords)
        
        # Check for reasoning/analysis keywords
        reasoning_keywords = [
            'giải thích', 'phân tích', 'so sánh', 'đánh giá',
            'nguyên nhân', 'hệ quả', 'mối quan hệ', 'ảnh hưởng',
            'tại sao', 'như thế nào', 'điều gì xảy ra nếu',
        ]
        needs_reasoning = any(kw in question.lower() for kw in reasoning_keywords)
        
        # Decision logic
        use_large = False
        reason = ""
        
        if has_math:
            use_large = True
            reason = "math/formula"
        elif is_long_context and many_choices:
            use_large = True
            reason = "long_context+many_choices"
        elif is_long_context and (has_complex_topic or needs_reasoning):
            use_large = True
            reason = "long_context+complex"
        elif many_choices and has_complex_topic:
            use_large = True
            reason = "many_choices+complex"
        elif num_choices > 6:  # A-G or more, always use large
            use_large = True
            reason = "too_many_choices"
        
        return ("large" if use_large else "small", reason)

    def call_llm_api(self, question, choices, model_type="small", timeout=60):
        """
        Call LLM API with specified model type.
        model_type: 'large' or 'small'
        """
        if model_type == "large":
            api_url = API_URL_LARGE
            model_name = MODEL_LARGE
            headers = self.get_headers("LLM large")
        else:
            api_url = API_URL_SMALL
            model_name = MODEL_SMALL
            headers = self.get_headers("LLM small")

        # Build choices string - support A-Z
        num_choices = len(choices)
        labels = [chr(ord('A') + i) for i in range(min(num_choices, 26))]  # A-Z
        
        choices_str = ""
        for i, c in enumerate(choices[:26]):  # Max 26 choices
            choices_str += f"{labels[i]}. {c}\n"

        # Different prompts for different models
        if model_type == "large":
            prompt = (
                f"Bạn là một chuyên gia giải đáp câu hỏi trắc nghiệm. "
                f"Hãy phân tích kỹ càng và chọn đáp án đúng nhất.\n\n"
                f"Câu hỏi: {question}\n\n"
                f"Các lựa chọn:\n{choices_str}\n"
                f"Hãy suy nghĩ từng bước và chọn đáp án đúng nhất. "
                f"Trả lời bằng DUY NHẤT một chữ cái viết hoa ({labels[0]}-{labels[-1]})."
            )
            max_tokens = 50
            temperature = 0.1
        else:
            prompt = (
                f"Câu hỏi: {question}\n"
                f"Các lựa chọn:\n{choices_str}\n"
                f"Chọn đáp án đúng nhất. Chỉ trả lời DUY NHẤT 1 ký tự ({labels[0]}-{labels[-1]})."
            )
            max_tokens = 10
            temperature = 0.0

        payload = {
            "model": model_name,
            "messages": [{"role": "user", "content": prompt}],
            "max_tokens": max_tokens,
            "temperature": temperature,
            "stream": False,
        }

        try:
            resp = requests.post(api_url, headers=headers, json=payload, timeout=timeout)
            resp.raise_for_status()
            data = resp.json()

            if "choices" in data and data["choices"]:
                msg = data["choices"][0].get("message", {})
                return (msg.get("content") or "").strip()

            return None

        except requests.exceptions.HTTPError as e:
            try:
                print(f"HTTPError ({model_type}):", e, "| Response:", resp.text[:200])
            except Exception:
                print(f"HTTPError ({model_type}):", e)
            return None
        except Exception as e:
            print(f"API Call Error ({model_type}):", e)
            return None

    def extract_answer(self, text, num_choices):
        """Extract answer letter from model output. Support A-Z based on num_choices."""
        if not text:
            return "A"

        t = text.strip().upper()
        
        # Generate valid answers based on number of choices
        max_letter = chr(ord('A') + min(num_choices, 26) - 1)
        valid_pattern = f"[A-{max_letter}]"

        # Prefer standalone letter
        m = re.search(rf"\b({valid_pattern})\b", t)
        if m:
            return m.group(1)

        # Check if starts with valid letter
        for i in range(min(num_choices, 26)):
            letter = chr(ord('A') + i)
            if t.startswith(letter):
                return letter

        # Look for letter anywhere
        m = re.search(valid_pattern, t)
        if m:
            return m.group(0)

        return "A"  # Default fallback

    def answer_question(self, question, choices):
        """
        Main method to answer a question using multi-model strategy.
        Returns: (answer, time_taken, model_used)
        """
        num_choices = len(choices)
        
        # Step 1: Classify question difficulty
        model_type, reason = self.classify_question_difficulty(question, choices)
        
        # Step 2: Call appropriate model
        start = time.time()
        raw_response = self.call_llm_api(question, choices, model_type=model_type)
        
        # Step 3: If small model fails or returns uncertain, try large
        if model_type == "small" and (raw_response is None or len(raw_response.strip()) == 0):
            model_type = "large"
            reason = "fallback_from_small"
            raw_response = self.call_llm_api(question, choices, model_type="large")
        
        end = time.time()
        
        # Step 4: Extract answer
        answer = self.extract_answer(raw_response, num_choices)
        
        # Update stats
        self.stats[model_type] += 1
        
        return answer, end - start, model_type, reason

    def print_stats(self):
        """Print model usage statistics"""
        total = self.stats["large"] + self.stats["small"]
        if total > 0:
            print(f"\n=== Model Usage Statistics ===")
            print(f"   - LLM Large: {self.stats['large']} ({100*self.stats['large']/total:.1f}%)")
            print(f"   - LLM Small: {self.stats['small']} ({100*self.stats['small']/total:.1f}%)")


def main():
    # Determine input path (local fallback for dev)
    input_path = INPUT_FILE
    if not os.path.exists(input_path):
        print(f"{INPUT_FILE} not found. Checking local data/test.json...")
        local_test = os.path.join("data", "test.json")
        if os.path.exists(local_test):
            input_path = local_test
            print(f"Using {input_path} for testing.")
        else:
            print("No input file found. Exiting.")
            return

    # Initialize multi-model pipeline
    try:
        pipeline = MultiModelPipeline()
        print("[OK] Multi-model pipeline initialized successfully.")
        print("     Models: LLM Large (complex), LLM Small (simple)")
    except Exception as e:
        print(f"Error initializing pipeline: {e}")
        return

    # Load questions
    with open(input_path, "r", encoding="utf-8") as f:
        test = json.load(f)

    print(f"Loaded {len(test)} questions.")

    results = []
    results_time = []

    for item in tqdm(test, desc="Processing questions"):
        qid = item.get("qid")
        question_text = item.get("question", "")
        choices = item.get("choices", [])

        answer, t_infer, model_used, reason = pipeline.answer_question(question_text, choices)

        results.append({"qid": qid, "answer": answer})
        results_time.append({
            "qid": qid, 
            "answer": answer, 
            "time": round(t_infer, 6),
            "model": model_used,
            "reason": reason
        })

    # Write CSVs with required headers/order
    df = pd.DataFrame(results, columns=["qid", "answer"])
    df.to_csv(OUTPUT_FILE, index=False)

    df_t = pd.DataFrame(results_time, columns=["qid", "answer", "time", "model", "reason"])
    df_t.to_csv(OUTPUT_TIME_FILE, index=False)

    print(f"\n[OK] Saved: {OUTPUT_FILE}")
    print(f"[OK] Saved: {OUTPUT_TIME_FILE}")
    
    # Print statistics
    pipeline.print_stats()


if __name__ == "__main__":
    main()
