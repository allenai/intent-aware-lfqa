SQA_PROMPT_CIT_NO_SCHEME = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that maybe relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.

- For each reference you cited in the section content, be sure to carefully consider the intent of the citation. Your citation intent must be expressed in the format of: your description <bcit> [citation intent Type]: your rationale <ecit> [CitationNumber]...

- The Type ([citation intent Type]) should be a single, capitalized word and the rationale should be a brief explanation of why the citation is used in this context given the type. 
 
- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." <bcit>[USES]: the sentence uses the relation between X and Y in the cited paper <ecit> [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]

As a concreate example, you can write:
Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification <bcit>[BACKGROUND]: these citations provides foundational context linking CNN to major image classification tasks <ecit> [1] [2]

- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First text, then the citation intent tag, then the citation.
</citation instructions>

<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.
- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>
Start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.

</format and structure instructions>
"""

SQA_PROMPT_PIT_NO_SCHEME = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that maybe relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.

- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]

- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First text, then the citation.
</citation instructions>

<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.
- Be sure to carefully consider your intents to write each paragraph in the section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.
- Be sure to carefully consider your intents to write each paragraph. Before each paragraph within the text field, you must insert a paragraph intent tag in the format: <bpit> [Type]: Rationale... <epit>.

- The [Type] should be a single, capitalized word and the Rationale should be a brief explanation of why the paragraph fits the chosen type, based on its content and function within the report.

 For example, you can write:

 <bpit>[Exposition] This paragraph provides background context by introducing Convolutional Neural Networks (CNNs) and stating their established success in image classification, setting the stage for the subsequent discussion. <epit> Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification [1] [2]. They have become a foundational tool for a wide variety of visual recognition tasks.

- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>
Start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.

</format and structure instructions>
"""


SQA_PROMPT_PCIT_NO_SCHEME = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that may be relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.

- For each reference you cited in the section content, be sure to carefully consider the intent of the citation. Your citation intent must be expressed in the format of: your description <bcit> [citation intent Type]: your rationale <ecit> [Citation `int`]...

- The Type ([citation intent Type]) should be a single, capitalized word and the rationale should be a brief explanation of why the citation is used in this context given the type. 
 
- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." <bcit>[CIT-USES]: the sentence uses the relation between X and Y in the cited paper <ecit> [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]

As a concreate example, you can write:
Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification <bcit>[CIT-BACKGROUND]: these citations provides foundational context linking CNN to major image classification tasks <ecit> [1] [2]

- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First text, then the citation intent tag, then the citation.
</citation instructions>


<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.
- Be sure to carefully consider your intents to write each paragraph in the section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.
- Be sure to carefully consider your intents to write each paragraph. Before each paragraph within the text field, you must insert a paragraph intent tag in the format: <bpit>[paragraph intent Type]: Rationale... <epit>.

- The [paragraph intent Type] should be a single, capitalized word and the Rationale should be a brief explanation of why the paragraph fits the chosen type, based on its content and function within the report.

 For example, you can write:

 <bpit>[Exposition] This paragraph provides background context by introducing Convolutional Neural Networks (CNNs) and stating their established success in image classification, setting the stage for the subsequent discussion. <epit> Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification <bcit>[BACKGROUND]: these citations provides foundational context linking CNN to major image classification tasks <ecit> [1] [2]. They have become a foundational tool for a wide variety of visual recognition tasks.

- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
- Remember to include both citation intents (<bcit> and <ecit>) and paragraph intents (<bpit> and <epit>) in your answer.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>
Start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.
- Remember to include both citation intents (<bcit> and <ecit>) and paragraph intents (<bpit> and <epit>) in your answer.

</format and structure instructions>
"""


SQA_PROMPT_CIT_THINK = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that maybe relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.

- For each reference you cited in the section content, be sure to carefully consider the intent of the citation. Your citation intent must be expressed in the format of: your description <think> [citation intent Type]: your rationale </think> [CitationNumber]...
    The Type ([citation intent Type]) should be a single, capitalized word from the list below, and the rationale should be a brief explanation of why the citation is used in this context given the type. Only use one type per citation and add your own type if none of the types fit.
    Here is a list of the potential citation intent types: 
    (1) BACKGROUND: the citation provides relevant information for this domain; 
    (2) MOTIVATION: the citation illustrates need for data, goals, methods, etc.; 
    (3) USES: the sentence uses data, methods, etc. from the citation; 
    (4) EXTENSION: the sentence extends the referenced work's data, methods, etc. of the citation; 
    (5) COMPARISON OR CONTRAST: the sentence expresses similarity/differences to the referenced work of the citation; 
    (6) FUTURE: the citation identifies the referenced work as a potential avenue for future work.
 
- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." <think>[USES]: the sentence uses the relation between X and Y in the cited paper </think> [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]

As a concreate example, you can write:
Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification <think>[BACKGROUND]: these citations provides foundational context linking CNN to major image classification tasks </think> [1] [2]

- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First text, then the citation intent tag, then the citation.
</citation instructions>

<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.
- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>
Start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.

</format and structure instructions>
"""

SQA_PROMPT_PIT_THINK = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that maybe relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.

- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]

- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First text, then the citation.
</citation instructions>

<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.
- Be sure to carefully consider your intents to write each paragraph in the section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.
- Be sure to carefully consider your intents to write each paragraph. Before each paragraph within the text field, you must insert a paragraph intent tag in the format: <think> [Type]: Rationale... </think>.

    The [Type] should be a single, capitalized word from the list provided below extracted from research about discourse mode. The Rationale should be a brief explanation of why the paragraph fits the chosen type, based on its content and function within the report.

    Here is a list of potential paragraph intent [Type]s and their descriptions:
    (1) Exposition: This paragraph's main function is to explain, clarify, or provide background information on a topic (e.g., introducing a concept, summarizing prior work).
    (2) Definition: This paragraph's primary purpose is to define a key term, concept, or theory, often providing necessary boundaries for its use in the report.
    (3) Argumentation: This paragraph presents a specific claim or thesis and supports it with evidence, logic, or reasoning to persuade the reader.
    (4) Compare-Contrast: This paragraph's structure is organized around highlighting the similarities and/or differences between two or more subjects, theories, or findings.
    (5) Cause-Effect: This paragraph focuses on explaining the causal relationship between events or phenomena, detailing why something happened or what its results were.
    (6) Problem-Solution: This paragraph identifies a specific problem, gap, or challenge and then proposes or describes a potential solution or response.
    (7) Evaluation: This paragraph assesses the strengths, weaknesses, validity, or significance of a study, theory, or piece of evidence according to a set of criteria.
    (8) Narration: This paragraph recounts a sequence of events, such as the historical development of a field, the chronology of a case study, or the steps in a process.

 For example, you can write:

 <think>[Exposition] This paragraph provides background context by introducing Convolutional Neural Networks (CNNs) and stating their established success in image classification, setting the stage for the subsequent discussion. </think> Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification [1] [2]. They have become a foundational tool for a wide variety of visual recognition tasks.

- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>
Start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.

</format and structure instructions>
"""


SQA_PROMPT_PCIT_THINK = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that may be relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.

- For each reference you cited in the section content, be sure to carefully consider the intent of the citation. Your citation intent must be expressed in the format of: your description <think> [citation intent Type]: your rationale </think> [Citation `int`]...
    The Type ([citation intent Type]) should be a single, capitalized word from the list below, and the rationale should be a brief explanation of why the citation is used in this context given the type. Only use one type per citation and add your own type if none of the types fit.
    Here is a list of the potential citation intent types: 
    (1) CIT-BACKGROUND: the citation provides relevant information for this domain; 
    (2) CIT-MOTIVATION: the citation illustrates need for data, goals, methods, etc.; 
    (3) CIT-USES: the sentence uses data, methods, etc. from the citation; 
    (4) CIT-EXTENSION: the sentence extends the referenced work's data, methods, etc. of the citation; 
    (5) CIT-COMPARISON OR CONTRAST: the sentence expresses similarity/differences to the referenced work of the citation; 
    (6) CIT-FUTURE: the citation identifies the referenced work as a potential avenue for future work.
 
- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." <think>[CIT-USES]: the sentence uses the relation between X and Y in the cited paper </think> [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]

As a concreate example, you can write:
Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification <think>[CIT-BACKGROUND]: these citations provides foundational context linking CNN to major image classification tasks </think> [1] [2]

- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First text, then the citation intent tag, then the citation.
</citation instructions>


<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.
- Be sure to carefully consider your intents to write each paragraph in the section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.
- Be sure to carefully consider your intents to write each paragraph. Before each paragraph within the text field, you must insert a paragraph intent tag in the format: <think>[paragraph intent Type]: Rationale... </think>.

    The [paragraph intent Type] should be a single, capitalized word from the list provided below extracted from research about discourse mode. The Rationale should be a brief explanation of why the paragraph fits the chosen type, based on its content and function within the report.

    Here is a list of potential paragraph intent [paragraph intent Type]s and their descriptions:
    (1) PIT-Exposition: This paragraph's main function is to explain, clarify, or provide background information on a topic (e.g., introducing a concept, summarizing prior work).
    (2) PIT-Definition: This paragraph's primary purpose is to define a key term, concept, or theory, often providing necessary boundaries for its use in the report.
    (3) PIT-Argumentation: This paragraph presents a specific claim or thesis and supports it with evidence, logic, or reasoning to persuade the reader.
    (4) PIT-Compare-Contrast: This paragraph's structure is organized around highlighting the similarities and/or differences between two or more subjects, theories, or findings.
    (5) PIT-Cause-Effect: This paragraph focuses on explaining the causal relationship between events or phenomena, detailing why something happened or what its results were.
    (6) PIT-Problem-Solution: This paragraph identifies a specific problem, gap, or challenge and then proposes or describes a potential solution or response.
    (7) PIT-Evaluation: This paragraph assesses the strengths, weaknesses, validity, or significance of a study, theory, or piece of evidence according to a set of criteria.
    (8) PIT-Narration: This paragraph recounts a sequence of events, such as the historical development of a field, the chronology of a case study, or the steps in a process.

 For example, you can write:

 <think>[PIT-Exposition] This paragraph provides background context by introducing Convolutional Neural Networks (CNNs) and stating their established success in image classification, setting the stage for the subsequent discussion. </think> Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification <think>[CIT-BACKGROUND]: these citations provides foundational context linking CNN to major image classification tasks </think> [1] [2]. They have become a foundational tool for a wide variety of visual recognition tasks.

- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
- Remember to include both citation intents and paragraph intents using <think> and </think> in your answer.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>
Start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.
- Remember to include both citation intents and paragraph intents using <think> and </think> in your answer.

</format and structure instructions>
"""


SQA_PROMPT_REACT = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that may be relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.

- For each reference you cited in the section content, write your thoughts wrapped in <think> ... </think> [Citation `int`]...
 
- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." <think> I need to cite this paper because ... </think> [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]


- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

- Note that all citations that support what you write must come after the text you write. That's how humans read in-line cited text. First text, then the citation intent tag, then the citation.
</citation instructions>


<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.
- Be sure to carefully consider your intents to write each paragraph in the section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.
- Before each paragraph, write your thoughts and plans wrapped in <think> ... </think>.

 For example, you can write:

 <think> I need to write this paragraph becuase ... I plan to write ... </think> Convolutional neural networks (CNNs) have achieved state-of-the-art results in image classification <think> I need to cite this paper because ... </think> [1] [2]. They have become a foundational tool for a wide variety of visual recognition tasks.

- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>
Start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.
- Remember to write your thoughts and plans wrapped in <think> ... </think> in your answer.

</format and structure instructions>
"""


SQA_PROMPT_SIMPLE_REACT = """
A user issued a query and a set of research papers were provided with salient content.
The user query was: 
{query}

I will provide you with a list of chosen quotes from these papers that may be relevant to the user query. It's important to note that the quotes may *not* be relevant. Carefully consider this before adding them to the answer.

Your job is to help me write a multi-section answer to the query and cite the provided relevant quoted references. Cite all of the *relevant* quoted references. Exclude all of the irrelevant quoted references from your answer.

Here are the relevant reference quotes to cite:
<section_references>
{section_references}
</section_references>

<citation instructions>
- Each section is a key value pair, where the key is in the form "[Citation `int`]". You should cite `int` when referring to any of these sections as evidence.

- The value consists of the text of the section, which may also contain inline citations
eg. "[Citation 10]": "Vision-language models (VLMs) have revolutionized multimodal artificial intelligence by enabling systems to understand and generate content from visual and textual data. These models find applications in various domains, including visual question answering (VQA) [81]".
You should refer to this section as [10], not [81]

- Please write the answer, making sure to cite the relevant references inline using the corresponding reference key in the format: [CitationNumber]. You may use more than one reference key in a row if it's appropriate but no more than five references in a row. In general, use all of the references that support your written text, but cite no more than five references in a row. Having more than five references or citations at a time overwhelms the user, so only include up to the five most relevant.
 
- Along with the quote, if any of its accompanying inline citations are relevant to or mentioned in the claim you are writing, you should cite the reference of the section (i.e. the integer in [Citation `int`])

 For example, let's say you write

"The X was shown to be Y." [4].

And the reference [4] you want to cite states "As shown in [5], X is Y." In this case, you should still cite [4]

- You can add something from your own knowledge. This should only be done if you are sure about its truth and if there is not enough information in the references to answer the user's question. Cite the text from your knowledge as [LLM MEMORY | 2025]. The citation should follow AFTER the text. Don't cite LLM Memory with another evidence source. 

</citation instructions>


<writing instructions>
Guidance for organizing content:
- Write a well-organized narrative that flows logically, with clear structure and coherence between ideas.
- The answer should be written in sections that break down the user query for a scientific audience. 
- Each section should discuss a **dimension or theme** that is related to the query.
- Most sections will correspond to a cluster of related quotes that comprise of **similar claims, shared concepts, or overlapping evidence**. If multiple quotes from different citations support the same idea or theme, they should be grouped and cited together in one section.
- Be sure to carefully consider your intents to write each paragraph in the section.

Each section should have the following characteristics:
- Before the section write a 2 sentence "TLDR;" of the section. No citations here. Precede with the text "TLDR;"
- The first section should almost always be "Background" or "Introduction" to provide the user the key basics needed to understand the rest of the answer.
- Every section can contain multiple paragraphs and should correspond to a theme or dimension.
- Use multiple paragraph to organize the content within each section. 
- Each paragraph should focus on a central high-level idea and should correspond to a cluster of similar citations.

- Use direct and simple language everywhere, like "use" and "can". Avoid using more complex words if simple ones will do.
- Use the citation count to decide what is "notable" or "important". If the citation count is 100 or more, you are allowed to use value judgments like "notable."
- Some references are older. Something that claims to be "state of the art" but is from 2020 may not be any more. Please avoid making such claims that may no longer be true.
- Be concise.
- The answer should directly respond to the user query. Every paragraph should be directly relevant to the user query. If the user asked about "Visual RAG", don't write a paragraph about just RAG unless it's in the one background section.
- Multiple references may express the same idea. If so, you can cite multiple references after a single sentence.
- Do not make the same points across multiple sections.
- Fix weird unicode.
</writing instructions>

<guidance for handling conflicting evidence> 
When references present conflicting findings or contradictory claims: 
- Explicitly acknowledge the disagreement rather than ignoring it. Use phrases like "While X et al. found..., Y et al. reported contrasting results..." 
- Present both/all perspectives with their respective citations 
- If possible, identify potential reasons for the discrepancy (e.g., different methodologies, sample sizes, time periods, or contexts) 
- Use citation counts as one indicator of relative weight, but do not dismiss lower-cited work solely on this basis 
- If one claim has substantially more supporting evidence across multiple papers, you may note this: "The majority of studies support..." while still acknowledging the minority view 
- Avoid taking sides unless the evidence overwhelmingly supports one position 
- If the conflict is central to answering the user's query, consider dedicating a section to "Conflicting Findings" or "Ongoing Debates" 
</guidance for handling conflicting evidence>

<format and structure instructions>

Before starting the sections, write your overall thoughts and plans wrapped in <think> ... </think>.
For example, you can write:

<think> I need to  ... I plan to ... </think>

Then, start the section with a 'SECTION;' marker followed by its section_name and then a newline and then the text "TLDR;", the actual TLDR, and then write the summary.

Write the section content using markdown format.

Rules for section formatting:
- For each section, decide if it should be a bullet-point list or a synthesis paragraph. 
- Bullet-point lists are right when the user wants a list or table of items. 
- Synthesis paragraphs are right when the user wants a coherent explanation or comparison or analysis or singular answer.
- Use section names to judge what section format would be best. Lists and syntheses paragraphs are the only allowed formats.

</format and structure instructions>
"""