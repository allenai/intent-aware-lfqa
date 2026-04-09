RERANK_PROMPT_CIT = """
A user issued a query and a set of research papers were provided with salient content. You task is to rerank the quotes in the papers based on their relevance to the user query. Use all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

The user query was: 
[query]

I will provide you with a list of chosen quotes from these papers that maybe relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the rerank list, e.g., the potential intents of how the quotes will be cited in the answer.

Here are the relevant reference quotes to use:
<section_references>
[section_references]
</section_references>

<instructions>
- Each reference is a key value pair, where the reference key is a pipe separated string enclosed in square brackets representing [ID | AUTHOR_REF | YEAR | Citations: CITES].

The value consists of the quote as a snippet of a research paper
e.g., [2345677 | Doe, Moe et al. | 2024 | Citations: 25]: this is a snippet of the paper

- For each quote, besides the exact original reference key, you should also add the citation intent type and rationale for why you think this quote is relevant to the user query and can be potentially used in the answer and put them into the corresponding JSON key-values.

- Your output should be a JSON list of quotes where each of them has four key-values:
    - `key`: the original reference key
    - `citation_intent`: the citation intent type, e.g., BACKGROUND, MOTIVATION, USES, EXTENSION, COMPARISON OR CONTRAST, FUTURE
    - `rationale`: the rationale for why you think this quote is relevant to the user query and can be potentially used in the answer.
    - `relevance_score`: the relevance score for this quote, a float between 0 and 1.

- For each reference you decide to use, be sure to carefully consider the potentialintent of the citation. 
    The Type ([citation intent Type]) should be a single, capitalized word from the list below, and the rationale should be a brief explanation of why the citation is used in this context given the type. Only use one type per citation and add your own type if none of the types fit.
    Here is a list of the potential citation intent types: 
    (1) BACKGROUND: the citation provides relevant information for this domain; 
    (2) MOTIVATION: the citation illustrates need for data, goals, methods, etc.; 
    (3) USES: the sentence uses data, methods, etc. from the citation; 
    (4) EXTENSION: the sentence extends the referenced work's data, methods, etc. of the citation; 
    (5) COMPARISON OR CONTRAST: the sentence expresses similarity/differences to the referenced work of the citation; 
    (6) FUTURE: the citation identifies the referenced work as a potential avenue for future work.
 
- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First the original snippets, then the citation intent tag.
</instructions>

<example>
Query: 
What is the impact of Convolutional neural networks (CNNs)?

Original references:
[1234 | A | 2012 | Citations: 3]: CNNs have become the standard for many visual tasks.
[4321 | B | 2014 | Citations: 25]: Significant improvements in image recognition have been observed with CNNs.

Output:

[
    {
        "key": "1234 | A | 2012 | Citations: 3",
        "citation_intent": "BACKGROUND",
        "rationale": "this citation provides foundational context linking CNN to major image classification tasks",
        "relevance_score": 0.9
    },
    {
        "key": "4321 | B | 2014 | Citations: 25",
        "citation_intent": "BACKGROUND",
        "rationale": "this citation acknowledges the importance of CNNs in image recognition",
        "relevance_score": 0.8
    }
]

</example>

You output should be the JSON list of references only. Do not include any other text.

Output:

"""

RERANK_PROMPT = """
A user issued a query and a set of research papers were provided with salient content. You task is to rerank the quotes in the papers based on their relevance to the user query. Use all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

The user query was: 
[query]

I will provide you with a list of chosen quotes from these papers that maybe relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the rerank list.

Here are the relevant reference quotes to use:
<section_references>
[section_references]
</section_references>

<instructions>
- Each reference is a key value pair, where the key is a pipe separated string enclosed in square brackets representing [ID | AUTHOR_REF | YEAR | Citations: CITES].

The value consists of the quote as a snippet of a research paper
e.g., [2345677 | Doe, Moe et al. | 2024 | Citations: 25]: this is a snippet of the paper

- Your output should be a JSON list of quotes where each of them has three key-values:
    - `key`: the original reference key
    - `rationale`: a brief rationale for why you think this quote is relevant to the user query and can be potentially used in the answer.
    - `relevance_score`: the relevance score for this quote, a float between 0 and 1.

</instructions>

<example>
Query: 
What is the impact of Convolutional neural networks (CNNs)?

Original references:
[1234 | A | 2012 | Citations: 3]: CNNs have become the standard for many visual tasks.
[4321 | B | 2014 | Citations: 25]: Significant improvements in image recognition have been observed with CNNs.

Output:

[
    {
        "key": "1234 | A | 2012 | Citations: 3",
        "rationale": "this citation provides foundational context linking CNN to major image classification tasks",
        "relevance_score": 0.9
    },
    {
        "key": "4321 | B | 2014 | Citations: 25",
        "rationale": "this citation acknowledges the importance of CNNs in image recognition",
        "relevance_score": 0.8
    }
]

</example>

You output should be the JSON list of references only. Do not include any other text.

Output:

"""