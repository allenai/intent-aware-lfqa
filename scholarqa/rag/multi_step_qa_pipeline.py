import json
import logging
import re
from enum import Enum
from typing import Tuple, Dict, List, Any, Generator

import pandas as pd
from pydantic import BaseModel, Field

from scholarqa.llms.constants import GPT_4o, GEMINI_25_PRO, CLAUDE_37_SONNET, GPT_4o_MINI, GEMINI_20_FLASH, GEMINI_15_PRO, CLAUDE_35_SONNET
from scholarqa.llms.litellm_helper import batch_llm_completion, llm_completion
from scholarqa.llms.prompts import USER_PROMPT_PAPER_LIST_FORMAT, USER_PROMPT_QUOTE_LIST_FORMAT, \
    PROMPT_ASSEMBLE_NO_QUOTES_SUMMARY, MERGED_SCHOLARQA_PROMPT, PERSONALIZATION_INSTR_SECTIONS, PERSONALIZATION_INSTR_GENERATION, PERSONALIZATION_INSTR_QUERY, PERSONALIZATION_INSTR_GENERAL, NONPERSONALIZATION_INSTR_GENERAL, \
    SQA_PROMPT, SQA_PROMPT_CIT, SQA_PROMPT_PIT, SQA_PROMPT_PCIT, MERGED_SCHOLARQA_PROMPT_CIT, MERGED_SCHOLARQA_PROMPT_PIT, MERGED_SCHOLARQA_PROMPT_PCIT
from scholarqa.utils import CompletionResult
from litellm import token_counter

logger = logging.getLogger(__name__)


class DimFormat(str, Enum): 
    SYNTHESIS = "synthesis"
    LIST = "list"


class Dimension(BaseModel):
    name: str = Field(default=None, description=(
        "The name of the dimension"
    ))
    format: DimFormat = Field(default=None, description=(
        "The generation format of the dimension - can be either list of synthesis"
    ))
    quotes: List[int] = Field(default=None, description=(
        "A list of indices of paper quotes in the dimension, can be empty if no relevant quotes are found"
    ))


class ClusterPlan(BaseModel):
    cot: str = Field(default=None, description=(
        "The justification for every dimension name and its format"
    ))
    dimensions: List[Dimension] = Field(default=None, description=(
        "The list of dimensions along with the associated quote indices as per the cot plan"
    ))


class MultiStepQAPipeline:
    def __init__(self, llm_model: str, fallback_llm: str = GPT_4o, batch_workers: int = 20,
                 **llm_kwargs):
        self.llm_model = llm_model
        self.fallback_llm = fallback_llm
        self.batch_workers = batch_workers
        self.llm_kwargs = {"max_tokens": 4096*4}
        if llm_kwargs:
            self.llm_kwargs.update(llm_kwargs)

    def step_generate_entire_answer(self, query: str, all_sentences: list, plan_query: list[str], plan_sections: list[str], plan_generation: list[str],
                        sys_prompt: str, args: dict = None) -> Any:
        
        def format_requirements(requirements: list[str]):
            return '\n'.join([f'<requirement {idx+1}>\n{req}\n</requirement {idx+1}>'  for idx, req in enumerate(requirements)])

        def make_prompt(query: str, all_sentences: list, prompt_template: str, n_quotes: int = args.n_rerank, use_inline_citations: bool = args.use_inline_citations) -> str:
            # paper_paper_quotes_dict is a dictionary with keys being the paper titles and values being the quotes
            # need to make a single string with all of the quotes
            quotes = ""
            # print("Number of quotes:", len(all_sentences))
            if args.citations_format == "quotes":
                quote_dict = {}
                for quote in all_sentences[:n_quotes]:
                    if args.rerank == "intent":
                        # rr, rrb
                        # quote_dict[quote['key']] = quote['snippets'].replace("\n", " ")

                        # rre
                        rationale = quote['rationale'].replace('\n','')
                        snippet = quote['snippets'].replace('\n','')

                        if len(quote["intent"]) > 0:
                            quote_dict[quote['key']] = f"Potential Usage: [{quote['intent']}]: {rationale};\n Snippet: {snippet}"
                        else:
                            quote_dict[quote['key']] = f"Potential Usage: [Unknown];\n Snippet: {snippet}"

                    else:
                        quote_dict[quote['key']] = quote['snippets'].replace("\n", " ")

                    if quote['inline_citations'] and use_inline_citations:
                        for inline_quote in quote['inline_citations']:
                            quote_dict[inline_quote] = quote['inline_citations'][inline_quote]

                if args.complex_citations:
                    quotes += "\n\n".join([str(k) + ": " + v.replace("\n", " ") for k, v in quote_dict.items()])
                else:
                    quote_count = 1
                    if args.rerank == "intent":
                        # rank all_sentences[:n_quotes] based on the "relevance_score" field
                        sorted_sentences = sorted(all_sentences[:n_quotes], key=lambda x: float(x["relevance_score"]), reverse=True)

                        for quote in sorted_sentences:
                                quotes += f"[Citation {quote_count}]" + ": " + quote_dict[quote["key"]].replace('\n', ' ') + "\n\n"
                                quote_count += 1

                                if quote['inline_citations'] and use_inline_citations:
                                    for inline_quote in quote['inline_citations']:
                                        quotes += f"[Citation {quote_count}]" + ": " + quote_dict[inline_quote].replace('\n', ' ') + "\n\n"
                                        quote_count += 1

                    else:
                        for k, v in quote_dict.items():
                        # SyntaxError: f-string expression part cannot include a backslash
                            quotes += f"[Citation {quote_count}]" + ": " + v.replace('\n', ' ') + "\n\n"
                            quote_count += 1
                # quotes += "\n\n".join([str(q["key"]) + ": " + json.dumps({"quote": q['snippets'], "inline citations": q['inline_citations']}) for q in all_sentences])
            else:
                for item in all_sentences:
                    # there are multiple quotes per paper
                    if args.complex_citations:
                        # [213175506 | Xiang et al. | 2020 | Citations: 429]
                        if args.citations_format == "candidates":
                            quotes += f"{item['key']}\t{item['text']}" + "\n"
                    else:
                        # [Citation 1]
                        quotes += f"[Citation {item['citation_id']}]\t{item['text']}" + "\n"


            prompt = prompt_template.format(query=query, section_references=quotes)
            if args.rerank == "intent":
                prompt = prompt.replace("The value consists of the text of the section,", "The value consists of (1) the potential usage of the citation and the rationale; (2) the text of the section,")

            # if plan_query:
            #     prompt += PERSONALIZATION_INSTR_QUERY.format(query=query, plan=format_requirements(plan_query))
            # if plan_sections:
            #     prompt += PERSONALIZATION_INSTR_SECTIONS.format(query=query, plan=format_requirements(plan_sections))
            # if plan_generation:
            #     prompt += PERSONALIZATION_INSTR_GENERATION.format(query=query, plan=format_requirements(plan_generation))
            # if plan_query or plan_sections or plan_generation:
            #     prompt += PERSONALIZATION_INSTR_GENERAL
            # else:
            #     prompt += NONPERSONALIZATION_INSTR_GENERAL

            return prompt

        user_prompt = make_prompt(query, all_sentences, sys_prompt)
        token_count = token_counter(model=self.llm_model, text=user_prompt)

        # nested ifs to clip the token count
        
        if token_count > args.max_prompt_tokens:
            print("token count clipped")
            user_prompt = make_prompt(query, all_sentences, sys_prompt, n_quotes = args.n_rerank, use_inline_citations = False)
            token_count = token_counter(model=self.llm_model, text=user_prompt)
            if token_count > args.max_prompt_tokens:
                print("token count clipped again")
                user_prompt = make_prompt(query, all_sentences, sys_prompt, n_quotes = 25)
                if token_count > args.max_prompt_tokens:
                    user_prompt = make_prompt(query, all_sentences, sys_prompt, n_quotes = 25, use_inline_citations = False)

            # token_count = token_counter(model=self.llm_model, text=user_prompt)

            # if token_count > 25000:
            #     print("token count clipped again")
            #     user_prompt = make_prompt(query, all_sentences, sys_prompt, n_quotes = 5)
            #     token_count = token_counter(model=self.llm_model, text=user_prompt)
            #     if token_count > 25000:
            #         print("token count clipped again")
            #         user_prompt = make_prompt(query, all_sentences, sys_prompt, n_quotes = 3)
        # print(user_prompt)

        try:
            #params for reasoning mode: max_completion_tokens=4096, max_tokens=4096+1024, reasoning_effort="low"
            if "openai/o3" in self.llm_model:
                self.llm_kwargs["reasoning_effort"] = "high"
                # self.llm_kwargs["max_completion_tokens"] = 4096
                # self.llm_kwargs["max_tokens"] = 4096+1024
            if args.prompt_extraction == "yes":
                response = user_prompt
            else:   
                response = llm_completion(user_prompt=user_prompt,
                                        system_prompt=None, fallback=self.fallback_llm, model=self.llm_model,
                                        **self.llm_kwargs,                                       #response_format= ClusterPlan,
                                        )
            return response

        except Exception as e:
            
            logger.warning(f"Error while generating final response with {self.llm_model}: {e}")
            raise e

    def step_select_quotes(self, query: str, scored_df: pd.DataFrame, sys_prompt: str) -> Tuple[
        Dict[str, str], List[CompletionResult]]:

        logger.info(
            f"Querying {self.llm_model} to extract quotes from these papers with {self.batch_workers} parallel workers")
        tup_items = {k: v for k, v in
                     zip(scored_df["reference_string"], scored_df["relevance_judgment_input_expanded"])}
        messages = [USER_PROMPT_PAPER_LIST_FORMAT.format(query, v) for k, v in tup_items.items()]
        completion_results = batch_llm_completion(self.llm_model, messages=messages, system_prompt=sys_prompt,
                                                  max_workers=self.batch_workers, fallback=self.fallback_llm,
                                                  **self.llm_kwargs)
        quotes = [
            cr.content if cr.content != "None" and not cr.content.startswith("None\n") and not cr.content.startswith(
                "None ")
            else "" for cr in completion_results]
        per_paper_summaries = {t[0]: quote for t, quote in zip(tup_items.items(), quotes) if len(quote) > 10}
        per_paper_summaries = dict(sorted(per_paper_summaries.items(), key=lambda x: x[0]))
        return per_paper_summaries, completion_results

    def step_clustering(self, query: str, per_paper_summaries: Dict[str, str],
                        sys_prompt: str) -> Tuple[Dict[str, Any], CompletionResult]:
        def make_prompt(query: str, paper_paper_quotes_dict: Dict[str, str]) -> str:
            # paper_paper_quotes_dict is a dictionary with keys being the paper titles and values being the quotes
            # need to make a single string with all of the quotes
            quotes = ""
            for idx, (paper, quotes_str) in enumerate(paper_paper_quotes_dict.items()):
                # there are multiple quotes per paper
                quotes_str = quotes_str.replace("\n", "")
                quotes += f"[{idx}]\t{quotes_str}" + "\n"
            prompt = USER_PROMPT_QUOTE_LIST_FORMAT.format(query, quotes)
            return prompt

        user_prompt = make_prompt(query, per_paper_summaries)
        try:
            #params for reasoning mode: max_completion_tokens=4096, max_tokens=4096+1024, reasoning_effort="low"
            response = llm_completion(user_prompt=user_prompt,
                                      system_prompt=sys_prompt, fallback=self.fallback_llm, model=self.llm_model,
                                      response_format= ClusterPlan, **self.llm_kwargs
                                      )
            return json.loads(response.content), response
        except Exception as e:
            logger.warning(f"Error while clustering with {self.llm_model}: {e}")
            raise e

    def generate_iterative_summary(self, query: str, per_paper_summaries_extd: Dict[str, Dict[str, Any]],
                                   plan: Dict[str, Any],
                                   sys_prompt: str) -> Generator[CompletionResult, None, None]:
        # first, we need to make a map from the index to the quotes because the llm is using index only

        # now fill in the prompt
        per_paper_summaries_tuples = [(ref_string, response) for ref_string, response in
                                      per_paper_summaries_extd.items()]
        # only use the section headings from the plan, discard the quote indices
        plan_str = "\n".join([k for k in plan])
        existing_sections = []
        i = 0
        for section_name, inds in plan.items():
            # inds are a string like this: "[1, 2, 3]"
            # get the quotes for each index
            quotes = ""
            for ind in inds:
                if ind < len(per_paper_summaries_tuples):
                    quotes += (
                            per_paper_summaries_tuples[ind][0] + ": " + str(per_paper_summaries_tuples[ind][
                                                                                1]) + "\n"
                    )
                else:
                    logger.warning(f"index {ind} out of bounds")
            # existing sections should have their summaries removed because they are confusing.
            # remove anything in []
            already_written = "\n\n".join(existing_sections)
            already_written = re.sub(r"\[.*?\]", "", already_written)
            fill_in_prompt_args = {
                "query": query,
                "plan": plan_str,
                "already_written": already_written,
                "section_name": section_name}
            if quotes:
                fill_in_prompt_args["section_references"] = quotes
                filled_in_prompt = sys_prompt.format(**fill_in_prompt_args)
            else:
                logger.warning(f"No quotes for section {section_name}")
                filled_in_prompt = PROMPT_ASSEMBLE_NO_QUOTES_SUMMARY.format(**fill_in_prompt_args)

            response = llm_completion(user_prompt=filled_in_prompt, model=self.llm_model, fallback=self.fallback_llm,
                                      **self.llm_kwargs)
            existing_sections.append(response.content)
            yield response
