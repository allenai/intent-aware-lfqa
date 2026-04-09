import logging
import os
import re
import copy
from threading import Thread
from time import time
from typing import List, Any, Dict, Tuple, Generator
from uuid import uuid4

import pandas as pd
from anyascii import anyascii
from langsmith import traceable
from bs4 import BeautifulSoup

from scholarqa.config.config_setup import LogsConfig
from scholarqa.llms.constants import CostAwareLLMResult, CLAUDE_37_SONNET, GPT_4o, GPT_4o_MINI, GEMINI_20_FLASH, GEMINI_15_PRO, CLAUDE_35_SONNET, GPT_4_1
from scholarqa.llms.litellm_helper import CLAUDE_37_SONNET, CostAwareLLMCaller, CostReportingArgs
from scholarqa.llms.prompts import SYSTEM_PROMPT_QUOTE_PER_PAPER, SYSTEM_PROMPT_QUOTE_CLUSTER, PROMPT_ASSEMBLE_SUMMARY, MERGED_SCHOLARQA_PROMPT, MERGED_SCHOLARQA_PROMPT_CIT, MERGED_SCHOLARQA_PROMPT_PIT, MERGED_SCHOLARQA_PROMPT_PCIT, SQA_PROMPT, SQA_PROMPT_CIT, SQA_PROMPT_PIT, SQA_PROMPT_PCIT, SQA_PROMPT_V1
from scholarqa.llms.prompts import SQA_PROMPT_CIT_SIMPLE, SQA_PROMPT_PIT_SIMPLE, SQA_PROMPT_PCIT_SIMPLE, SQA_PROMPT_SIMPLE, GEMINI_PROMPT_SIMPLE, GEMINI_PROMPT_CIT_SIMPLE, GEMINI_PROMPT_PIT_SIMPLE, GEMINI_PROMPT_PCIT_SIMPLE

from scholarqa.models import GeneratedSection, TaskResult, ToolRequest, CitationSrc
from scholarqa.postprocess.json_output_utils import get_json_summary
from scholarqa.preprocess.query_preprocessor import validate, decompose_query, LLMProcessedQuery
from scholarqa.rag.multi_step_qa_pipeline import MultiStepQAPipeline
from scholarqa.rag.retrieval import PaperFinder
from scholarqa.state_mgmt.local_state_mgr import AbsStateMgrClient, LocalStateMgrClient
from scholarqa.trace.event_traces import EventTrace
from scholarqa.utils import get_paper_metadata, NUMERIC_META_FIELDS, CATEGORICAL_META_FIELDS, get_ref_author_str, \
    make_int
from scholarqa.table_generation.table_model import TableWidget
from scholarqa.table_generation.table_generator import TableGenerator

logger = logging.getLogger(__name__)

# Regular expressions to fix weird formatting issues cause after citation linking in the evidences
CLOSE_BRACKET_PATTERN = r'(?<![\[|,\s*\d])(\d+\])'  # (Doe et al., 2024)10] --> (Doe et al., 2024)[10]
OPEN_BRACKET_PATTERN = r"(\[[\d+,]+),(?=[^\[]*$)"  # [8,9,(Doe et al., 2024) --> [8,9](Doe et al., 2024)

def convert_citations(text):
    def replace_cite(match):
        # Extract the numbers from inside the braces
        numbers = match.group(1)
        # Split by comma and strip whitespace
        num_list = [num.strip() for num in numbers.split(',')]
        # Convert to individual brackets
        return ' '.join(f'[{num}]' for num in num_list)
    
    # Pattern to match cite{...} with capture group for the contents
    pattern = r'cite\{([^}]+)\}'
    
    # Replace all occurrences
    result = re.sub(pattern, replace_cite, text)
    return result

def hard_fix_unicode_escapes(text):
    """Convert Unicode escape sequences to actual Unicode characters."""
    # Common Unicode escape sequences found in your file
    unicode_mappings = {
        r'\u2014': '—',  # em dash
        r'\u223c': '∼',  # tilde operator
        r'\u2022': '•',  # bullet
        r'\u2019': "'",  # right single quotation mark
        r'\u201c': '"',  # left double quotation mark
        r'\u201d': '"',  # right double quotation mark
        r'\u2013': '–',  # en dash
        r'\u00d7': '×',  # multiplication sign
        r'\u00b0': '°',  # degree sign
        r'\u201c': '',  # left double quotation mark
        r'\u201d': '',  # right double quotation mark
        r'\u2022': '•',  # bullet
        r'\u2248': '≈',  # approximately equal to
        r'\u223c': '∼',  # tilde operator
        r'\u223c': '∼',  # tilde operator
    }
    
    # Apply the mappings
    for escape_seq, unicode_char in unicode_mappings.items():
        text = text.replace(escape_seq, unicode_char)
    
    return text

def fix_unicode_escapes(text):
    """Convert Unicode escape sequences to actual Unicode characters."""
    
    # Handle \uXXXX patterns (4-digit hex)
    def decode_4_digit(match):
        try:
            return chr(int(match.group(1), 16))
        except ValueError:
            return match.group(0)
    
    # Handle \UXXXXXXXX patterns (8-digit hex)
    def decode_8_digit(match):
        try:
            return chr(int(match.group(1), 16))
        except ValueError:
            return match.group(0)
    
    # Handle \xXX patterns (2-digit hex)
    def decode_2_digit(match):
        try:
            return chr(int(match.group(1), 16))
        except ValueError:
            return match.group(0)
    
    # Apply all patterns
    text = re.sub(r'\\u([0-9a-fA-F]{4})', decode_4_digit, text)
    text = re.sub(r'\\U([0-9a-fA-F]{8})', decode_8_digit, text)
    text = re.sub(r'\\x([0-9a-fA-F]{2})', decode_2_digit, text)
    
    return hard_fix_unicode_escapes(text)

def remove_tagged_text_clean(text):

    text = text.replace("TLDR; ", "")

    # Remove text between [bcit] and [ecit], including the tags
    text = re.sub(r'\[bcit\].*?\[ecit\]', '', text)
    text = re.sub(r'\<bcit\>.*?\<ecit\>', '', text)
    # Remove text between [bpit] and [epit], including the tags
    text = re.sub(r'\[bpit\].*?\[epit\]', '', text)
    text = re.sub(r'\<bpit\>.*?\<epit\>', '', text)
    # Clean up multiple spaces
    return re.sub(r'\s+', ' ', text).strip()

def parse_text_response_to_json(text_string: str, question: str, sentences: list, args: dict):
    formatted_answer = {"question": question, "response": {"sections": []}}
    sections = text_string.split("SECTION;")[1:]
    for section in sections:
        if len(section.strip()) == 0:
            continue

        title, text = "", ""

        try:
            if "TLDR;" in section:
                title, text = section.split("\nTLDR;")
            else:
                title, text = section.split("\n", 1)
        except:
            title, text = "", section

        text = "TLDR;" + text

        # text = text.replace("TLDR;","")
        # text = text.replace("[Citation ","[")
        citations = []
        
        quote_dict = {}
    
        for quote in sentences:

            if args.citations_format == "candidates":
                # sentences = trace["candidates"]
                quote_dict[quote['key']] = quote['text']

            elif args.citations_format == "quotes":
                # sentences = trace["quotes"]
                quote_dict[quote['key']] = quote['snippets']
                if quote['inline_citations'] and args.use_inline_citations:
                    for inline_quote in quote['inline_citations']:
                        quote_dict[inline_quote] = quote['inline_citations'][inline_quote]

        if args.complex_citations:
            for k,v in quote_dict.items():
            # search for the pattern [corpus_id
                corpus_id = re.search(r'\[(\d+)\s+\|', k)
                if corpus_id:
                    search_key = re.escape(f"[{corpus_id.group(1)}")

                    # search for the pattern [corpus_id...\n or [corpus_id...]
                    pattern = rf'{search_key}.*?(?:\]|\n)'
                    text = re.sub(pattern, k, text)
                    if k in text:
                        citations.append({
                            "id": k,
                            "title": k,
                            "snippets": [v],
                        })
        else:
            # use re to replace all the [4, 6, 10],[4; 6; 10] cases with [4][6][10]
            text = re.sub(r'\[Citation ([\d; Citation]+)\]', 
                lambda m: ' '.join(f'[{num}]' for num in re.findall(r'\d+', m.group(1))), 
                text)
            text = re.sub(r'\[([0-9, ]+)\]', lambda m: ' '.join(f'[{x.strip()}]' for x in m.group(1).split(',')), text)
            # text = re.sub(r'\[([0-9, ]+)\]', lambda m: ' '.join(f'[{x.strip()}]' for x in m.group(1).split(';')), text)

            # cite{1,2,3} --> [1][2][3]
            text = convert_citations(text)

            citation_matches = re.findall(r"\[(\d+)\]", text)

            if args.citations_format == "candidates":
                citations = [
                    {
                        "id": f"[{cid}]",
                        "title": f"[{cid}]",
                        "snippets": [sentences[int(cid)-1]['text']],
                    }
                    for cid in sorted(set(citation_matches), key=int)
                ]
            else:
                quote_list = []                

                if args.rerank == "intent":
                    # rank the setences based on the "relevance_score" field
                    sorted_sentences = sorted(sentences[:args.n_rerank], key=lambda x: float(x["relevance_score"]), reverse=True)

                    for quote in sorted_sentences:
                        quote_list.append(quote_dict[quote["key"]])
                        if quote['inline_citations'] and args.use_inline_citations:
                            for inline_quote in quote['inline_citations']:
                                quote_list.append(quote_dict[inline_quote])
                else:
                    quote_list = list(quote_dict.values())
                
                for cid in sorted(set(citation_matches), key=int):
                    if int(cid)-1 > len(quote_list):
                        print(f"Error in citations: {cid}")
                        print(quote_list)
                        print(citation_matches)
                        # remove the citation from the citation_matches
                        citation_matches.remove(cid)
                
                citations = [
                    {
                        "id": f"[{cid}]",
                        "title": f"[{cid}]",
                        "snippets": [quote_list[int(cid)-1]],
                    }
                        for cid in sorted(set(citation_matches), key=int)
                    ]

        formatted_answer["response"]["sections"].append({
            "title": title.strip(),
            "text": text.strip(),
            "citations": citations,
        })

    # hard code to remove the intent tags before sending to inspect ai
    clean_answer = copy.deepcopy(formatted_answer)
    for section in clean_answer["response"]["sections"]:
        section["text"] = remove_tagged_text_clean(section["text"])

    return formatted_answer, clean_answer


def parse_html_response_to_json(html_string: str, question: str, sentences: list):
    soup = BeautifulSoup(html_string, 'html.parser')
    sections = []

    # Loop through each <h2> as a section
    for header in soup.find_all('h2'):
        title = header.get_text(strip=True)

        # Get TL;DR from the next <ul>
        ul = header.find_next_sibling('ul')
        tldr = ""
        if ul:
            li = ul.find('li')
            if li:
                tldr = li.get_text(strip=True).replace("TL;DR:", "").strip()

        # Collect all subsequent <p> tags until the next <h2>
        body_parts = []
        next_tag = ul.find_next_sibling() if ul else header.find_next_sibling()
        while next_tag and next_tag.name != 'h2':
            if next_tag.name == 'p':
                body_parts.append(next_tag.get_text(strip=True))
            next_tag = next_tag.find_next_sibling()

        full_text = f"TLDR; {tldr}\n\n" + "\n\n".join(body_parts)

        # use re to replace all the [4, 6, 10] cases with [4][6][10]
        full_text = re.sub(r'\[([0-9, ]+)\]', lambda m: ''.join(f'[{x.strip()}]' for x in m.group(1).split(',')), full_text)

        full_text.replace("TLDR;","")

        # Extract citations in format [number]
        citation_matches = re.findall(r"\[(\d+)\]", full_text)
        citations = [
            {
                "id": f"[{cid}]",
                "title": f"[{cid}]",
                "snippets": [sentences[int(cid)-1]['text']],
            }
            for cid in sorted(set(citation_matches), key=int)
        ]

        sections.append({
            "title": title,
            "text": full_text,
            "citations": citations
        })

    formatted_answer = {
        "question": question,
        "response": {
            "sections": sections
        }
    }
    
    clean_answer = copy.deepcopy(formatted_answer)
    for section in clean_answer["response"]["sections"]:
        section["text"] = remove_tagged_text_clean(section["text"])

    return formatted_answer, clean_answer


class ScholarQA:
    def __init__(
            self,
            # Required for webapp since a new process is created for each request, for library task_id can be None initially and assigned for each request as below
            paper_finder: PaperFinder,
            task_id: str = None,
            llm_model: str = CLAUDE_37_SONNET,
            multi_step_pipeline: MultiStepQAPipeline = None,
            state_mgr: AbsStateMgrClient = None,
            logs_config: LogsConfig = None,
            run_table_generation: bool = True,
            llm_kwargs: Dict[str, Any] = None,
            **kwargs
    ):
        if logs_config:
            self.logs_config = logs_config
        else:
            logger.info("initializing the log configs")
            self.logs_config = LogsConfig(llm_cache_dir="lib_llm_cache")
            self.logs_config.init_formatter()

        self.task_id = task_id
        self.paper_finder = paper_finder
        self.llm_model = llm_model
        fallback_llm = kwargs.get("fallback_llm", GPT_4o)
        self.validate = kwargs.get("validate", "OPENAI_API_KEY" in os.environ)
        if not self.validate:
            logger.warning("Validation of the query for harmful content is turned off")
        self.decomposer_llm = kwargs.get("decomposer_llm", self.llm_model)
        self.state_mgr = state_mgr if state_mgr else LocalStateMgrClient(self.logs_config.log_dir)
        self.llm_caller = CostAwareLLMCaller(self.state_mgr)
        self.llm_kwargs = llm_kwargs if llm_kwargs else dict()
        if not multi_step_pipeline:
            logger.info(f"Creating a new MultiStepQAPipeline with model: {llm_model} for all the steps")
            self.multi_step_pipeline = MultiStepQAPipeline(self.llm_model, fallback_llm=fallback_llm, **self.llm_kwargs)
        else:
            self.multi_step_pipeline = multi_step_pipeline

        self.tool_request = None
        self.table_llm = kwargs.get("table_llm", self.llm_model)
        self.table_generator = TableGenerator(paper_finder=paper_finder, llm_caller=self.llm_caller)
        self.run_table_generation = run_table_generation

    def update_task_state(
            self,
            status: str,
            step_estimated_time: int = 0,
            curr_response: List[GeneratedSection] = None,
            task_estimated_time: str = None,
    ):
        logger.info(status)
        if self.task_id and self.tool_request:
            self.state_mgr.update_task_state(
                self.task_id,
                self.tool_request,
                status,
                step_estimated_time,
                curr_response,
                task_estimated_time,
            )

    @traceable(name="Preprocessing: Validate and decompose user query")
    def preprocess_query(self, query: str, query_requirements: list[str], cost_args: CostReportingArgs=None) -> CostAwareLLMResult:
        if self.validate:
            # Validate the query for harmful/unanswerable content
            validate(query)
        # Decompose the query to get filters like year, venue, fos, citations, etc along with a re-written
        # version of the query and a query suitable for keyword search.
        llm_args = {"max_tokens": 4096*2}
        if self.llm_kwargs:
            llm_args.update(self.llm_kwargs)
        return self.llm_caller.call_method(
            cost_args=cost_args, method=decompose_query, query=query, requirements=query_requirements, decomposer_llm_model=self.decomposer_llm,
            **llm_args
        )

    @traceable(name="Retrieval: Find relevant paper passages for the query")
    def find_relevant_papers(self, llm_processed_query: LLMProcessedQuery, **kwargs) -> Tuple[
        List[Dict[str, Any]], List[Dict[str, Any]]]:
        # retrieval from vespa index
        start = time()
        rewritten_query = llm_processed_query.rewritten_query
        keyword_query = llm_processed_query.keyword_query
        self.update_task_state(
            f"Retrieving relevant passages from a corpus of 8M+ open access papers",
            step_estimated_time=5
        )
        # Get relevant paper passages from the Semantic Scholar index for the llm rewritten query
        snippet_results = self.paper_finder.retrieve_passages(query=rewritten_query,
                                                              **llm_processed_query.search_filters,
                                                              **kwargs)
        snippet_corpus_ids = {snippet["corpus_id"] for snippet in snippet_results}
        self.update_task_state(f"Retrieved {len(snippet_results)} highly relevant passages", step_estimated_time=1)

        if keyword_query:
            # Get additional papers from the Semantic Scholar api via keyword search
            search_api_results = self.paper_finder.retrieve_additional_papers(keyword_query,
                                                                              **llm_processed_query.search_filters)
            search_api_results = [item for item in search_api_results if item["corpus_id"] not in snippet_corpus_ids]
            self.update_task_state(
                f"Retrieved {len(search_api_results)} more papers from Semantic Scholar abstracts using keyword search",
                step_estimated_time=1)
        else:
            search_api_results = []
        logger.info("Retrieval time: %.2f", time() - start)

        return snippet_results, search_api_results

    @traceable(name="Retrieval: Rerank the passages and aggregate at paper level")
    def rerank_and_aggregate(self, user_query: str, retrieved_candidates: List[Dict[str, Any]], filter_paper_metadata: [
        Dict[str, Any]]) -> Tuple[pd.DataFrame, Dict[str, Any]]:
        if self.paper_finder.n_rerank > 0:
            self.update_task_state(
                f"Further re-rank and aggregate passages to focus on up to top {self.paper_finder.n_rerank} papers",
                step_estimated_time=10)
        start = time()
        #print("\n\nHI\n\n")
        reranked_candidates = self.paper_finder.rerank(user_query, retrieved_candidates)
        #print("\n\nHI1\n\n")
        logger.info("Reranking time: %.2f", time() - start)
        paper_metadata = filter_paper_metadata
        paper_metadata.update(get_paper_metadata(
            {snippet["corpus_id"] for snippet in reranked_candidates if
             snippet["corpus_id"] not in filter_paper_metadata}))
        agg_df = self.paper_finder.aggregate_into_dataframe(reranked_candidates, paper_metadata)
        self.update_task_state(
            f"Found {len(agg_df)} highly relevant papers after re-ranking and aggregating",
            step_estimated_time=1)
        logger.info("Reranking w. formatting time: %.2f", time() - start)
        return agg_df, paper_metadata

    @traceable(name="Generation: Extract relevant quotes from paper passages or filter")
    def step_select_quotes(self, query: str, scored_df: pd.DataFrame, cost_args: CostReportingArgs = None,
                           sys_prompt: str = SYSTEM_PROMPT_QUOTE_PER_PAPER) -> CostAwareLLMResult:
        logger.info("Running Step 1 - quote extraction")
        self.update_task_state("Extracting salient key statements from papers",
                               step_estimated_time=15)
        logger.info(
            f"{scored_df.shape[0]} papers with relevance_judgement >= {self.paper_finder.context_threshold} to start with.")
        start = time()
        cost_args = cost_args._replace(model=self.multi_step_pipeline.llm_model)._replace(
            description="Corpus QA Step 1: Quote extraction")
        per_paper_summaries = self.llm_caller.call_method(cost_args, self.multi_step_pipeline.step_select_quotes,
                                                          query=query, scored_df=scored_df,
                                                          sys_prompt=sys_prompt)
        api_corpus_ids = set(
            scored_df[scored_df.sentences.apply(lambda x: not x)].corpus_id.astype(str))
        ref_strs = {rs.split(" | ")[0][1:] for rs in per_paper_summaries.result}
        logger.info(f"Paper abstracts used from s2 api: {api_corpus_ids.intersection(ref_strs)}")

        logger.info(
            f"Step 1 done - {len(per_paper_summaries.result)} papers with quotes extracted, cost: {per_paper_summaries.tot_cost}, "
            f"time: {time() - start:.2f}")
        return per_paper_summaries
    
    @traceable(name="Generation: Generate the entire final response")
    def step_generate_entire_answer(self, query: str, plan_query: list[str], plan_sections: list[str], plan_generation: list[str], all_sentences: list, cost_args: CostReportingArgs = None, sys_prompt: str = SQA_PROMPT, args: dict = None
                        ) -> CostAwareLLMResult:
        logger.info("Running Generation Step: Generating the entire final response")
        self.update_task_state("Generating the answer based on the extracted quotes", step_estimated_time=30)
        if args.prompt_extraction == "yes":
            response_json = self.multi_step_pipeline.step_generate_entire_answer(query=query, all_sentences=all_sentences, plan_query=plan_query, plan_sections=plan_sections, plan_generation=plan_generation, sys_prompt=sys_prompt, args=args)
        else:
            start = time()
            cost_args = cost_args._replace(model=self.multi_step_pipeline.llm_model)._replace(
                description="Corpus QA Final Step: Generating the entire final response")
            response_json = self.llm_caller.call_method(cost_args, self.multi_step_pipeline.step_generate_entire_answer,
                                                    query=query, all_sentences=all_sentences, plan_query=plan_query, plan_sections=plan_sections, plan_generation=plan_generation,
                                                    sys_prompt=sys_prompt, args=args)
            
            logger.info(f"Final Step done, cost: {response_json.tot_cost}, time: {time() - start:.2f}")
        return response_json

    @traceable(name="Generation: Cluster quotes to generate an organization plan")
    def step_clustering(self, query: str, per_paper_summaries: Dict[str, str], cost_args: CostReportingArgs = None,
                        sys_prompt: str = SYSTEM_PROMPT_QUOTE_CLUSTER) -> CostAwareLLMResult:
        logger.info("Running Step 2: Clustering the extracted quotes into meaningful dimensions")
        self.update_task_state("Synthesizing an answer outline based on extracted quotes", step_estimated_time=15)
        start = time()
        cost_args = cost_args._replace(model=self.multi_step_pipeline.llm_model)._replace(
            description="Corpus QA Step 2: Clustering quotes into dimensions")
        cluster_json = self.llm_caller.call_method(cost_args, self.multi_step_pipeline.step_clustering,
                                                   query=query, per_paper_summaries=per_paper_summaries,
                                                   sys_prompt=sys_prompt)
        logger.info(f"Step 2 done - {cluster_json.result}, cost: {cluster_json.tot_cost}, time: {time() - start:.2f}")
        return cluster_json

    @traceable(name="Generation: Generate an iterative summary")
    def step_gen_iterative_summary(self, query: str, per_paper_summaries: Dict[str, str],
                                   plan_json: Dict[str, Any], cost_args: CostReportingArgs = None,
                                   sys_prompt: str = PROMPT_ASSEMBLE_SUMMARY) -> Generator[
        str, None, CostAwareLLMResult]:
        logger.info("Running Step 3: Assemble the summary with the links (takes ~2 mins)")
        start = time()

        cost_args = cost_args._replace(model=self.multi_step_pipeline.llm_model)._replace(
            description="Corpus QA Step 3: Generating summarized answer")
        sec_generator = self.llm_caller.call_iter_method(cost_args, self.multi_step_pipeline.generate_iterative_summary,
                                                         query=query, per_paper_summaries_extd=per_paper_summaries,
                                                         plan=plan_json, sys_prompt=sys_prompt)
        try:
            while True:
                response = next(sec_generator)
                yield response.content
        except StopIteration as e:
            return_val = e.value
        if return_val:
            logger.info(f"Step 3 done, cost: {return_val.tot_cost}, time: {time() - start:.2f}")
        return return_val

    @staticmethod
    def passage_to_quotes_metadata(retrieval_df: pd.DataFrame, per_paper_summaries: Dict[str, str],
                                   plan_json: Dict[str, List[int]]) -> Dict[str, List[Dict[str, Any]]]:
        """
        Map the quotes extracted in step 1 `per_paper_summaries` to their actual full length versions
        in retrieval_df and make a map of quote ref string --> [inline citations].

        i) First parse the plan json to get the required paper indices to be sent for the final generation in step 3.
        ii) For those papers, find the quotes from per_paper_summaries and passages from retrieval_df.
        iii) For each quote, first check if the paper metadata from retrieval_df consists of passages, if not, then the quotes are taken from
        abstracts of keyword results.
        iii) Else, try to match the paper quotes as substrings to the corresponding paper passages to get the inline citations along with
        offsets.
        iv) First try matching the raw string (high precision), if unsuccessful, try matching only the alphabet characters (high recall).
        v) Once a match is found, use its offsets in the passage and iterate over the sentence offsets/inline citations to find any that occur within the snippet.
        vi) In case of a raw string match, replace any citation mentions (if possible), with the paper id of the corresponding inline citation to be linked later.
        """
        # get all the ref strings for the clutering plan generated in step 2
        ref_str_list = [k for k in per_paper_summaries]
        # paper identifiers for the selected quotes in the plan obtained from their corresponding index
        req_ref_strs = {ref_str_list[item] for sublist in plan_json.values() for item in sublist if
                        item < len(ref_str_list)}
        quotes_metadata = dict()
        if req_ref_strs:
            # filter the quotes according to the plan
            reqd_paper_summaries = {k: v for k, v in per_paper_summaries.items() if k in req_ref_strs}
            # filter the dataframe according to the plan
            reqd_ref_df = retrieval_df[retrieval_df["reference_string"].apply(lambda x: x in req_ref_strs)].copy()
            # remove all special characters from the passages in the dataframe for approximate match
            reqd_ref_df["sentence_alpha"] = reqd_ref_df["sentences"].apply(
                lambda x: [re.sub(r'[^a-zA-Z]', '', sentence["text"]).lower() for sentence in x])
            # iterate over the reqd_ref_df and get the snippets for each row from reqd_paper_summaries
            for row_idx, row in reqd_ref_df.iterrows():
                ref_str, sentences, sent_alpha = row["reference_string"], row["sentences"], row["sentence_alpha"]
                mapped_quotes = []

                curr_reqd_quotes = reqd_paper_summaries[ref_str].split("...")
                curr_reqd_quotes_reg = [re.sub(r'[^a-zA-Z]', '', quote).lower() for quote in curr_reqd_quotes]
                for idx, (quote, quote_reg) in enumerate(zip(curr_reqd_quotes, curr_reqd_quotes_reg)):
                    new_quote = quote.strip()
                    curr_quote_map = {"quote": new_quote, "section_title": "abstract",
                                      "pdf_hash": "", } if not sentences else dict()

                    shift = 0  # keep track of changes to the quote offsets when the inline citations are modified
                    for sidx, sentence in enumerate(sentences):
                        # can lookup exact string now since we prompt the llm to include the citations in the quotes
                        lookup_idx = sentence["text"].lower().find(quote.lower().strip())
                        raw_match = lookup_idx >= 0
                        if not raw_match:
                            lookup_idx = sent_alpha[sidx].find(quote_reg)
                        if lookup_idx >= 0:
                            lookup_end = lookup_idx + len(quote)
                            curr_quote_map["section_title"] = sentence["section_title"]
                            curr_quote_map["pdf_hash"] = sentence["pdf_hash"]
                            curr_quote_map["start"], curr_quote_map["end"] = lookup_idx, lookup_end
                            curr_quote_map["sentence_offsets"], curr_quote_map["ref_mentions"] = [], []
                            if sentence.get("sentence_offsets"):
                                for sidx, soff in enumerate(sentence["sentence_offsets"]):
                                    # check if the sentence offset is within the range of the quote
                                    # the sentence can be completely or partially inside the quote
                                    if (lookup_idx < soff["end"] <= lookup_end) or (
                                            lookup_idx <= soff["start"] < lookup_end)\
                                            or (soff["start"] <= lookup_idx and lookup_end <= soff["end"]):
                                        curr_quote_map["sentence_offsets"].append(soff)
                            if sentence.get("ref_mentions"):
                                for sref in sentence["ref_mentions"]:
                                    if sref.get("matchedPaperCorpusId") and lookup_idx <= sref.get(
                                            "start") and sref.get("end") <= lookup_end:
                                        curr_quote_map["ref_mentions"].append(sref["matchedPaperCorpusId"])
                                        if raw_match:
                                            new_start, new_end = sref["start"] - lookup_idx, sref["end"] - lookup_idx
                                            cite_str = f"({sref['matchedPaperCorpusId']})"
                                            new_quote = new_quote[:new_start + shift] + cite_str + new_quote[
                                                                                                   new_end + shift:]
                                            shift += (len(cite_str) - sref["end"] + sref["start"])
                                # curr_inline_citations.update(
                                #     [sref["matchedPaperCorpusId"] for sref in sentence["ref_mentions"] if
                                #      sref.get("start") >= lookup_idx and sref.get("end") <= lookup_end])
                            break
                    curr_quote_map["quote"] = new_quote
                    if "section_title" not in curr_quote_map:
                        curr_quote_map["pdf_hash"] = ""
                        for field in ["title", "abstract"]:
                            if row[field] and new_quote.lower() in row[field].lower():
                                curr_quote_map["section_title"] = field
                    mapped_quotes.append(curr_quote_map)
                quotes_metadata[ref_str] = mapped_quotes
                updated_quotes = "...".join([mq["quote"] for mq in mapped_quotes])
                # fix weird formatting
                updated_quotes = re.sub(CLOSE_BRACKET_PATTERN, r'[\1',
                                        updated_quotes)  # (Doe et al., 2024)10] --> (Doe et al., 2024)[10]
                updated_quotes = re.sub(OPEN_BRACKET_PATTERN, r'\1]',
                                        updated_quotes)  # [8,9,(Doe et al., 2024) --> [8,9](Doe et al., 2024)
                per_paper_summaries[ref_str] = updated_quotes

        return quotes_metadata

    def populate_citations_metadata(self, avl_paper_metadata: Dict[str, Dict[str, Any]],
                                    paper_inline_cites: Dict[str, List],
                                    per_paper_summaries: Dict[str, Any]) -> Dict[str, Dict[str, Any]]:
        """
        retrieve the metadata of the quote inline citations if not already present and update the quotes from string,
        to a dict of {"quote": quote, "inline_citations": {ref_str: abstract, ... }}.
        Also, link the citation mentions to modify them from (corpus_id) to (Doe et al., 2024)
        """
        corpus_id_ref_str_map = {ref_str[1:-1].split(" | ")[0]: ref_str for ref_str in per_paper_summaries}
        additional_citation_ids = {item for sublist in paper_inline_cites.values() for item in sublist if
                                   item not in avl_paper_metadata}
        if additional_citation_ids:
            logger.info(f"Fetching metadata for {len(additional_citation_ids)} additional inline citations")
            additional_metadata = get_paper_metadata(additional_citation_ids)
        else:
            additional_metadata = dict()
        per_paper_summaries = {k: {"quote": quote, "inline_citations": dict()} for k, quote in
                               per_paper_summaries.items()}
        for ref_str, cite_ids in paper_inline_cites.items():
            quote_cid = ref_str[1:-1].split(" | ")[0]
            # 2 sets of ref mentions, one where paper metadata is already available and the rest for which metadata was requested from s2 api
            curr_metadata = [avl_paper_metadata[cite_id] for cite_id in cite_ids if
                             cite_id in avl_paper_metadata]
            curr_metadata += [additional_metadata[cite_id] for cite_id in cite_ids if
                              cite_id in additional_metadata]
            for idx, mdata in enumerate(curr_metadata):
                mref_str = corpus_id_ref_str_map.get(mdata["corpusId"], f"[{mdata['corpusId']} | "
                                                                        f"{get_ref_author_str(mdata['authors'])} | "
                                                                        f"{make_int(mdata.get('year'))} "
                                                                        f"| Citations: {make_int(mdata['citationCount'])}]")
                mref_str = anyascii(mref_str)
                per_paper_summaries[ref_str]["quote"] = per_paper_summaries[ref_str]["quote"].replace(
                    f"({mdata['corpusId']})",
                    f"({get_ref_author_str(mdata['authors'])}, {make_int(mdata.get('year'))})")
                if mdata["corpusId"] in additional_metadata:
                    additional_metadata[mdata["corpusId"]]["relevance_judgement"] = max(
                        additional_metadata[mdata["corpusId"]].get("relevance_judgement", 0),
                        avl_paper_metadata[quote_cid]["relevance_judgement"])
                if mdata.get("abstract"):
                    per_paper_summaries[ref_str]["inline_citations"][mref_str] = mdata["abstract"]
            per_paper_summaries[ref_str]["quote"] = per_paper_summaries[ref_str]["quote"].replace("NULL, ", "")
        avl_paper_metadata.update(additional_metadata)
        return per_paper_summaries

    def extract_quote_citations(self, score_df: pd.DataFrame, per_paper_summaries: Dict[str, str],
                                plan_json: Dict[str, List[int]], paper_metadata: Dict[str, Any]) -> Tuple[
        Dict[str, Dict[str, Any]], Dict[str, List[Dict[str, Any]]]]:
        quotes_metadata = self.passage_to_quotes_metadata(score_df, per_paper_summaries, plan_json)
        per_paper_inline_cites = {
            ref_str: set(ref for q in qmeta if q.get("ref_mentions") for ref in q["ref_mentions"])
            for ref_str, qmeta in quotes_metadata.items()
        }
        per_paper_inline_cites = {k: sorted(v) for k, v in per_paper_inline_cites.items() if v}
        per_paper_summaries_extd = self.populate_citations_metadata(paper_metadata, per_paper_inline_cites,
                                                                    per_paper_summaries)
        for ref_str, quote_map in per_paper_summaries_extd.items():
            if quotes_metadata.get(ref_str):
                quote_parts = quote_map["quote"].split("...")
                for idx, qmap in enumerate(quotes_metadata[ref_str]):
                    qmap["quote"] = quote_parts[idx]
        return per_paper_summaries_extd, quotes_metadata

    @staticmethod
    def get_gen_sections_from_json(section: Dict[str, Any]) -> GeneratedSection:
        try:
            citations = [CitationSrc(**citation) for citation in section["citations"]]
            generated_section = GeneratedSection(title=section["title"],
                                                 tldr=section["tldr"],
                                                 text=section["text"],
                                                 citations=citations)
            return generated_section
        except Exception as e:
            logger.error(f"Error while converting json to TaskResult: {e}")
            raise e

    def postprocess_json_output(self, json_summary: List[Dict[str, Any]], **kwargs) -> None:
        pass

    def answer_query(self, query: str, response_type_generation: str, cached_snippets=None, inline_tags: bool = True, args: dict = None) -> Dict[str, Any]:
        task_id = str(uuid4())
        self.logs_config.task_id = task_id
        logger.info("New task")
        tool_request = ToolRequest(task_id=task_id, query=query, user_id="lib_user")
        try:
            task_result = self.run_qa_pipeline(tool_request, response_type_generation, cached_snippets, inline_tags, args)
        except Exception as e:
            logger.warning(f"Error while running task: {e}, invalidating llm cache and retrying")
            self.multi_step_pipeline.llm_kwargs["cache"] = {"no-cache": True}
            task_result = self.run_qa_pipeline(tool_request, response_type_generation, cached_snippets, inline_tags, args)
        # return task_result.model_dump()
        return task_result

    def gen_table_thread(self, user_id: str, query: str, dim: Dict[str, Any],
                         cit_ids: List[int], tlist: List[Any]) -> Thread:
        def call_table_generator(didx: int, payload: Dict[str, Any]):
            logger.info(
                "Received table generation request for topic: " + payload["section_title"]
            )
            table = self.table_generator.run_table_generation(
                thread_id=payload["task_id"],
                user_id=payload["user_id"],
                original_query=payload["query"],
                section_title=payload["section_title"],
                corpus_ids=payload["cit_ids"],
                column_model=payload["column_model"],
                value_model=payload["value_model"],
            )
            tlist[dim["idx"]] = table
            
        task_id = self.task_id if self.task_id else self.tool_request.task_id
        payload = {
            "task_id": task_id,
            "user_id": user_id,
            "query": query,
            "section_title": dim["name"],
            "cit_ids": cit_ids,
            "column_model": self.table_llm,
            "value_model": self.table_llm,
        }
        tthread = Thread(target=call_table_generator, args=(dim["idx"], payload,))
        tthread.start()
        return tthread

    def get_user_msg_id(self):
        return self.tool_request.user_id, self.task_id

    @traceable(run_type="tool", name="ai2_scholar_qa_trace")
    # TODO: change `response_type_generation` to an enum
    def run_qa_pipeline(self, req: ToolRequest, response_type_generation: str, cached_snippets=None, inline_tags=False, args: dict = None) -> Any:
        """
                This function takes a query and returns a response.
                Goes through the following steps:
                0) Decompose the query to get filters like year, venue, fos, citations, etc along with a re-written
                version of the query and a query suitable for keyword search.
                1) Query retrieval to get the relevant snippets from the index (n_retrieval)
                1.1) Query semantic scholar with the keyword search query to get the relevant papers.(n_keyword_srch)
                2) Re-rank the snippets based on the query with a cross encoder (n_rerank)
                3) Get exact relevant quotes from an LLM
                4) Generate outline and cluster the quotes from (3)
                4.1) The quotes cluster in the outline have inline citations associated with them. Map the quotes to
                their inline citations and include them with the quotes.
                5) Generate the summarized output using the quotes and outline in (3) and (4)

                :param req: A scientific query posed to scholar qa by a user, consists of the string query, task id and user id
                :param inline_tags: Whether to include inline <paper> tags in the output or not
                :return: A response to the query

        """
        self.tool_request = req
        self.update_task_state("Processing user query", task_estimated_time="~3 minutes", step_estimated_time=5)
        task_id = self.task_id if self.task_id else req.task_id
        user_id, msg_id = self.get_user_msg_id()
        msg_id = task_id if not msg_id else msg_id
        query = req.query
        logger.info(
            f"Received query: {query} from user_id: {user_id} with opt_in: {req.opt_in}"
        )
        event_trace = EventTrace(
            task_id,
            self.paper_finder.retriever.n_retrieval if hasattr(self.paper_finder.retriever, "n_retrieval") else 0,
            # noqa
            self.paper_finder.n_rerank,
            req,
            user_id=user_id
        )
        cost_args = CostReportingArgs(
            task_id=task_id,
            user_id=user_id,
            description="Step 0: Query decomposition",
            model=self.llm_model,
            msg_id=msg_id
        )

        assert response_type_generation in {'cache', 'normal', 'both'}
        iterators = ['cache', 'normal'] if response_type_generation == 'both' else [response_type_generation]

        intent = args.intent
        citations_format = args.citations_format
        complex_citations = args.complex_citations

        response_data = dict()
        for indic in iterators:

            # Paper finder step - retrieve relevant paper passages from semantic scholar index and api
            if indic == 'cache':
                if citations_format == "candidates":
                    cached_snippets = cached_snippets["candidates"]
                elif citations_format == "quotes":
                    # cached_snippets = cached_snippets["quotes"]["quotes"][:self.paper_finder.n_rerank]
                    if args.rerank == "intent":
                        # intent aware re-ranking
                        cached_snippets = cached_snippets["quotes"]["intent_quotes"][:self.paper_finder.n_rerank]
                    else:
                        cached_snippets = cached_snippets["quotes"]["quotes"][:self.paper_finder.n_rerank]
                    
                retrieved_candidates = cached_snippets[:self.paper_finder.n_rerank]
                reranked_df = pd.DataFrame(retrieved_candidates)
            else:
                llm_processed_query = self.preprocess_query(query, query_requirements=[], cost_args=cost_args)
                event_trace.trace_decomposition_event(llm_processed_query)

                snippet_srch_res, s2_srch_res = self.find_relevant_papers(llm_processed_query.result)
                retrieved_candidates = snippet_srch_res + s2_srch_res
            
                if not retrieved_candidates:
                    raise Exception(
                        f"There is no relevant information in the retrieved snippets for query: {query}.")
                event_trace.trace_retrieval_event(retrieved_candidates)

                # Rerank the retrieved candidates based on the query with a cross encoder
                s2_srch_metadata = [{k: v for k, v in paper.items() if
                                    k == "corpus_id" or k in NUMERIC_META_FIELDS or k in CATEGORICAL_META_FIELDS} for paper in
                                    s2_srch_res] #s2_srch_res
                
                reranked_df, paper_metadata = self.rerank_and_aggregate(query, retrieved_candidates,
                                                                        {str(paper["corpus_id"]): paper for paper in
                                                                        s2_srch_metadata})

            if reranked_df.empty:
                raise Exception(
                    "No relevant papers found for the query post reranking, skipping quote extraction.")
            event_trace.trace_rerank_event(reranked_df.to_dict(orient="records"))

            # TODO: clean up parsing
            all_sentences = []
            references = []
            citation_ctr = 1

            if citations_format == "candidates":
                for _, row in reranked_df.iterrows():
                    meta_data = {
                        'citation_id': citation_ctr,
                        'title': row['title'],
                        'year': row['year'],
                        'authors': row['authors']
                    }

                    if citations_format in ["quotes", "candidates"]:
                        meta_data["key"] = row["reference_string"] # [213175506 | Xiang et al. | 2020 | Citations: 429]

                    if len(row['sentences']) == 0:
                        continue
                    for sentence in row['sentences']:
                        all_sentences.append(meta_data | {'text': sentence['text']})
                    citation_ctr += 1

                    if len(meta_data["authors"]) <= 0:
                        meta_data["authors"] = "anoymous"
                    else:
                        references.append(f'{meta_data["title"]} ({meta_data["authors"][0]["name"].split()[-1]} et. al., {meta_data["year"]})')
            elif citations_format == "quotes":
                all_sentences = cached_snippets

            def hyperlink_citations(html: str) -> str:
                def replacer(match):
                    # Grab numbers from inside brackets, split by comma
                    numbers = [num.strip() for num in match.group(1).split(',')]
                    # Create a list of hyperlinks
                    links = [f'<a href="#ref-{num}">{num}</a>' for num in numbers]
                    return f"[{', '.join(links)}]"

                # Regex to match [12] or [12, 13, 14]
                return re.sub(r"\[(\d+(?:,\s*\d+)*)\]", replacer, html)
            
            intent_prompt_map = {
                "html": MERGED_SCHOLARQA_PROMPT,
                "html_cit": MERGED_SCHOLARQA_PROMPT_CIT,
                "html_pit": MERGED_SCHOLARQA_PROMPT_PIT,
                "html_pcit": MERGED_SCHOLARQA_PROMPT_PCIT,
                "default": SQA_PROMPT_V1,
                "cit": SQA_PROMPT_CIT,
                "pit": SQA_PROMPT_PIT,
                "pcit": SQA_PROMPT_PCIT,
            }

            if not complex_citations:
                intent_prompt_map["default"] = SQA_PROMPT_SIMPLE
                intent_prompt_map["cit"] = SQA_PROMPT_CIT_SIMPLE
                intent_prompt_map["pit"] = SQA_PROMPT_PIT_SIMPLE
                intent_prompt_map["pcit"] = SQA_PROMPT_PCIT_SIMPLE
                intent_prompt_map["gdefault"] = GEMINI_PROMPT_SIMPLE
                intent_prompt_map["gcit"] = GEMINI_PROMPT_CIT_SIMPLE
                intent_prompt_map["gpit"] = GEMINI_PROMPT_PIT_SIMPLE
                intent_prompt_map["gpcit"] = GEMINI_PROMPT_PCIT_SIMPLE

            response_personalized = self.step_generate_entire_answer(query=query, all_sentences=all_sentences,
                                                                            plan_query=[],
                                                                            plan_sections=[],
                                                                            plan_generation=[], cost_args=cost_args,
                                                                            sys_prompt=intent_prompt_map[intent], args=args) #
            
            if args.prompt_extraction == "yes":
                response_data = response_personalized
                json_response, clean_json_response = None, None

            else:
                response_data[indic] = response_personalized.result.content

                if intent in ["html_pit", "html_cit", "html", "html_pcit"]:
                    json_response, clean_json_response = parse_html_response_to_json(response_data[indic], query, all_sentences)

                elif intent in ["default", "cit", "pit", "pcit", "gdefault","gcit","gpit","gpcit"]:
                    # print(intent_prompt_map[intent])
                    json_response, clean_json_response = parse_text_response_to_json(response_data[indic], query, all_sentences, args=args)

                else:
                    print(f"Invalid intent type: {intent}")

        return response_data, json_response, clean_json_response

        # Deprecated: for html output with MERGED_SCHOLARQA_PROMPT
        #     newline = "\n"
        #     reference_strs = [f'<li id="ref-{i+1}">{ref}</li>' for i, ref in enumerate(references)]

        #     response_personalized = f'<b>Query:</b> {query}' + hyperlink_citations(response_personalized.result.content.replace('[Citation ', '[').replace(', Citation ', ', ')) + f'\n\n<h3>References</h3>\n<ol>{newline.join(reference_strs)}</ol>'

        #     highlight_str = '''.highlight-buttercream { background-color: #ffe066; padding: 2px 4px; border-radius: 4px; } .highlight-apricot { background-color: #ff9966; padding: 2px 4px; border-radius: 4px; } .highlight-mistgreen { background-color: #6fdcbf; padding: 2px 4px; border-radius: 4px; } .highlight-lavender { background-color: #d3a4f9; padding: 2px 4px; border-radius: 4px; } .highlight-powderblue { background-color: #9ecbfa; padding: 2px 4px; border-radius: 4px; }'''

        #     head_str = '''<head>    <style>''' + highlight_str + '''      body {        font-family: "Segoe UI", "Helvetica Neue", sans-serif;        background: #ffffff;        color: #06262d;        margin: 40px auto;        max-width: 70%;        line-height: 1.65;        font-size: 16px;      }        h2, h3 {        border-bottom: 2px solid #e0e0e0;        padding-bottom: 6px;        margin-top: 40px;        color: #06262d;      }        ul {        background: #f5eee6;        border-left: 4px solid #34b88e;        padding: 10px 20px;        margin-bottom: 20px;        list-style-type: none;      }        li::marker {        color: #ed5298;      }        b {        color: #ed5298;      }        p {        margin-bottom: 20px;      }        sub {        vertical-align: sub;        font-size: smaller;      }        ol {        font-size: 0.95em;        padding-left: 20px;      }        ol li {        margin-bottom: 6px;      }        a {        color: #2980b9;        text-decoration: none;      }        a:hover {        text-decoration: underline;      }    </style>  </head>'''
        #     response_data[indic] = head_str + response_personalized

        # return response_data, parse_response_to_json(response_data[indic], query, all_sentences)

        # Step 1 - quote extraction
        per_paper_summaries = self.step_select_quotes(query, reranked_df, cost_args)
        if not per_paper_summaries.result:
            raise Exception(
                "No relevant quotes extracted for the query, can't proceed further.")
        event_trace.trace_quote_event(per_paper_summaries)

        # # step 2: outline planning and clustering
        # cluster_json = self.step_clustering(query, per_paper_summaries.result, cost_args)
        # # Changing to expected format in the summary generation prompt
        # plan_json = {f'{dim["name"]} ({dim["format"]})': dim["quotes"] for dim in cluster_json.result["dimensions"]}
        # if not any([len(d) for d in plan_json.values()]):
        #     raise Exception("The planning step failed to cluster the relevant documents.")
        # event_trace.trace_clustering_event(cluster_json, plan_json)

        # # step 2.1: extend the clustered snippets with their inline citations
        # per_paper_summaries_extd, quotes_metadata = self.extract_quote_citations(reranked_df,
        #                                                                          per_paper_summaries.result,
        #                                                                          plan_json, paper_metadata)
        # event_trace.trace_inline_citation_following_event(per_paper_summaries_extd, quotes_metadata)

        # # step 3: generating output as per the outline
        # section_titles = [dim["name"] for dim in cluster_json.result["dimensions"]]
        # gen_sections_iter = self.step_gen_iterative_summary(query, per_paper_summaries_extd,
        #                                                     plan_json, cost_args)

        # json_summary, generated_sections, table_threads = [], [], []
        # tables = [None for _ in cluster_json.result["dimensions"]]
        # citation_ids = dict()

        # task_estimated_time = 30 + 15 * len(plan_json)
        # task_estimated_time = max((task_estimated_time + task_estimated_time % 60) // 60, 1)
        # outline = '\n    - ' + '\n    - '.join(section_titles)
        # self.update_task_state(f"Start generating each section in the answer outline: {outline}",
        #                        task_estimated_time=f"~{task_estimated_time} minutes" if task_estimated_time > 1 else "~1 minute",
        #                        step_estimated_time=15)

        # try:
        #     gen_iter = gen_sections_iter
        #     idx = 0
        #     while True:
        #         if idx < len(plan_json):
        #             self.update_task_state(
        #                 f"Iteratively generating section: {(idx + 1)} of {len(plan_json)} - {section_titles[idx]}",
        #                 curr_response=generated_sections, step_estimated_time=15)
        #         section_text = next(gen_iter)
        #         section_json = \
        #             get_json_summary(self.multi_step_pipeline.llm_model, [section_text], per_paper_summaries_extd,
        #                              paper_metadata,
        #                              citation_ids, inline_tags)[0]
        #         section_json["format"] = cluster_json.result["dimensions"][idx]["format"]

        #         json_summary.append(section_json)
        #         self.postprocess_json_output(json_summary, quotes_meta=quotes_metadata)
        #         if section_json["format"] == "list" and section_json["citations"] and self.run_table_generation:
        #             cluster_json.result["dimensions"][idx]["idx"] = idx
        #             cit_ids = [int(c["paper"]["corpus_id"]) for c in section_json["citations"]]
        #             tthread = self.gen_table_thread(user_id, query, cluster_json.result["dimensions"][idx], cit_ids,
        #                                             tables)
        #             if tthread:
        #                 table_threads.append(tthread)
        #         gen_sec = self.get_gen_sections_from_json(section_json)
        #         generated_sections.append(gen_sec)
        #         idx += 1
        # except StopIteration as e:
        #     all_sections = e.value

        # self.update_task_state(f"Generating comparison tables", curr_response=generated_sections,
        #                        step_estimated_time=20)

        # start = time()
        # for tthread in table_threads:
        #     tthread.join()
        # logger.info(f"Adhoc Table generation wait time: {time() - start:.2f}")

        # for sidx in range(len(json_summary)):
        #     json_summary[sidx]["table"] = tables[sidx].to_dict() if tables[sidx] else None
        #     generated_sections[sidx].table = tables[sidx] if tables[sidx] else None
        # self.postprocess_json_output(json_summary, quotes_meta=quotes_metadata)
        # event_trace.trace_summary_event(json_summary, all_sections)
        # event_trace.persist_trace(self.logs_config)
        # return TaskResult(sections=generated_sections, cost=event_trace.total_cost)
