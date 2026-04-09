"""
Inference pipeline using a self-hosted model served via SGLang
(OpenAI-compatible API).

Before running, start the SGLang server:
    python -m sglang.launch_server \
        --model-path <your_model_path> \
        --host 0.0.0.0 \
        --port 8008 \
        --dp 2 --tp 1

Then set the server URL:
    export OPENAI_BASE_URL=http://localhost:8008/v1

Usage:
    python inference/inference_sglang.py
"""
import os
import warnings
from tqdm import tqdm
import json
from dotenv import load_dotenv

# Suppress NumPy compatibility warnings
warnings.filterwarnings("ignore", message="A module that was compiled using NumPy 1.x cannot be used in NumPy")
warnings.filterwarnings("ignore", category=UserWarning, module="torch")
warnings.filterwarnings("ignore", category=UserWarning, module="numpy")

from scholarqa.rag.reranker.reranker_base import CrossEncoderScores
from scholarqa.rag.reranker.modal_engine import ModalReranker
from scholarqa.rag.retrieval import PaperFinderWithReranker
from scholarqa.rag.retriever_base import FullTextRetriever
from scholarqa import ScholarQA

from scholarqa.llms.constants import (
    CLAUDE_37_SONNET, GPT_4o, GPT_4o_MINI,
    GEMINI_20_FLASH, GEMINI_15_PRO, GEMINI_25_PRO,
    CLAUDE_35_SONNET, GPT_o3, GPT_o4_MINI, GPT_4_1
)


class Args:
    pass


def load_env():
    """Load environment variables from .env file."""
    load_dotenv()
    required = ["S2_API_KEY"]
    missing = [v for v in required if not os.getenv(v)]
    if missing:
        print(f"Warning: Missing environment variables: {', '.join(missing)}")
        print("Please create a .env file based on .env.example")


def safe_json_dump(data, folder_path, file_name):
    os.makedirs(folder_path, exist_ok=True)
    with open(os.path.join(folder_path, file_name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def main(args):
    load_env()

    # Point to your SGLang server
    sglang_url = os.getenv("OPENAI_BASE_URL", "http://localhost:8008/v1")
    os.environ["OPENAI_BASE_URL"] = sglang_url

    retriever = FullTextRetriever(n_retrieval=256, n_keyword_srch=20)
    reranker = ModalReranker(app_name='ai2-scholar-qa', api_name='inference_api', batch_size=256, gen_options=dict())
    paper_finder = PaperFinderWithReranker(retriever, reranker, n_rerank=args.n_rerank, context_threshold=0.5)
    scholar_qa = ScholarQA(paper_finder=paper_finder, run_table_generation=False, llm_model=args.llm_model)

    # Set trace paths based on split
    if args.split == "test":
        version = "v2"
        trace_path = "data/test_sqa_traces"
    elif args.split == "dev":
        version = "v1"
        trace_path = "data/dev_traces"
    else:
        raise ValueError("Invalid split. Use 'dev' or 'test'")

    data_files = f"data/rubrics/rubrics_{version}_recomputed.json"
    with open(data_files, "r", encoding="utf-8") as f:
        rubrics = json.load(f)

    # Read cached retrieval traces
    traces = {}
    for file in os.listdir(trace_path):
        with open(f"{trace_path}/{file}", "r", encoding="utf-8") as f:
            item = json.load(f)
            traces[item["query"]] = item

    # Optionally replace with intent-aware re-ranked traces
    if args.rerank == "intent":
        rerank_file = f"data/rerank_traces_{args.split}.json"
        with open(rerank_file, "r", encoding="utf-8") as f:
            traces = json.load(f)

    queries = [item["question"] for item in rubrics if item["question"] in traces]
    print(f"Number of queries: {len(queries)}")

    output, raw_output, clean_output = [], [], []

    # Build a display name for output files
    llm_display_name = args.llm_model.replace("openai/", "").replace("Qwen/", "")
    llm_display_name = llm_display_name.lower().replace('/', '-').split('-')
    llm_display_name = "-".join(llm_display_name[0:4])

    if args.rerank == "intent":
        llm_display_name += "-intent"

    if args.debug:
        queries = queries[:2]

    for query in tqdm(queries):
        answer, json_answer, clean_json_answer = scholar_qa.answer_query(
            query=query,
            response_type_generation="cache",
            cached_snippets=traces[query],
            args=args
        )
        output.append(json_answer)
        raw_output.append(answer)
        clean_output.append(clean_json_answer)

    suffix = "_debug" if args.debug else ""
    safe_json_dump(output, f"output/{args.split}/", f"sqa_output_{args.intent}_{llm_display_name}{suffix}.json")
    safe_json_dump(raw_output, f"output/{args.split}/raw/", f"raw_output_{args.intent}_{llm_display_name}{suffix}.json")
    safe_json_dump(clean_output, f"output/{args.split}/formatted/", f"formatted_output_{args.intent}_{llm_display_name}{suffix}.json")


if __name__ == "__main__":
    args = Args()

    # Model path on your SGLang server (must match --model-path when starting server)
    # Example: "openai/Qwen/Qwen3-8B" or a fine-tuned checkpoint
    args.llm_model = "openai/Qwen/Qwen3-8B"  # Replace with your model path

    args.split = "test"        # "dev" or "test"
    args.n_rerank = 50
    args.max_prompt_tokens = 22000
    args.prompt_extraction = "no"
    args.debug = False

    # Intent variants: "default", "cit", "pit", "pcit"
    # Gemini-guided variants: "gdefault", "gcit", "gpit", "gpcit"
    for intent in ["default", "cit", "pit", "pcit"]:
        print(f"Running for intent: {intent}")
        args.intent = intent
        args.citations_format = "quotes"
        args.use_inline_citations = False
        args.complex_citations = False
        args.rerank = "no"  # "no" or "intent"

        main(args)
