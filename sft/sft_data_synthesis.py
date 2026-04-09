"""
SFT Data Format Conversion

Converts raw ScholarQA annotations into the chat-format JSONL expected by
open-instruct for supervised fine-tuning.

Input:  output/annotation/<split>/raw/raw_output_<intent>_<model>.json
Output: output/annotation/scholarqa_<intent>_<model>_sft.jsonl

Usage:
    python sft/sft_data_synthesis.py
"""
import os
import re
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

from scholarqa.llms.constants import GEMINI_25_PRO


class Args:
    pass


def load_env():
    load_dotenv()


def convert_to_messages(example):
    """Convert a prompt-completion pair to chat messages format (open-instruct)."""
    example["messages"] = [
        {"role": "user", "content": example["prompt"]},
        {"role": "assistant", "content": example["completion"]},
    ]
    return example


def remove_intent_tags(text):
    """Strip intent annotation tags from the baseline variant output."""
    text = text.replace("TLDR; ", "")
    text = re.sub(r'\[bcit\].*?\[ecit\]', '', text)
    text = re.sub(r'\<bcit\>.*?\<ecit\>', '', text)
    text = re.sub(r'\[bpit\].*?\[epit\]', '', text)
    text = re.sub(r'\<bpit\>.*?\<epit\>', '', text)
    return re.sub(r'\s+', ' ', text).strip()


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

    # Load query mapping
    with open("data/sft/query_mapping.json", "r", encoding="utf-8") as f:
        sqa_query_mapping = json.load(f)

    llm_display_name = args.llm_model.replace('/', '-').split('-')
    llm_display_name = "-".join(llm_display_name[1:4])
    if not args.use_inline_citations:
        llm_display_name += "-no-1hop"

    sft_data_points = []

    for split in args.splits:
        queries = read_query_csv(f"data/sft/queries_{split}.csv")
        traces = {}
        trace_dir = "data/sft/traces"
        for query in queries:
            trace_file = os.path.join(trace_dir, f"{sqa_query_mapping[query]}.json")
            with open(trace_file, "r", encoding="utf-8") as f:
                traces[query] = json.load(f)

        print(f"Split {split}: {len(queries)} queries")

        raw_answer_path = f"output/annotation/{split}/raw/raw_output_{args.intent}_{llm_display_name}.json"
        with open(raw_answer_path, "r", encoding="utf-8") as f:
            raw_answers = json.load(f)

        for i, query in enumerate(tqdm(queries)):
            # Get the prompt (no generation, just prompt extraction)
            prompt, _, _ = scholar_qa.answer_query(
                query=query,
                response_type_generation="cache",
                cached_snippets=traces[query],
                args=args
            )
            completion = raw_answers[i]['cache']

            # For the baseline variant, strip intent tags
            if args.intent == "default":
                completion = remove_intent_tags(completion)

            item = convert_to_messages({'prompt': prompt, 'completion': completion})
            sft_data_points.append(item)

    out_file = f"output/annotation/scholarqa_{args.intent}_{llm_display_name}_sft.jsonl"
    os.makedirs(os.path.dirname(out_file), exist_ok=True)
    with open(out_file, "w", encoding="utf-8") as f:
        for dp in sft_data_points:
            f.write(json.dumps(dp) + "\n")
    print(f"Saved {len(sft_data_points)} SFT data points to {out_file}")


if __name__ == "__main__":
    args = Args()
    args.llm_model = GEMINI_25_PRO
    args.splits = ["train"]    # list of split names
    args.n_rerank = 50
    args.rerank = "no"
    args.max_prompt_tokens = 30000
    args.debug = False

    for intent in ["default"]:
        print(f"Processing intent: {intent}")
        args.intent = intent
        args.citations_format = "quotes"
        args.complex_citations = False
        args.use_inline_citations = False
        args.prompt_extraction = "yes"
        main(args)
