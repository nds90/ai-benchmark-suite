"""
Coding Benchmark Runner — code generation, code completion, code editing.
"""
import time
import re
import httpx
from app.benchmarks.base import BaseBenchmarkRunner


class CodingBenchmarkRunner(BaseBenchmarkRunner):
    modality = "coding"

    async def run_single_sample(self, sample: dict, client: httpx.AsyncClient) -> dict:
        endpoint = self.model_config.get("api_endpoint", "")
        prompt = sample.get("input_data", "")
        expected = sample.get("expected_output", "")
        max_tokens = self.run_config.get("max_tokens", 2048)

        body = {
            "model": self.model_config.get("name", ""),
            "messages": [
                {"role": "system", "content": "You are an expert programmer. Generate clean, efficient code. Return ONLY the code without explanations."},
                {"role": "user", "content": prompt},
            ],
            "max_tokens": max_tokens,
            "temperature": 0.0,
        }

        start = time.perf_counter()
        response = await client.post(endpoint, json=body)
        elapsed = (time.perf_counter() - start) * 1000
        response.raise_for_status()
        data = response.json()

        code_output = data.get("choices", [{}])[0].get("message", {}).get("content", "")
        token_count = data.get("usage", {}).get("completion_tokens", 0)

        # Evaluate code quality
        code_quality = _evaluate_code_quality(code_output)
        security_score = _evaluate_security(code_output)
        runtime_efficiency = _estimate_runtime_efficiency(code_output)

        # Check if code matches expected (simplified)
        code_correct = _check_code_correctness(code_output, expected)

        return {
            "sample_id": sample.get("id"),
            "input_data": prompt,
            "expected_output": expected,
            "actual_output": code_output,
            "latency_ms": round(elapsed, 2),
            "tokens_generated": token_count,
            "tokens_per_second": round(token_count / (elapsed / 1000), 2) if elapsed > 0 else 0,
            "time_to_first_token_ms": None,
            "success": True,
            "error": None,
            "metadata": {
                "code_quality": code_quality,
                "security_score": security_score,
                "runtime_efficiency": runtime_efficiency,
                "code_correct": code_correct,
                "has_tests": _has_tests(code_output),
                "language": _detect_language(code_output),
            },
        }

    def compute_aggregate_metrics(self) -> dict[str, float]:
        successful = [r for r in self.results if r.get("success")]
        total = len(self.results)
        latency_stats = self._compute_latency_stats()

        pass_count = sum(1 for r in successful if r.get("metadata", {}).get("code_correct"))
        execution_success = len(successful) / total if total > 0 else 0

        quality_scores = [r.get("metadata", {}).get("code_quality", 0) for r in successful]
        security_scores = [r.get("metadata", {}).get("security_score", 0) for r in successful]
        efficiency_scores = [r.get("metadata", {}).get("runtime_efficiency", 0) for r in successful]
        test_coverage = [r.get("metadata", {}).get("has_tests", False) for r in successful]

        return {
            "pass_at_k": round(pass_count / len(successful), 4) if successful else 0,
            "execution_success_rate": round(execution_success, 4),
            "coding_latency": round(latency_stats["mean"], 2),
            "code_quality_score": round(sum(quality_scores) / len(quality_scores), 2) if quality_scores else 0,
            "runtime_efficiency": round(sum(efficiency_scores) / len(efficiency_scores), 2) if efficiency_scores else 0,
            "security_score": round(sum(security_scores) / len(security_scores), 2) if security_scores else 0,
            "test_coverage": round(sum(1 for t in test_coverage if t) / len(test_coverage), 4) if test_coverage else 0,
        }


def _evaluate_code_quality(code: str) -> float:
    """Heuristic code quality scoring."""
    score = 50.0

    # Has docstrings/comments
    if '"""' in code or "'''" in code or "//" in code:
        score += 10

    # Proper naming (camelCase/snake_case)
    if re.search(r'[a-z]+_[a-z]+', code) or re.search(r'[a-z]+[A-Z]', code):
        score += 10

    # Error handling
    if "try:" in code or "catch" in code or "except" in code:
        score += 10

    # No magic numbers
    if not re.search(r'==\s*\d{4,}', code):
        score += 5

    # Reasonable length (not too short, not absurdly long)
    lines = code.strip().split("\n")
    if 5 < len(lines) < 200:
        score += 10
    elif len(lines) <= 2:
        score -= 20

    # Type hints (Python)
    if "-> " in code or ": str" in code or ": int" in code:
        score += 5

    return min(100, max(0, score))


def _evaluate_security(code: str) -> float:
    """Heuristic security scoring."""
    score = 100.0
    vulnerabilities = [
        (r'eval\s*\(', -25, "eval() usage"),
        (r'exec\s*\(', -25, "exec() usage"),
        (r'os\.system\s*\(', -20, "os.system() — shell injection risk"),
        (r'subprocess\.call\s*\(.+shell\s*=\s*True', -20, "shell=True — injection risk"),
        (r'password\s*=\s*["\']', -30, "hardcoded password"),
        (r'api[_-]?key\s*=\s*["\']', -30, "hardcoded API key"),
        (r'SELECT\s+.+FROM.+WHERE.+\+', -20, "SQL injection — string concatenation"),
        (r'innerHTML\s*=', -15, "XSS — innerHTML"),
        (r'document\.write', -15, "XSS — document.write"),
        (r'md5\s*\(', -10, "MD5 — weak hash"),
    ]

    for pattern, penalty, _desc in vulnerabilities:
        if re.search(pattern, code, re.IGNORECASE):
            score += penalty

    return min(100, max(0, score))


def _estimate_runtime_efficiency(code: str) -> float:
    """Heuristic runtime efficiency estimation."""
    score = 70.0

    # Check for obvious inefficiencies
    if re.search(r'for\s+.+\s+in\s+.+:\s*\n\s*for\s+', code):
        score -= 15  # nested loops

    if ".sort()" in code and "sorted(" not in code:
        score += 5  # in-place sort

    # List comprehension vs loop
    if re.search(r'\[.+for\s+.+\s+in\s+', code):
        score += 5

    # Generator expression
    if re.search(r'\(.+for\s+.+\s+in\s+', code):
        score += 5

    # Recursive without memoization
    if "def " in code and code.count("return") > 2 and "lru_cache" not in code and "@cache" not in code:
        score -= 10

    return min(100, max(0, score))


def _check_code_correctness(code: str, expected: str) -> bool:
    """Simplified code correctness check."""
    if not expected:
        return len(code.strip()) > 10

    # Check key elements from expected output
    expected_stripped = expected.strip().lower()
    code_stripped = code.strip().lower()

    # Extract function names from expected
    expected_funcs = set(re.findall(r'def\s+(\w+)', expected))
    code_funcs = set(re.findall(r'def\s+(\w+)', code))

    if expected_funcs and not code_funcs:
        return False

    if expected_funcs:
        match_ratio = len(expected_funcs & code_funcs) / len(expected_funcs)
        if match_ratio < 0.5:
            return False

    # Check key logic patterns
    key_patterns = re.findall(r'(?:for|while|if|return|class|def|import)\s+\w+', expected_stripped)
    matches = sum(1 for p in key_patterns if p in code_stripped)
    return matches >= len(key_patterns) * 0.5 if key_patterns else len(code_stripped) > 10


def _has_tests(code: str) -> bool:
    return any(p in code for p in ["def test_", "def it_", "describe(", "assert ", "assertEqual", "expect("])


def _detect_language(code: str) -> str:
    if "def " in code and "import " in code:
        return "python"
    elif "function " in code or "const " in code or "let " in code:
        return "javascript"
    elif "public class " in code or "public static " in code:
        return "java"
    elif "fn " in code and "let " in code:
        return "rust"
    elif "func " in code and "package " in code:
        return "go"
    return "unknown"
