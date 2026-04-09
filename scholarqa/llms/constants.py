from collections import namedtuple

GPT_4_TURBO = "openai/gpt-4-turbo-2024-04-09"
GPT_4o = "openai/gpt-4o-2024-08-06"
GPT_o3 = "openai/o3"
GPT_4_1 = "openai/gpt-4.1-2025-04-14"
GPT_o4_MINI = "openai/o4-mini"
GPT_4o_MINI = "openai/gpt-4o-mini"
CLAUDE_3_OPUS = "anthropic/claude-3-opus-20240229"
CLAUDE_35_SONNET = "anthropic/claude-3-5-sonnet-20241022"
CLAUDE_37_SONNET = "anthropic/claude-3-7-sonnet-20250219"
CLAUDE_4_SONNET = "anthropic/claude-sonnet-4-20250514"
LLAMA_405_TOGETHER_AI = "together_ai/meta-llama/Meta-Llama-3.1-405B-Instruct-Turbo"
GEMINI_25_PRO = "gemini/gemini-2.5-pro-preview-05-06"
GEMINI_15_PRO = "gemini/gemini-1.5-pro"
GEMINI_20_FLASH = "gemini/gemini-2.0-flash"
GEMINI_25_FLASH = "gemini/gemini-2.5-flash"

CompletionResult = namedtuple("CompletionCost",
                              ["content", "model", "cost", "input_tokens", "output_tokens", "total_tokens"])

CostReportingArgs = namedtuple("CostReportingArgs", ["task_id", "user_id", "msg_id", "description", "model"])

CostAwareLLMResult = namedtuple("CostAwareLLMResult", ["result", "tot_cost", "models"])
