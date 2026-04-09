"""
Inference pipeline using commercial LLMs (Gemini, GPT, Claude).

Usage:
    python inference/inference_commercial.py

Make sure to set your API keys in a .env file (see .env.example).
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

    llm_display_name = (
        args.llm_model.replace("openai/", "").replace("Qwen/", "")
        .lower().replace('/', '-')
    )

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

    # Choose the LLM model
    args.llm_model = GEMINI_25_PRO  # or GPT_4o, CLAUDE_37_SONNET, etc.

    args.split = "test"        # "dev" or "test"
    args.n_rerank = 50
    args.max_prompt_tokens = 30000
    args.prompt_extraction = "no"
    args.debug = False

    # Intent variants: "default", "cit", "pit", "pcit"
    for intent in ["default"]:
        print(f"Running for intent: {intent}")
        args.intent = intent
        args.citations_format = "quotes"
        args.use_inline_citations = False
        args.complex_citations = False
        args.rerank = "no"  # "no" or "intent"

        main(args)
