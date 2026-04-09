"""
SFT Data Generation (Annotation)

Runs the ScholarQA pipeline on a set of training queries to generate
silver-labeled answer annotations used for supervised fine-tuning.

Data paths:
  - Query CSV:   data/sft/queries.csv      (one query per line)
  - Traces dir:  data/sft/traces/          (cached retrieval traces, one JSON per query)
  - Query map:   data/sft/query_mapping.json  (maps query text -> trace file ID)

Output is saved to output/annotation/<split>/

Usage:
    python sft/annotate.py
"""
import os
import warnings
from tqdm import tqdm
import json
import pandas as pd
from dotenv import load_dotenv

# Suppress NumPy compatibility warnings
warnings.filterwarnings("ignore", message="A module that was compiled using NumPy 1.x cannot be used in NumPy")
warnings.filterwarnings("ignore", category=UserWarning, module="torch")
warnings.filterwarnings("ignore", category=UserWarning, module="numpy")

from scholarqa.rag.reranker.modal_engine import ModalReranker
from scholarqa.rag.retrieval import PaperFinderWithReranker
from scholarqa.rag.retriever_base import FullTextRetriever
from scholarqa import ScholarQA

from scholarqa.llms.constants import (
    GEMINI_25_PRO, GPT_4o, GPT_4o_MINI, GPT_4_1
)


class Args:
    pass


def load_env():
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


def read_query_csv(path):
    df = pd.read_csv(path, header=None)
    return [df.iloc[i][0] for i in range(df.shape[0])]


def main(args):
    load_env()

    retriever = FullTextRetriever(n_retrieval=256, n_keyword_srch=20)
    reranker = ModalReranker(app_name='ai2-scholar-qa', api_name='inference_api', batch_size=256, gen_options=dict())
    paper_finder = PaperFinderWithReranker(retriever, reranker, n_rerank=args.n_rerank, context_threshold=0.5)
    scholar_qa = ScholarQA(paper_finder=paper_finder, run_table_generation=False, llm_model=args.llm_model)

    # Load query mapping (query text -> trace file ID)
    query_mapping_path = "data/sft/query_mapping.json"
    with open(query_mapping_path, "r", encoding="utf-8") as f:
        sqa_query_mapping = json.load(f)

    # Load queries from CSV
    queries = read_query_csv("data/sft/queries.csv")
    for query in queries:
        assert query in sqa_query_mapping, f"Query not found in mapping: {query}"

    # Load cached retrieval traces
    traces = {}
    trace_dir = "data/sft/traces"
    for query in queries:
        trace_file = os.path.join(trace_dir, f"{sqa_query_mapping[query]}.json")
        with open(trace_file, "r", encoding="utf-8") as f:
            traces[query] = json.load(f)

    print(f"Number of queries: {len(queries)}")
    output, raw_output, clean_output = [], [], []

    llm_display_name = args.llm_model.replace('/', '-').split('-')
    llm_display_name = "-".join(llm_display_name[1:4])
    if not args.use_inline_citations:
        llm_display_name += "-no-1hop"

    query_iter = queries[:2] if args.debug else queries
    for query in tqdm(query_iter):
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
    out_dir = f"output/annotation/{args.split}"
    safe_json_dump(output, out_dir, f"sqa_output_{args.intent}_{llm_display_name}{suffix}.json")
    safe_json_dump(raw_output, f"{out_dir}/raw", f"raw_output_{args.intent}_{llm_display_name}{suffix}.json")
    safe_json_dump(clean_output, f"{out_dir}/formatted", f"formatted_output_{args.intent}_{llm_display_name}{suffix}.json")


if __name__ == "__main__":
    args = Args()
    args.llm_model = GEMINI_25_PRO
    args.split = "train"
    args.n_rerank = 50
    args.rerank = "no"
    args.max_prompt_tokens = 30000
    args.prompt_extraction = "no"
    args.debug = False

    for intent in ["default"]:
        print(f"Running for intent: {intent}")
        args.intent = intent
        args.citations_format = "quotes"
        args.complex_citations = False
        args.use_inline_citations = False
        main(args)
