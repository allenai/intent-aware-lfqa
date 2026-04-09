import os
import time
import subprocess
import sys
from tqdm import tqdm
import copy
import json
from scholarqa.llms.litellm_helper import llm_completion

from scholarqa.llms.constants import CLAUDE_37_SONNET, GPT_4o, GPT_4o_MINI, GEMINI_25_PRO, GPT_o3
from scholarqa.llms.rerank_prompts import RERANK_PROMPT_CIT, RERANK_PROMPT

class Args:
    pass



def safe_json_dump(data, folder_path, file_name):
    # if the folder path does not exist, create it
    if not os.path.exists(folder_path):
        os.makedirs(folder_path)

    with open(os.path.join(folder_path, file_name), "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)


def rerank_main(args, queries, traces, n_quotes=50):

    use_inline_citations = args.use_inline_citations
    complex_citations = args.complex_citations

    responses = []

    if args.debug:
        queries = queries[:2]

    for query in tqdm(queries):
        this_traces = traces[query]["quotes"]["quotes"]

        quotes = ""
        quote_dict = {}
        for quote in this_traces[:n_quotes]:
            quote_dict[quote['key']] = quote['snippets']
            if quote['inline_citations'] and use_inline_citations:
                for inline_quote in quote['inline_citations']:
                            quote_dict[inline_quote] = quote['inline_citations'][inline_quote]
        if complex_citations:
            quotes += "\n".join([str(k) + ": " + v.replace("\n", " ") for k, v in quote_dict.items()])
        if args.intent == "cit":
            prompt = copy.deepcopy(RERANK_PROMPT_CIT)
        else:
            prompt = copy.deepcopy(RERANK_PROMPT)
        prompt = prompt.replace("[query]", query)
        prompt = prompt.replace("[section_references]", quotes)
        
        response = llm_completion(user_prompt=prompt,
                                  system_prompt=None, fallback=GPT_4o, model=args.llm_model) 
        responses.append(response.content)

    llm_display_name = args.llm_model.replace('/', '-').split('-')
    llm_display_name = "-".join(llm_display_name[1:4])
    
    # save the responses
    if args.debug:
        safe_json_dump(responses, f"./reranked_outputs/{args.split}/debug/", f"reranked_output_{args.intent}_{llm_display_name}_debug.json")
    else:
        safe_json_dump(responses, f"./reranked_outputs/{args.split}/", f"reranked_output_{args.intent}_{llm_display_name}.json")

    return responses


if __name__ == "__main__":
    from dotenv import load_dotenv
    load_dotenv()

    args = Args()
    args.split = "test"
    args.llm_model = GEMINI_25_PRO
    args.use_inline_citations = False
    args.complex_citations = True
    args.intent = "default"
    args.n_quotes = 50
    args.debug = False

    # load the rubrics
    traces = {}
        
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
        
    for file in os.listdir(trace_path):
        with open(f"{trace_path}/{file}", "r", encoding="utf-8") as f:
            item = json.load(f)
            traces[item["query"]] = item

    queries = []
    for item in rubrics:
        if item["question"] in list(traces.keys()):
            queries.append(item["question"])
        else:
            print(f"Query {item['question']} not in traces")

    for intent in ["default"]:
        args.intent = intent
        responses = rerank_main(args, queries, traces, args.n_quotes)    