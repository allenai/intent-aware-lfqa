import json
import os
import time
import re
import random
import hashlib

import streamlit as st
import pandas as pd

from datetime import datetime
import ast

DEBUG = False

MASTER_DATA = 'data/tasks/assignments.jsonl'
ANNOTATIONS_DIR = './annotations/'
MODEL_GENERATIONS_PATH = 'data/model_reports/'
S2_URL = "https://api.semanticscholar.org/CorpusID:"

# make this directory if it doesn't exist
if not os.path.exists(ANNOTATIONS_DIR):
    os.makedirs(ANNOTATIONS_DIR)


prolific_users = ['prolific-tester-42']

EVAL_QUESTIONS = {
    'preferred_ranking': 'I feel more confident when reading with System A / B',
    'cit': "I feel more confident that I know what I will learn if I dive into the citations when reading with System A / B",
    'pit': "I feel more confident that I understand whether or not I want to read thais section when reading with System A / B",
}

# Individual section questions for System A/B
SECTION_QUESTIONS = {
    # 'sec_pit': "Q: I understand whether or not I want to read this section",
    'sec_cit': "I feel confident that I know what I will learn if I dive into the citation",
    "sec_pit": "The displayed information helps me understand whether I want to read this section without opening up the paragraphs"
}

MODEL_REPORT_MAPPINGS = {
    'sqa':       MODEL_GENERATIONS_PATH + 'sqa.json',       # test
    'sqa_intent':       MODEL_GENERATIONS_PATH + 'sqa-intent.json',       # test

}

USER_LIST = (
'tester-', 'GrandTiger-', 'LuckyLion-', 'SassyMole-', 'EarlyFrog-', 'FancyFox-', "PurpleDuck-", "JumpyPony-", "ChattySquirrel-", "IntentTester-", "prolific-tester-", *prolific_users)

MODEL_DISPLAY_IDX_COL = {'A': '#ffddff',
                         'B': '#fae7d3',
                         'C': '#CAF1DE',
                         'D': '#eee7fb',
                         'E': '#F7D8BA',
                         'F': '#ACDDDE'}

MODEL_DISPLAY_IDX_COL_DARK = {'A': '#ff00ff',
                              'B': '#E88824',
                              'C': '#4fd192',
                              'D': '#9673c8',
                              'E': '#e78b32',
                              'F': '#49b5b7'}

MODEL_DISPLAY_IDX = ['A', 'B', 'C', 'D', 'E', 'F']

NOT_SELECTED_TEXT = "Not Selected"

preferred_gen_choices = [NOT_SELECTED_TEXT, "System A", "System B"]
preferred_ranking = [NOT_SELECTED_TEXT, "🥇Gold", "🥈Silver"]
# Instruction page
def show_instructions():
    st.title("📚 Report Evaluation Task - Instructions")
    
    # Show resubmission warning if applicable
    if st.session_state.get('show_resubmission_warning', False):
        st.markdown("""
        <div style='background-color: #fff3cd; padding: 15px; border-radius: 8px; border-left: 5px solid #ffc107; margin-bottom: 20px;'>
        <p style='font-size: 1.1em; line-height: 1.6; margin: 0;'>
        <strong>⚠️ Notice:</strong> Thank you for your participation in your submission. Please be aware that you are redoing the submission.
        </p>
        </div>
        """, unsafe_allow_html=True)
    
    # Get number of reports dynamically
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state and st.session_state.reports else 4
    
    # Add tooltip CSS for the example citation
    st.markdown("""
        <style>
        .tooltip {{
            position: relative;
            display: inline-block;
            background-color: #FFFF00;
        }}
        .tooltip .tooltiptext {{
            visibility: hidden;
            display: none;
            width: 700px;
            max-width: 90vw;
            max-height: 400px;
            overflow-y: auto;
            background-color: #888;
            color: #E8F4F8;
            border-radius: 6px;
            padding: 10px;
            position: absolute;
            z-index: 1000;
            top: 125%;
            left: -33.33%;
            transform: none;
            margin-left: 0;
            opacity: 0;
            transition: opacity 0.3s;
            font-size: 0.95em;
            text-align: left;
            white-space: normal;
            line-height: 1.5;
            box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        }}
        .tooltip:hover .tooltiptext {{
            visibility: visible;
            display: block;
            opacity: 1;
        }}
        .tooltip .tooltiptext::before {{
            content: "";
            position: absolute;
            bottom: 100%;
            left: 33.33%;
            transform: translateX(-50%);
            border: 6px solid transparent;
            border-bottom-color: #888;
        }}
        </style>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div style='background-color: #f0f7ff; padding: 20px; border-radius: 10px; border-left: 5px solid #4A90E2; margin-bottom: 20px;'>
    <h2 style='color: #2C5F8D; margin-top: 0;'>Your Task</h2>
    <p style='font-size: 1.1em; line-height: 1.6;'>
    You will evaluate <strong>{num_reports} AI-generated scientific report{'s' if num_reports != 1 else ''}</strong> that answer <strong>your own research questions</strong>. 
    Each report is an AI-generated answer to a scientific question. Your goal is to assess how well the information provided 
    helps you decide what to read more deeply.
    </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div style='background-color: #fff3cd; padding: 20px; border-radius: 10px; border-left: 5px solid #ffc107; margin-bottom: 20px;'>
    <h2 style='color: #856404; margin-top: 0;'>🎯 What We're Trying to Understand</h2>
    <p style='font-size: 1.1em; line-height: 1.6;'>
    When you encounter a scientific report, you face a challenge: <strong>How much will you get out of investigating it further?</strong> 
    Before diving deep into a section or following a citation, you need to assess whether it's worth your time. This task helps us 
    understand how well different presentation formats help you make these decisions.
    </p>
    <p style='font-size: 1.1em; line-height: 1.6; margin-top: 10px;'>
    <strong>Think ahead of time:</strong> For each section and citation, ask yourself: <em>"If I read this section or follow this citation, 
    how much valuable information will I gain? Is the preview information sufficient for me to decide, or do I need to read more?"</em>
    </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div style='background-color: #d4edda; padding: 20px; border-radius: 10px; border-left: 5px solid #28a745; margin-bottom: 20px;'>
    <h2 style='color: #155724; margin-top: 0;'>📖 What You'll Be Doing</h2>
    <p style='font-size: 1.1em; line-height: 1.6;'>
    <strong>You will have two main types of tasks: Report Overview Evaluation and Citation Evaluation. </strong>
    You are NOT expected to read the full report in detail during Report Overview Evaluation. You will need to read the section content in details only during Citation Evaluation. Main components of the tasks are:
    </p>
    <ul style='font-size: 1.1em; line-height: 1.8; margin: 10px 0; padding-left: 20px;'>
        <li><strong>Section Overviews:</strong> You'll be shown section overviews to help you decide which paragraphs are worth reading. 
        Sections are unfolded by default, but paragraphs are folded. Don't unfold the paragraphs—use the overview information to assess 
        whether you want to read that section.</li>
        <li><strong>Citation Previews:</strong> We'll display information about citations (snippets from the cited papers) and ask whether 
        you can predict which papers you want to read more about. This helps you do a "deep dive" by deciding which citations are worth exploring.</li>
        <li><strong>Assessment:</strong> You'll assess whether the provided information is sufficient for you to make informed decisions about 
        what to read further.</li>
    </ul>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    st.markdown("""
    <h2 style='color: #2C5F8D;'>📋 Step-by-Step Guide</h2>
    """, unsafe_allow_html=True)
    
    # Step 1
    st.markdown("""
    <div style='background-color: #fff; padding: 15px; border-radius: 8px; border: 2px solid #4A90E2; margin-bottom: 15px;'>
    <h3 style='color: #4A90E2; margin-top: 0;'>Step 1: Report Overview Eval - Section Assessment</h3>
    <p><strong>📍 Start at:</strong> Report 1 → <code style='background-color: #f0f0f0; padding: 2px 6px; border-radius: 3px;'>Report Overview Eval</code> tab</p>
    
    <div style='background-color: #f9f9f9; padding: 12px; border-radius: 5px; margin: 10px 0;'>
    <strong>What to do:</strong>
    <ol style='margin: 10px 0; padding-left: 20px; line-height: 1.8;'>
        <li>Read the <strong>Report Query</strong> (the question this report answers)</li>
        <li>Review the report content in the left panel. <strong>In each section, there are multiple folded paragraphs.</strong> 
        You don't necessarily need to unfold the paragraphs, but you should read the section titles and overview information to understand the context of the section.</li>
        <li>For each section, you'll be asked: <strong>"The displayed information helps me understand whether I want to read this section, 
        without opening up the paragraphs"</strong></li>
        <li>Think: <em>"Based on what I can see (section title, overview), can I tell if this section is worth reading? 
        How much value would I get from reading this section?"</em></li>
        <li>Rate your confidence on a scale from <strong>Strongly Disagree</strong> to <strong>Strongly Agree</strong></li>
        <li>Click <strong>"Next Section"</strong> to proceed through all sections sequentially</li>
        <li><strong>Important:</strong> Once you click "Next", you cannot go back to previous questions. Make sure you've completed your answer before proceeding.</li>
    </ol>
    </div>
    
    <div style='background-color: #e8f4f8; padding: 10px; border-radius: 5px; border-left: 4px solid #4A90E2; margin-top: 10px;'>
    <strong>💡 Remember:</strong> You're assessing whether the preview information is sufficient to decide if a section is worth reading, 
    not whether you've actually read the section in detail.
    </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Step 2
    st.markdown("""
    <div style='background-color: #fff; padding: 15px; border-radius: 8px; border: 2px solid #4A90E2; margin-bottom: 15px;'>
    <h3 style='color: #4A90E2; margin-top: 0;'>Step 2: Citation Evaluation</h3>
    <p><strong>📍 After completing all sections:</strong> You'll automatically move to <code style='background-color: #f0f0f0; padding: 2px 6px; border-radius: 3px;'>Citation Eval 1</code>, then <code style='background-color: #f0f0f0; padding: 2px 6px; border-radius: 3px;'>Citation Eval 2</code></p>
    
    <div style='background-color: #f9f9f9; padding: 12px; border-radius: 5px; margin: 10px 0;'>
    <strong>What to do:</strong>
    <ol style='margin: 10px 0; padding-left: 20px; line-height: 1.8;'>
        <li><strong>Read the content carefully</strong> - Unlike Report Overview Eval where you use preview information, here you should read the section content to understand the context of the citations.</li>
        <li>You'll see a specific section with <span style='background-color: #FFFF00; padding: 2px 4px; border-radius: 3px;'>highlighted citations</span></li>
        <li>For each highlighted citation:
            <ul style='margin-top: 5px;'>
                <li>Check the box: <strong>"I have moved my mouse over citation X to check the snippet"</strong></li>
                <li>Hover your mouse over the citation to see a tooltip with a <strong>snippet</strong> (relevant text from the cited paper)</li>
                <li>Think: <em>"Based on this snippet, can I predict what I'll learn if I dive into this citation? 
                How much value would I get from reading this paper?"</em></li>
                <li>Answer: <strong>"I feel confident that I know what I will learn if I dive into the citation"</strong></li>
                <li>Rate your confidence on a scale from <strong>Strongly Disagree</strong> to <strong>Strongly Agree</strong></li>
            </ul>
        </li>
        <li>You must check all citation boxes and answer all questions before proceeding</li>
        <li><strong>Important:</strong> Once you click "Next", you cannot go back to previous questions. Make sure you've completed your answer before proceeding.</li>
    </ol>
    </div>
    
    <div style='background-color: #e7f3ff; padding: 10px; border-radius: 5px; margin-top: 10px;'>
    <strong>📌 Example:</strong> When you see a citation like <span class="tooltip" style='background-color: #FFFF00; padding: 2px 4px; border-radius: 3px;'>[Smith et al., 2023]<span class="tooltiptext">Snippet: this is a demo snippet</span></span>, 
    hover over it to see a <strong>SNIPPET</strong> with relevant text from that paper. Use this snippet to assess whether you'd want to read the full paper.
    </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Step 3
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state and st.session_state.reports else 4
    st.markdown(f"""
    <div style='background-color: #fff; padding: 15px; border-radius: 8px; border: 2px solid #4A90E2; margin-bottom: 15px;'>
    <h3 style='color: #4A90E2; margin-top: 0;'>Step 3: Repeat Steps 1 & 2 for All {num_reports} Report{'s' if num_reports != 1 else ''}</h3>
    
    <div style='background-color: #f9f9f9; padding: 12px; border-radius: 5px; margin: 10px 0;'>
    <strong>Navigation:</strong>
    <ul style='margin: 10px 0; padding-left: 20px; line-height: 1.8;'>
        <li>After finishing all sections and citation evaluations for a report, you'll see a <strong>"Finished"</strong> tab</li>
        <li>You can optionally provide comments about that report</li>
        <li>Click <strong>"Continue to Report X"</strong> to move to the next report</li>
        <li>Repeat the process for all {num_reports} report{'s' if num_reports != 1 else ''}:
            <ol style='margin-top: 5px;'>
                <li>Report Overview Eval → Answer section questions for all sections</li>
                <li>Citation Eval 1 → Answer citation questions</li>
                <li>Citation Eval 2 → Answer citation questions</li>
                <li>Finished → Optional comments, then continue to next report</li>
            </ol>
        </li>
        <li><strong>Important:</strong> You will only visit each question once. Please complete all tasks in order.</li>
    </ul>
    </div>
    </div>
    """, unsafe_allow_html=True)
    
    # Step 4
    st.markdown(f"""
    <div style='background-color: #fff; padding: 15px; border-radius: 8px; border: 2px solid #4A90E2; margin-bottom: 15px;'>
    <h3 style='color: #4A90E2; margin-top: 0;'>Step 4: Final Comments</h3>
    
    <div style='background-color: #f9f9f9; padding: 12px; border-radius: 5px; margin: 10px 0;'>
    <strong>After completing all {num_reports} report{'s' if num_reports != 1 else ''}:</strong>
    <ol style='margin: 10px 0; padding-left: 20px; line-height: 1.8;'>
        <li>You'll reach the <strong>"Final Comments"</strong> task</li>
        <li>Provide any final thoughts about your reading experience</li>
        <li></li>
        <li>Click <strong>"Save"</strong> to submit your annotations</li>
    </ol>
    </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    st.markdown("""
    <div style='background-color: #fff3cd; padding: 15px; border-radius: 8px; border-left: 5px solid #ffc107;'>
    <h3 style='color: #856404; margin-top: 0;'>🎯 Key Points to Remember</h3>
    <ul style='margin: 10px 0; padding-left: 20px; line-height: 1.8;'>
        <li><strong>Think Ahead:</strong> For each question, consider: <em>"How much will I get out of investigating further?"</em></li>
        <li><strong>Don't Unfold Paragraphs (Report Overview):</strong> Use section overviews to make decisions—don't read paragraphs in detail during Report Overview Eval</li>
        <li><strong>Read Content Carefully (Citation Eval):</strong> Unlike Report Overview Eval, read the section content to understand citation context</li>
        <li><strong>Hover for Citations:</strong> Always hover over highlighted citations to see snippets before answering</li>
        <li><strong>Linear Navigation:</strong> Use the <strong>"Next"</strong> button to progress through tasks sequentially. <strong>You cannot go back after clicking Next.</strong></li>
        <li><strong>Progress Tracking:</strong> The interface shows your progress (e.g., "3/5 sections answered")</li>
        <li><strong>Assessment Focus:</strong> You're evaluating whether the preview information is sufficient, not whether you've read everything</li>
        <li><strong>System Workflow:</strong> The system guides you through each report sequentially. Complete all questions for a report before moving to the next one.</li>
    </ul>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("---")
    
    if st.button("✅ I Understand - Start Task", type="primary", use_container_width=True):
        st.session_state.instructions_read = True
        # Start with Report 1 after reading instructions
        st.session_state.current_report = 1
        st.session_state.current_task = 'overview'
        st.session_state.current_section_idx = 0  # Ensure we start at the first section
        # Set flag to force scroll to top when transitioning from instructions
        st.session_state.scroll_to_top_after_instructions = True
        # Inject JavaScript to clear scroll position and scroll to top BEFORE rerun
        st.markdown("""
        <script>
        (function() {
            // Immediately clear any saved scroll position
            sessionStorage.removeItem('streamlit_scroll_pos');
            // Force scroll to top
            window.scrollTo(0, 0);
            // Also set a flag in sessionStorage to prevent scroll restoration
            sessionStorage.setItem('force_scroll_to_top', 'true');
        })();
        </script>
        """, unsafe_allow_html=True)
        st.rerun()

# Instructions content (reusable for both full page and modal)
def show_instructions_content():
    """The actual instructions content (reusable for both full page and modal)"""
    # Get number of reports dynamically
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state and st.session_state.reports else 4
    
    # Add tooltip CSS for the example citation
    st.markdown("""
        <style>
        .tooltip {{
            position: relative;
            display: inline-block;
            background-color: #FFFF00;
        }}
        .tooltip .tooltiptext {{
            visibility: hidden;
            display: none;
            width: 700px;
            max-width: 90vw;
            max-height: 400px;
            overflow-y: auto;
            background-color: #888;
            color: #E8F4F8;
            border-radius: 6px;
            padding: 10px;
            position: absolute;
            z-index: 1000;
            top: 125%;
            left: -33.33%;
            transform: none;
            margin-left: 0;
            opacity: 0;
            transition: opacity 0.3s;
            font-size: 0.95em;
            text-align: left;
            white-space: normal;
            line-height: 1.5;
            box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        }}
        .tooltip:hover .tooltiptext {{
            visibility: visible;
            display: block;
            opacity: 1;
        }}
        .tooltip .tooltiptext::before {{
            content: "";
            position: absolute;
            bottom: 100%;
            left: 33.33%;
            transform: translateX(-50%);
            border: 6px solid transparent;
            border-bottom-color: #888;
        }}
        </style>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <div style='background-color: #f0f7ff; padding: 20px; border-radius: 10px; border-left: 5px solid #4A90E2; margin-bottom: 20px;'>
    <h2 style='color: #2C5F8D; margin-top: 0;'>Your Task</h2>
    <p style='font-size: 1.1em; line-height: 1.6;'>
    You will evaluate <strong>{num_reports} AI-generated scientific report{'s' if num_reports != 1 else ''}</strong> that answer <strong>your own research questions</strong>. 
    Each report is an AI-generated answer to a scientific question. Your goal is to assess how well the information provided 
    helps you decide what to read more deeply.
    </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div style='background-color: #fff3cd; padding: 20px; border-radius: 10px; border-left: 5px solid #ffc107; margin-bottom: 20px;'>
    <h2 style='color: #856404; margin-top: 0;'>🎯 What We're Trying to Understand</h2>
    <p style='font-size: 1.1em; line-height: 1.6;'>
    When you encounter a scientific report, you face a challenge: <strong>How much will you get out of investigating further?</strong> 
    Before diving deep into a section or following a citation, you need to assess whether it's worth your time. This task helps us 
    understand how well different presentation formats help you make these decisions.
    </p>
    <p style='font-size: 1.1em; line-height: 1.6; margin-top: 10px;'>
    <strong>Think ahead of time:</strong> For each section and citation, ask yourself: <em>"If I read this section or follow this citation, 
    how much valuable information will I gain? Is the preview information sufficient for me to decide, or do I need to read more?"</em>
    </p>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown("""
    <div style='background-color: #d4edda; padding: 20px; border-radius: 10px; border-left: 5px solid #28a745; margin-bottom: 20px;'>
    <h2 style='color: #155724; margin-top: 0;'>📖 What You'll Be Doing</h2>
    <p style='font-size: 1.1em; line-height: 1.6;'>
    <strong>You are NOT expected to read the full report in detail during Report Overview Evaluation.</strong> Instead:
    </p>
    <ul style='font-size: 1.1em; line-height: 1.8; margin: 10px 0; padding-left: 20px;'>
        <li><strong>Section Overviews:</strong> You'll be shown section overviews to help you decide which paragraphs are worth reading. 
        Sections are unfolded by default, but paragraphs are folded. Don't unfold the paragraphs—use the overview information to assess 
        whether you want to read that section.</li>
        <li><strong>Citation Previews:</strong> We'll display information about citations (snippets from the cited papers) and ask whether 
        you can predict which papers you want to read more about. This helps you do a "deep dive" by deciding which citations are worth exploring.</li>
        <li><strong>Assessment:</strong> You'll assess whether the provided information is sufficient for you to make informed decisions about 
        what to read further.</li>
    </ul>
    </div>
    """, unsafe_allow_html=True)
    
    st.markdown(f"""
    <h3 style='color: #2C5F8D;'>📋 Quick Guide</h3>
    <div style='background-color: #fff; padding: 15px; border-radius: 8px; border: 2px solid #4A90E2; margin-bottom: 15px;'>
    <ol style='margin: 10px 0; padding-left: 20px; line-height: 1.8;'>
        <li><strong>Report Overview Eval:</strong> For each section, assess whether the preview information helps you decide if you want to read it. 
        Don't unfold paragraphs—use section titles and overviews. <strong>Once you click "Next", you cannot go back.</strong></li>
        <li><strong>Citation Evaluation:</strong> <strong>Read the content carefully</strong> to understand citation context (different from Report Overview Eval). 
        Hover over highlighted citations like <span class="tooltip" style='background-color: #FFFF00; padding: 2px 4px; border-radius: 3px;'>[Smith et al., 2023]<span class="tooltiptext">Snippet: this is a demo snippet</span></span> to see snippets, then assess whether you can predict what 
        you'll learn from reading that paper. <strong>Once you click "Next", you cannot go back.</strong></li>
        <li><strong>Repeat Steps 1 & 2 for All {num_reports} Report{'s' if num_reports != 1 else ''}</strong> using the "Next" button</li>
        <li><strong>Final Comments:</strong> Provide any final thoughts. Click <strong>Save</strong> to submit your annotations.</li>
    </ol>
    </div>
    <div style='background-color: #fff3cd; padding: 10px; border-radius: 5px; border-left: 4px solid #ffc107; margin-top: 10px;'>
    <strong>💡 System Workflow:</strong> The system guides you through each report sequentially. Complete all questions for a report before moving to the next one. You cannot go back after clicking Next.
    </div>
    """, unsafe_allow_html=True)

# Main annotation function
def annotate():
    st.markdown(f"""
        <style>
        div[class*="st-key-answer"] div[role="radiogroup"] >  :first-child {{
           display: none !important;
        }}
         div[class*="st-key-generation-container-a"] div[data-testid="stMarkdownContainer"] {{
            border: 1px solid #ddd;
            border-radius: 5px;
            padding: 10px;
            min-height: 800px;
            white-space: pre-wrap;
            border-color:{MODEL_DISPLAY_IDX_COL_DARK['A']};
            background-color:{MODEL_DISPLAY_IDX_COL['A']};
        }}
        div[class*="st-key-generation-container-b"] div[data-testid="stMarkdownContainer"] {{
            border: 1px solid #ddd;
            border-radius: 5px;
            padding: 10px;
            min-height: 800px;
            white-space: pre-wrap;
            border-color:{MODEL_DISPLAY_IDX_COL_DARK['B']};
            background-color:{MODEL_DISPLAY_IDX_COL['B']};
        }}
        /* Make tabs non-clickable - visual indicators only */
        div[role="tablist"] [role="tab"] {{
            pointer-events: none !important;
            cursor: default !important;
        }}
        /* Style current tab (light blue) and others (gray) */
        div[role="tablist"] [role="tab"][aria-selected="true"] {{
            background-color: #4A90E2 !important;
            color: #fff !important;
        }}
        div[role="tablist"] [role="tab"][aria-selected="false"] {{
            background-color: #D3D3D3 !important;
            color: #666 !important;
        }}
        div[role="tablist"] p {{
            padding-left: 10px;
            padding-right: 10px;       
        }}
        </style>
    """, unsafe_allow_html=True)

    # Main content area
    # Show username with resubmission warning if applicable
    warning_text = ""
    if st.session_state.get('show_resubmission_warning', False):
        warning_text = " | <span style='color: #856404;'>A kind reminder that you are redoing the submission</span>"
    st.markdown(f'<div class="username-container">Username: <strong>{st.session_state.username}</strong>{warning_text}</div>',
                unsafe_allow_html=True)
    st.markdown(f"<div class=\"query-container\">Study: <strong>{st.session_state['question']}</strong></div>",
                unsafe_allow_html=True)
    report_num = st.session_state.current_report  # 1-based
    report_idx = report_num - 1  # 0-based index
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
    
    # Get current report info
    if report_idx < len(st.session_state.reports):
        current_report_info = st.session_state.reports[report_idx]
        current_model = current_report_info['model']
        current_generation = current_report_info['generation']
        current_report_question = current_report_info['question']
        # Determine system label: 'A' for sqa, 'B' for sqa_intent
        system_label = 'A' if current_model == 'sqa' else 'B'
    else:
        st.error(f"Report {report_num} not found")
        return
    
    # Layout: Report number with query and progress bar
    # Calculate progress for reports
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
    completed_reports = 0
    for r_idx in range(num_reports):
        if r_idx < len(st.session_state.reports):
            report_info = st.session_state.reports[r_idx]
            model = report_info['model']
            sections = report_info['generation'].get("response", {}).get("sections", [])
            # Check if all sections have been answered (sec_pit)
            if r_idx in st.session_state.section_questions and model in st.session_state.section_questions[r_idx]:
                all_sections_answered = True
                for section_idx in range(len(sections)):
                    if section_idx in st.session_state.section_questions[r_idx][model]:
                        sec_data = st.session_state.section_questions[r_idx][model][section_idx]
                        sec_pit = sec_data.get('sec_pit', 0)
                        if sec_pit == 0 or str(sec_pit) in ["0", "Not Selected"]:
                            all_sections_answered = False
                            break
                    else:
                        all_sections_answered = False
                        break
                # Also check citation evals are complete
                # A report is only complete when ALL tasks are done: Report Overview, Citation Eval 1, Citation Eval 2, and comments (optional)
                if all_sections_answered:
                    # Calculate num_citation_evals using the same logic as navigation
                    num_available_sections = max(0, len(sections) - 1)
                    if len(sections) > 0:
                        intro_section = sections[0]
                        citations = intro_section.get("citations", [])
                        if len(citations) > 0:
                            num_available_sections += 1  # Include Introduction
                    num_citation_evals = min(2, num_available_sections) if num_available_sections > 0 else 0
                    
                    # Check that ALL required citation evals are completed (only check citation questions, not checkboxes)
                    for eval_num in range(1, num_citation_evals + 1):
                        eval_citations_key = f'citation_eval_{r_idx}_{eval_num}_citations_{model}'
                        eval_sections_key = f'citation_eval_{r_idx}_{eval_num}_sections_{model}'
                        
                        # Citation eval keys must exist (created when user navigates to that task)
                        # If keys don't exist, the eval hasn't been started yet, so report is not complete
                        if eval_citations_key not in st.session_state or eval_sections_key not in st.session_state:
                            all_sections_answered = False
                            break
                        
                        eval_citations = st.session_state[eval_citations_key]
                        eval_section_idx = st.session_state[eval_sections_key]
                        
                        # Ensure citations are sorted (same as in show_citation_eval_questions)
                        if eval_section_idx is not None and eval_section_idx < len(sections):
                            eval_citations = ensure_citations_sorted(model, r_idx, eval_num, eval_citations, sections, eval_section_idx)
                        
                        # Check that section data exists and all citations are answered
                        if (eval_section_idx is not None and 
                            r_idx in st.session_state.section_questions and 
                            model in st.session_state.section_questions[r_idx] and
                            eval_section_idx in st.session_state.section_questions[r_idx][model]):
                            section_data = st.session_state.section_questions[r_idx][model][eval_section_idx]
                            citation_questions = section_data.get('citation_questions', {})
                            
                            # Check each citation: only citation question needs to be answered (checkbox not required)
                            for cit_id in eval_citations:
                                # Check if citation question is answered
                                cit_value = citation_questions.get(cit_id, 0)
                                cit_answered = False
                                if cit_value:
                                    cit_str = str(cit_value)
                                    if cit_str not in ["0", "Not Selected", ""] and cit_value != 0:
                                        try:
                                            cit_int = int(cit_str) if isinstance(cit_str, str) else cit_value
                                            if 1 <= cit_int <= 5:
                                                cit_answered = True
                                        except (ValueError, TypeError):
                                            pass
                                
                                # Citation is complete if question is answered (checkbox state doesn't affect completion)
                                if not cit_answered:
                                    all_sections_answered = False
                                    break
                            
                            # If we broke out of the inner loop, break out of the outer loop too
                            if not all_sections_answered:
                                break
                        else:
                            # Section data doesn't exist, so citation eval is not complete
                            all_sections_answered = False
                            break
                if all_sections_answered:
                    completed_reports += 1
    
    progress_percentage = (completed_reports / num_reports * 100) if num_reports > 0 else 0
    
    # Show Report number, query, and progress in one row
    st.write(
        f'<div style="margin-bottom: 10px; border: 1px solid #ccc; padding: 8px; border-radius: 5px; background-color: #f9f9f9;">'
        f'<div style="display: flex; align-items: center; margin-bottom: 5px;"><span style="font-size: 1.2em; font-weight: bold; min-width: 180px; width: 180px;">👉 Report {report_num}</span>'
        f'<span style="margin-left: 20px; font-size: 1.0em;"><strong>Report Query:</strong> {current_report_question}</span></div>'
        f'<div style="margin-top: 5px;"><strong>Overall Progress:</strong> {completed_reports}/{num_reports} reports completed</div>'
        f'<div style="width: 100%; background-color: #e0e0e0; border-radius: 5px; height: 20px; margin-top: 5px;">'
        f'<div style="width: {progress_percentage}%; background-color: #4CAF50; height: 100%; border-radius: 5px; transition: width 0.3s;"></div></div></div>',
        unsafe_allow_html=True)
    
    # Add instructions button
    if st.button("📚 Click to expand the instructions", key="view_instructions_button", use_container_width=False):
        st.session_state.show_instructions_modal = not st.session_state.get('show_instructions_modal', False)
        st.rerun()
    
    # Show instructions modal if requested
    if st.session_state.get('show_instructions_modal', False):
        with st.expander("📚 Instructions - Click to collapse", expanded=True):
            show_instructions_content()
    
    col1, col2 = st.columns([.7, .3])
    
    # Initialize report and task tracking
    # When instructions are first read, start with Report 1 regardless of previous state
    if 'instructions_read' in st.session_state and st.session_state.instructions_read:
        if 'started_after_instructions' not in st.session_state:
            # First time in annotate after reading instructions - start fresh with Report 1
            st.session_state.current_report = 1
            st.session_state.current_task = 'overview'
            st.session_state.current_section_idx = 0  # Track current section for linear progression
            st.session_state.started_after_instructions = True
    
    if 'current_report' not in st.session_state:
        st.session_state.current_report = 1  # 1-4
    if 'current_task' not in st.session_state:
        st.session_state.current_task = 'overview'  # 'overview', 'citation_eval_1', 'citation_eval_2', 'citation_eval_3', 'citation_eval_4', 'finished'
    if 'current_section_idx' not in st.session_state:
        st.session_state.current_section_idx = 0  # Track current section for linear progression
    
    # Get current report info (already set above, but ensure it's valid)
    report_idx = st.session_state.current_report - 1
    if report_idx < 0 or report_idx >= len(st.session_state.reports):
        st.error(f"Invalid report number: {st.session_state.current_report}")
        return
    
    current_report_info = st.session_state.reports[report_idx]
    current_model = current_report_info['model']
    current_generation = current_report_info['generation']
    
    # Tabs are now non-clickable - navigation is done via Next button only
    
    # Display generations for comparison
    with col1:
        # Report Query is now shown in the header above, so remove it from here
        
        # Determine number of available sections (include Section 1/Introduction if it has citations)
        num_available_sections = 0
        if current_generation:
            sections = current_generation.get("response", {}).get("sections", [])
            # Count sections excluding Section 1
            num_available_sections = max(0, len(sections) - 1)
            # Include Section 1 if it has citations
            if len(sections) > 0:
                intro_section = sections[0]
                citations = intro_section.get("citations", [])
                if len(citations) > 0:
                    num_available_sections += 1  # Include Introduction
        
        # Determine number of citation eval tasks (max 2, but reduce if not enough sections)
        num_citation_evals = min(2, num_available_sections) if num_available_sections > 0 else 0
        
        # Create tabs based on current report
        # Add final comments tab only if on Report 4
        tab_labels = ['Report Overview Eval']
        tab_names = ['overview']
        
        # Add citation eval tabs based on available sections
        for eval_num in range(1, num_citation_evals + 1):
            tab_labels.append(f'Citation Eval {eval_num}')
            tab_names.append(f'citation_eval_{eval_num}')
        
        # Add finished tab
        num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
        if st.session_state.current_report == num_reports:
            tab_labels.append(f'Finished all Report {num_reports} tasks')
        else:
            tab_labels.append(f'Finished all Report {st.session_state.current_report} tasks')
        tab_names.append('finished')
        
        task_tabs = st.tabs(tab_labels)
        
        # Display content directly based on current task (tabs are visual indicators only)
        # Determine which tab should be highlighted
        current_tab_index = 0
        if st.session_state.current_task == 'overview':
            current_tab_index = 0
        elif st.session_state.current_task.startswith('citation_eval'):
            eval_num = int(st.session_state.current_task.split('_')[-1])
            current_tab_index = eval_num  # citation_eval_1 = tab 1, citation_eval_2 = tab 2, etc.
        elif st.session_state.current_task == 'finished':
            current_tab_index = len(tab_labels) - 1
        elif st.session_state.current_task == 'final_comments':
            # Final comments is in right panel only
            current_tab_index = len(tab_labels) - 1
        
        # Show content based on current task
        if st.session_state.current_task == 'overview':
            # Scroll to top immediately when transitioning from instructions (before content renders)
            if st.session_state.get('scroll_to_top_after_instructions', False):
                st.markdown("""
                <script>
                (function() {
                    // Immediately scroll to top when transitioning from instructions
                    function scrollToTopImmediately() {
                        window.scrollTo({ top: 0, left: 0, behavior: 'instant' });
                        document.documentElement.scrollTop = 0;
                        document.body.scrollTop = 0;
                        
                        // Also scroll Streamlit containers
                        const containers = [
                            document.querySelector('[data-testid="stAppViewContainer"]'),
                            document.querySelector('[data-testid="stVerticalBlock"]'),
                            document.querySelector('main'),
                            document.body,
                            document.documentElement
                        ];
                        containers.forEach(container => {
                            if (container) {
                                container.scrollTop = 0;
                            }
                        });
                    }
                    
                    // Scroll immediately
                    scrollToTopImmediately();
                    
                    // Also scroll on page load
                    if (document.readyState === 'loading') {
                        document.addEventListener('DOMContentLoaded', scrollToTopImmediately);
                    }
                    
                    // Keep trying to scroll as content loads
                    let attempts = 0;
                    const maxAttempts = 20;
                    const interval = setInterval(() => {
                        attempts++;
                        scrollToTopImmediately();
                        if (attempts >= maxAttempts) {
                            clearInterval(interval);
                        }
                    }, 50);
                })();
                </script>
                """, unsafe_allow_html=True)
                # Clear the flag after triggering scroll
                st.session_state.scroll_to_top_after_instructions = False
            
            if current_generation:
                show_hyperlinked_summary(current_generation, current_model, report_idx, task_mode='overview')
            else:
                st.write('No generation available')
            
            # Scroll to top when at section 0 in overview mode (especially after reading instructions)
            # Do this AFTER content is rendered so we scroll after content loads
            if st.session_state.current_section_idx == 0:
                # Use a session state flag to track if we've already scrolled for this section
                scroll_key = f'scrolled_to_top_report_{report_idx}_section_0'
                if not st.session_state.get(scroll_key, False):
                    st.markdown("""
                    <script>
                    (function() {
                        // Scroll to top of the page when starting overview task at section 0
                        function scrollToTop() {
                            // Scroll window to top instantly (not smooth for immediate effect)
                            window.scrollTo(0, 0);
                            // Also scroll Streamlit containers
                            const containers = [
                                document.querySelector('[data-testid="stAppViewContainer"]'),
                                document.querySelector('[data-testid="stVerticalBlock"]'),
                                document.querySelector('main'),
                                document.body,
                                document.documentElement
                            ];
                            containers.forEach(container => {
                                if (container) {
                                    container.scrollTop = 0;
                                }
                            });
                        }
                        
                        // Use MutationObserver to wait for content to be loaded
                        let scrollAttempts = 0;
                        const maxAttempts = 10;
                        
                        function attemptScroll() {
                            scrollAttempts++;
                            scrollToTop();
                            
                            // Also try to find and scroll to the first section element
                            const firstSection = document.querySelector('h3');
                            if (firstSection) {
                                firstSection.scrollIntoView({ behavior: 'instant', block: 'start' });
                            }
                            
                            if (scrollAttempts < maxAttempts) {
                                setTimeout(attemptScroll, 100);
                            }
                        }
                        
                        // Start attempting to scroll
                        attemptScroll();
                        
                        // Also use MutationObserver to detect when content is added
                        const observer = new MutationObserver(function(mutations) {
                            scrollToTop();
                            const firstSection = document.querySelector('h3');
                            if (firstSection) {
                                firstSection.scrollIntoView({ behavior: 'instant', block: 'start' });
                            }
                        });
                        
                        // Observe changes to the document body
                        observer.observe(document.body, {
                            childList: true,
                            subtree: true
                        });
                        
                        // Stop observing after 2 seconds
                        setTimeout(() => {
                            observer.disconnect();
                        }, 2000);
                    })();
                    </script>
                    """, unsafe_allow_html=True)
                    st.session_state[scroll_key] = True
        elif st.session_state.current_task.startswith('citation_eval'):
            eval_num = int(st.session_state.current_task.split('_')[-1])
            # Get current citation ID for highlighting using the same logic as question display
            # This ensures the highlighted citation matches the question on the right panel
            current_citation_id = get_current_citation_id_for_highlighting(current_model, report_idx, eval_num)
            if current_generation:
                show_hyperlinked_summary(current_generation, current_model, report_idx, task_mode='citation_eval', eval_task_num=eval_num, current_citation_id=current_citation_id)
            else:
                st.write('No generation available')
        elif st.session_state.current_task == 'finished':
            show_finished_tab(st.session_state.current_report)
        elif st.session_state.current_task == 'final_comments':
            # Final comments content is shown in right panel
            if current_generation:
                show_hyperlinked_summary(current_generation, current_model, report_idx, task_mode='overview')
            else:
                st.write('No generation available')
        
        # Add CSS and JavaScript to highlight the correct tab
        # Note: Streamlit manages tab selection, but we can use CSS to ensure correct styling
        # The CSS already handles aria-selected attributes, so we just need to ensure the correct tab is selected
        # Streamlit will automatically select the first tab, so we need to programmatically select the correct one
        # However, since tabs are non-clickable, we'll use CSS to style based on index
        st.markdown(f"""
        <style>
        /* Highlight current tab based on task */
        div[role="tablist"] [role="tab"]:nth-child({current_tab_index + 1}) {{
            background-color: #4A90E2 !important;
            color: #fff !important;
        }}
        div[role="tablist"] [role="tab"]:not(:nth-child({current_tab_index + 1})) {{
            background-color: #D3D3D3 !important;
            color: #666 !important;
        }}
        </style>
        """, unsafe_allow_html=True)

    # Annotation questions - show different content based on active task
    with col2:
        # Display questions based on current task
        if st.session_state.current_task == 'overview':
            show_report_overview_questions(current_model, report_idx)
        elif st.session_state.current_task.startswith('citation_eval'):
            eval_num = int(st.session_state.current_task.split('_')[-1])
            show_citation_eval_questions(current_model, report_idx, eval_num)
        elif st.session_state.current_task == 'finished':
            show_finished_questions(st.session_state.current_report)
        elif st.session_state.current_task == 'final_comments':
            show_final_comments_questions()
        
        # Add Next button with validation
        st.markdown("---")
        handle_next_button(current_model, report_idx, report_num)

# Callback functions for section questions
def sec_pit_callback(report_idx, model, section_idx, key):
    """Callback to sync radio button value to nested structure"""
    if report_idx not in st.session_state.section_questions:
        st.session_state.section_questions[report_idx] = {}
    if model not in st.session_state.section_questions[report_idx]:
        st.session_state.section_questions[report_idx][model] = {}
    if section_idx not in st.session_state.section_questions[report_idx][model]:
        st.session_state.section_questions[report_idx][model][section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
    st.session_state.section_questions[report_idx][model][section_idx]['sec_pit'] = st.session_state[key]

def sec_cit_callback(report_idx, model, section_idx, key):
    """Callback to sync radio button value to nested structure"""
    if report_idx not in st.session_state.section_questions:
        st.session_state.section_questions[report_idx] = {}
    if model not in st.session_state.section_questions[report_idx]:
        st.session_state.section_questions[report_idx][model] = {}
    if section_idx not in st.session_state.section_questions[report_idx][model]:
        st.session_state.section_questions[report_idx][model][section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
    st.session_state.section_questions[report_idx][model][section_idx]['sec_cit'] = st.session_state[key]

# Deprecated callback for old section questions (without report_idx)
def sec_pit_callback_deprecated(model, section_idx, key):
    """Callback to sync radio button value to nested structure (deprecated format)"""
    if model not in st.session_state.section_questions:
        st.session_state.section_questions[model] = {}
    if section_idx not in st.session_state.section_questions[model]:
        st.session_state.section_questions[model][section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
    st.session_state.section_questions[model][section_idx]['sec_pit'] = st.session_state[key]
    
# Likert scale options (1-5, where 1=Strongly Disagree, 5=Strongly Agree)
LIKERT_OPTIONS = ["Not Selected", "1", "2", "3", "4", "5"]
LIKERT_LABELS = {1: "Strongly Disagree", 5: "Strongly Agree"}

def render_likert_scale(key, current_value, on_change=None, on_change_args=None):
    """
    Render a Likert scale with 5 radio buttons (1-5) with labels at ends.
    Three-column layout: first/third columns have labels, middle column has two rows (numbers and radios).
    Returns the selected value (1-5) or 0 if none selected.
    """
    # Convert current value to integer (0 = not selected, 1-5 = selected)
    if isinstance(current_value, str):
        if current_value == "Not Selected":
            selected_index = 0
        elif current_value in ["Strongly Disagree", "Disagree", "Neutral", "Agree", "Strongly Agree"]:
            # Map old string values to new numeric values
            mapping = {"Strongly Disagree": 1, "Disagree": 2, "Neutral": 3, "Agree": 4, "Strongly Agree": 5}
            selected_index = mapping.get(current_value, 0)
        elif current_value in ["1", "2", "3", "4", "5"]:
            selected_index = int(current_value)
        else:
            selected_index = 0
    elif isinstance(current_value, int):
        if 1 <= current_value <= 5:
            selected_index = current_value
        else:
            selected_index = 0
    else:
        selected_index = 0
    
    # Check session state if key exists
    if key in st.session_state:
        stored_value = st.session_state[key]
        if isinstance(stored_value, int) and 1 <= stored_value <= 5:
            selected_index = stored_value
        elif isinstance(stored_value, str) and stored_value in ["1", "2", "3", "4", "5"]:
            selected_index = int(stored_value)
    
    # Determine which radio button should be selected (0-based index for radio)
    radio_options = ["_opt1", "_opt2", "_opt3", "_opt4", "_opt5"]
    radio_group_key = f"{key}_radio_group"
    
    if radio_group_key in st.session_state:
        prev_radio = st.session_state[radio_group_key]
        if prev_radio in radio_options:
            radio_index = radio_options.index(prev_radio)
        else:
            radio_index = selected_index - 1 if selected_index > 0 else None
    else:
        radio_index = selected_index - 1 if selected_index > 0 else None
    
    # Three-column layout: [Left Label] [Middle: Numbers Row + Radio Row] [Right Label]
    col_left, col_middle, col_right = st.columns([2.5, 5, 2.5])
    
    # First column: Left label (Strongly Disagree)
    with col_left:
        st.markdown(f'<div style="font-weight: bold; font-size: 1.0em; text-align: left; margin-top: 0.5em;">{LIKERT_LABELS[1]}</div>', unsafe_allow_html=True)
    
    # Middle column: Two rows - numbers row and radio buttons row
    with col_middle:
        # First row: Numbers 1-5
        st.markdown("""
        <style>
        .likert-numbers {
            display: flex;
            justify-content: space-between;
            width: 100%;
            padding: 0;
            margin-bottom: 5px;
        }
        .likert-number {
            flex: 1;
            text-align: center;
            font-size: 1.0em;
            font-weight: bold;
        }
        </style>
        <div class="likert-numbers">
            <div class="likert-number">1</div>
            <div class="likert-number">2</div>
            <div class="likert-number">3</div>
            <div class="likert-number">4</div>
            <div class="likert-number">5</div>
        </div>
        """, unsafe_allow_html=True)
        
        # Second row: Radio buttons
        st.markdown("""
        <style>
        /* Style for Likert scale radio buttons - evenly spaced */
        div[data-testid="stRadio"] > div[role="radiogroup"] {
            display: flex !important;
            justify-content: space-between !important;
            gap: 0.1rem !important;
            width: 100% !important;
            align-items: center !important;
        }
        div[data-testid="stRadio"] > div[role="radiogroup"] > label {
            flex: 1 1 0 !important;
            margin: 0 !important;
            display: flex !important;
            justify-content: center !important;
            align-items: center !important;
            min-width: 0 !important;
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Create a single horizontal radio button group
        radio_selected = st.radio(
            "Likert Scale",
            options=radio_options,
            index=radio_index,
            key=radio_group_key,
            label_visibility="collapsed",
            horizontal=True,
            format_func=lambda x: " "
        )
    
    # Third column: Right label (Strongly Agree)
    with col_right:
        st.markdown(f'<div style="font-weight: bold; font-size: 1.0em; text-align: right; margin-top: 0.5em;">{LIKERT_LABELS[5]}</div>', unsafe_allow_html=True)
    
    # Convert selected radio option to integer value (1-5)
    if radio_selected and radio_selected in radio_options:
        selected_value = radio_options.index(radio_selected) + 1
    else:
        selected_value = 0
    
    # Update session state
    prev_value = st.session_state.get(key, 0)
    if isinstance(prev_value, str):
        if prev_value in ["1", "2", "3", "4", "5"]:
            prev_value = int(prev_value)
        else:
            prev_value = 0
    
    st.session_state[key] = selected_value
    
    # Call callback if value changed and callback is provided
    if on_change and on_change_args is not None and selected_value != prev_value:
        try:
            on_change(*on_change_args)
        except Exception as e:
            # Log error but don't crash - callback errors shouldn't break the app
            if DEBUG:
                st.error(f"Callback error: {e}")
    
    return selected_value

# Callback for citation questions
def citation_cit_callback(report_idx, model, section_idx, cit_id, key):
    """Callback to sync citation radio button value to nested structure"""
    if report_idx not in st.session_state.section_questions:
        st.session_state.section_questions[report_idx] = {}
    if model not in st.session_state.section_questions[report_idx]:
        st.session_state.section_questions[report_idx][model] = {}
    if section_idx not in st.session_state.section_questions[report_idx][model]:
        st.session_state.section_questions[report_idx][model][section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
    if 'citation_questions' not in st.session_state.section_questions[report_idx][model][section_idx]:
        st.session_state.section_questions[report_idx][model][section_idx]['citation_questions'] = {}
    st.session_state.section_questions[report_idx][model][section_idx]['citation_questions'][cit_id] = st.session_state[key]

# Next button handler with validation and navigation
def handle_next_button(model, report_idx, report_num):
    """Handle Next button with validation and linear navigation"""
    # Check if current task is complete
    is_complete = False
    task_description = ""
    
    if st.session_state.current_task == 'overview':
        # Check if current section question is answered
        current_section_idx = st.session_state.current_section_idx
        if (report_idx in st.session_state.section_questions and 
            model in st.session_state.section_questions[report_idx] and
            current_section_idx in st.session_state.section_questions[report_idx][model]):
            pit_value = st.session_state.section_questions[report_idx][model][current_section_idx].get('sec_pit', 0)
            is_complete = str(pit_value) not in ["0", "Not Selected"] and pit_value != 0
        if not is_complete:
            task_description = "Please answer the section question before proceeding."
    elif st.session_state.current_task.startswith('citation_eval'):
        # Check if current citation checkbox is checked and question is answered
        eval_num = int(st.session_state.current_task.split('_')[-1])
        eval_citations_key = f'citation_eval_{report_idx}_{eval_num}_citations_{model}'
        citation_current_idx_key = f'citation_eval_{report_idx}_{eval_num}_current_idx_{model}'
        
        if eval_citations_key in st.session_state:
            selected_citation_ids = st.session_state[eval_citations_key]
            
            # Ensure citations are sorted before use (critical for consistency)
            current_report_info = st.session_state.reports[report_idx]
            sections = current_report_info['generation'].get("response", {}).get("sections", [])
            eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
            selected_section_idx = st.session_state.get(eval_sections_key, None)
            selected_citation_ids = ensure_citations_sorted(model, report_idx, eval_num, selected_citation_ids, sections, selected_section_idx)
            
            current_citation_idx = st.session_state.get(citation_current_idx_key, 0)
            
            # Ensure index is valid
            if current_citation_idx >= len(selected_citation_ids):
                current_citation_idx = len(selected_citation_ids) - 1
                st.session_state[citation_current_idx_key] = current_citation_idx
            
            if len(selected_citation_ids) > 0 and current_citation_idx < len(selected_citation_ids):
                cit_id = selected_citation_ids[current_citation_idx]
                
                # Get the section for this eval
                eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
                selected_section_idx = st.session_state.get(eval_sections_key, None)
                
                # Check if current citation checkbox is checked
                hover_checkbox_key = f'hover_checkbox_citation_eval_{report_idx}_{eval_num}_{model}_{selected_section_idx}_{cit_id}'
                # Read checkbox state - Streamlit stores widget state automatically
                # Use get() with default False to handle cases where widget hasn't been rendered yet
                checkbox_checked = bool(st.session_state.get(hover_checkbox_key, False))
                
                # Check if question is answered
                cit_answered = False
                if (report_idx in st.session_state.section_questions and 
                    model in st.session_state.section_questions[report_idx] and
                    selected_section_idx in st.session_state.section_questions[report_idx][model]):
                    citation_questions = st.session_state.section_questions[report_idx][model][selected_section_idx].get('citation_questions', {})
                    cit_value = citation_questions.get(cit_id, 0)
                    # Check if value is a valid answer (not 0, not "0", not "Not Selected", not empty)
                    # Value can be stored as int (1-5) or string ("1"-"5")
                    if cit_value:
                        cit_str = str(cit_value)
                        if cit_str not in ["0", "Not Selected", ""] and cit_value != 0:
                            # Check if it's a valid numeric answer (1-5)
                            try:
                                cit_int = int(cit_str) if isinstance(cit_str, str) else cit_value
                                if 1 <= cit_int <= 5:
                                    cit_answered = True
                            except (ValueError, TypeError):
                                pass
                
                is_complete = checkbox_checked and cit_answered
            else:
                is_complete = False
        else:
            is_complete = False
        task_description = "Please check the citation box and answer the question before proceeding."
    elif st.session_state.current_task == 'finished':
        # Finished task - always allow proceeding (comments are optional)
        is_complete = True
    elif st.session_state.current_task == 'final_comments':
        # Final comments - always allow proceeding (comments are optional)
        is_complete = True
    
    # Determine next action
    if st.session_state.current_task == 'overview':
        # Check if there are more sections
        current_report_info = st.session_state.reports[report_idx]
        sections = current_report_info['generation'].get("response", {}).get("sections", [])
        current_section_idx = st.session_state.current_section_idx
        
        if current_section_idx < len(sections) - 1:
            # More sections to go
            next_label = "Go to next Section"
        else:
            # All sections done, go to Citation Eval 1
            next_label = "Next: Citation Eval 1"
    elif st.session_state.current_task.startswith('citation_eval'):
        eval_num = int(st.session_state.current_task.split('_')[-1])
        eval_citations_key = f'citation_eval_{report_idx}_{eval_num}_citations_{model}'
        citation_current_idx_key = f'citation_eval_{report_idx}_{eval_num}_current_idx_{model}'
        
        if eval_citations_key in st.session_state:
            selected_citation_ids = st.session_state[eval_citations_key]
            
            # Ensure citations are sorted before use (critical for consistency)
            current_report_info = st.session_state.reports[report_idx]
            sections = current_report_info['generation'].get("response", {}).get("sections", [])
            eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
            selected_section_idx = st.session_state.get(eval_sections_key, None)
            selected_citation_ids = ensure_citations_sorted(model, report_idx, eval_num, selected_citation_ids, sections, selected_section_idx)
            
            current_citation_idx = st.session_state.get(citation_current_idx_key, 0)
            
            # Check if there are more citations in this eval task
            if current_citation_idx < len(selected_citation_ids) - 1:
                next_label = "Go to next citation"
            else:
                # All citations in this eval done - check if there are more citation evals
                current_report_info = st.session_state.reports[report_idx]
                sections = current_report_info['generation'].get("response", {}).get("sections", [])
                num_available_sections = max(0, len(sections) - 1)
                if len(sections) > 0:
                    intro_section = sections[0]
                    citations = intro_section.get("citations", [])
                    if len(citations) > 0:
                        num_available_sections += 1
                num_citation_evals = min(2, num_available_sections) if num_available_sections > 0 else 0
                
                if eval_num < num_citation_evals:
                    next_label = f"Next: Citation Eval {eval_num + 1}"
                else:
                    # All citation evals done, go to finished
                    next_label = "Next: Finished"
        else:
            next_label = "Next Step"
    elif st.session_state.current_task == 'finished':
        num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
        if report_num < num_reports:
            next_label = f"Continue to Report {report_num + 1}"
        else:
            next_label = "Continue to Final Comments"
    elif st.session_state.current_task == 'final_comments':
        # Final comments - no Next button, user saves from toolbar
        return  # Don't show Next button for final comments
    else:
        next_label = "Next Step"
    
    # Show Next button
    next_key = f"next_button_{report_num}_{st.session_state.current_task}"
    if not is_complete:
        # Disabled button
        st.button(next_label, key=next_key, disabled=True, use_container_width=True, type="primary")
        if task_description:
            st.info(task_description)
    else:
        # Enabled button
        if st.button(next_label, key=next_key, disabled=False, use_container_width=True, type="primary"):
            # Navigate to next task
            navigate_to_next(model, report_idx, report_num)

def navigate_to_next(model, report_idx, report_num):
    """Navigate to the next task/section/report"""
    # Store scroll position if we're in overview mode (Report Overview Eval)
    if st.session_state.current_task == 'overview':
        # Save scroll position to session state before rerun
        st.session_state['_preserve_scroll'] = True
        # Move to next section or Citation Eval 1
        current_report_info = st.session_state.reports[report_idx]
        sections = current_report_info['generation'].get("response", {}).get("sections", [])
        current_section_idx = st.session_state.current_section_idx
        
        if current_section_idx < len(sections) - 1:
            # More sections - move to next section
            st.session_state.current_section_idx = current_section_idx + 1
            # Stay in overview task, just move to next section
        else:
            # All sections done - move to Citation Eval 1
            st.session_state.current_task = 'citation_eval_1'
            # Don't reset current_section_idx here - it will be reset when moving to next report
            # Clear scroll preservation when leaving overview mode
            if '_preserve_scroll' in st.session_state:
                del st.session_state['_preserve_scroll']
    elif st.session_state.current_task.startswith('citation_eval'):
        eval_num = int(st.session_state.current_task.split('_')[-1])
        eval_citations_key = f'citation_eval_{report_idx}_{eval_num}_citations_{model}'
        citation_current_idx_key = f'citation_eval_{report_idx}_{eval_num}_current_idx_{model}'
        
        if eval_citations_key in st.session_state:
            selected_citation_ids = st.session_state[eval_citations_key]
            
            # Ensure citations are sorted before use (critical for consistency)
            current_report_info = st.session_state.reports[report_idx]
            sections = current_report_info['generation'].get("response", {}).get("sections", [])
            eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
            selected_section_idx = st.session_state.get(eval_sections_key, None)
            selected_citation_ids = ensure_citations_sorted(model, report_idx, eval_num, selected_citation_ids, sections, selected_section_idx)
            
            current_citation_idx = st.session_state.get(citation_current_idx_key, 0)
            
            # Check if there are more citations in this eval task
            if current_citation_idx < len(selected_citation_ids) - 1:
                # Move to next citation in the same eval task
                st.session_state[citation_current_idx_key] = current_citation_idx + 1
            else:
                # All citations in this eval done - move to next citation eval or finished
                current_report_info = st.session_state.reports[report_idx]
                sections = current_report_info['generation'].get("response", {}).get("sections", [])
                num_available_sections = max(0, len(sections) - 1)
                if len(sections) > 0:
                    intro_section = sections[0]
                    citations = intro_section.get("citations", [])
                    if len(citations) > 0:
                        num_available_sections += 1
                num_citation_evals = min(2, num_available_sections) if num_available_sections > 0 else 0
                
                if eval_num < num_citation_evals:
                    # Move to next citation eval - reset citation index for new task
                    st.session_state.current_task = f'citation_eval_{eval_num + 1}'
                    citation_current_idx_key = f'citation_eval_{report_idx}_{eval_num + 1}_current_idx_{model}'
                    st.session_state[citation_current_idx_key] = 0
                else:
                    # All citation evals done - move to finished
                    st.session_state.current_task = 'finished'
    elif st.session_state.current_task == 'finished':
        num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
        if report_num < num_reports:
            # Move to next report - reset all indices
            st.session_state.current_report = report_num + 1
            st.session_state.current_task = 'overview'
            st.session_state.current_section_idx = 0  # Start at first section of new report
            # Reset citation indices for new report (they will be initialized when needed)
        else:
            # Move to final comments
            st.session_state.current_task = 'final_comments'
    # final_comments doesn't navigate - user saves from there
    
    st.rerun()

# Report Overview Eval questions - show section questions one at a time
def show_report_overview_questions(model, report_idx):
    """Display Report Overview Eval questions - one section at a time, linear progression"""
    report_num = report_idx + 1  # Convert 0-based to 1-based
    st.markdown(f'### Report {report_num} - Report Overview Eval')
    
    # Get all sections for this report
    current_report_info = st.session_state.reports[report_idx]
    sections = current_report_info['generation'].get("response", {}).get("sections", [])
    
    # Get current section index (linear progression)
    current_section_idx = st.session_state.current_section_idx
    if current_section_idx >= len(sections):
        current_section_idx = len(sections) - 1
        st.session_state.current_section_idx = current_section_idx
    
    # Display current section
    if current_section_idx < len(sections):
        selected_section = sections[current_section_idx]
        section_title = selected_section.get("title", None)
        if section_title is None:
            section_title = ' '.join(selected_section["text"].strip().strip('#').strip().split(' ')[:3]) + '...'
        
        # Show progress bar before questions
        total_sections = len(sections)
        if (report_idx in st.session_state.section_questions and 
            model in st.session_state.section_questions[report_idx]):
            answered = sum(1 for sect_idx in st.session_state.section_questions[report_idx][model] 
                          if sect_idx < len(sections) and
                          sect_idx in st.session_state.section_questions[report_idx][model] and
                          (isinstance(st.session_state.section_questions[report_idx][model][sect_idx].get('sec_pit', 0), (int, str))
                           and str(st.session_state.section_questions[report_idx][model][sect_idx].get('sec_pit', 0)) not in ["0", "Not Selected"]))
        else:
            answered = 0
        progress_percentage = (answered / total_sections * 100) if total_sections > 0 else 0
        st.markdown(
            f'<div style="margin-bottom: 15px;"><strong>Progress:</strong> {answered}/{total_sections} section questions answered</div>'
            f'<div style="width: 100%; background-color: #e0e0e0; border-radius: 5px; height: 20px; margin-bottom: 15px;">'
            f'<div style="width: {progress_percentage}%; background-color: #4CAF50; height: 100%; border-radius: 5px; transition: width 0.3s;"></div></div>',
            unsafe_allow_html=True)
        
        # Show description before question (not bold, not italic, just regular text)
        st.markdown(f"<div style='font-size: 1.1em; margin-bottom: 10px;'>Don't unfold the paragraphs and answer the question(s) below</div>", unsafe_allow_html=True)
        # Show current section with pointer symbol (same as left panel)
        st.markdown(f"<div style='font-size: 1.3em; margin-bottom: 10px; padding: 8px; background-color: #ADD8E6; border-radius: 5px; border-left: 4px solid #4A90E2;'>👉 Section {current_section_idx + 1}: {section_title}</div>", unsafe_allow_html=True)
        st.markdown("---")
        
        # Initialize if not exists (using new structure: report_idx -> model -> section_idx)
        if report_idx not in st.session_state.section_questions:
            st.session_state.section_questions[report_idx] = {}
        if model not in st.session_state.section_questions[report_idx]:
            st.session_state.section_questions[report_idx][model] = {}
        if current_section_idx not in st.session_state.section_questions[report_idx][model]:
            st.session_state.section_questions[report_idx][model][current_section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
        if 'citation_questions' not in st.session_state.section_questions[report_idx][model][current_section_idx]:
            st.session_state.section_questions[report_idx][model][current_section_idx]['citation_questions'] = {}
        
        # Question: I understand whether or not I want to read this section
        pit_key = f'section_{report_idx}_{model}_{current_section_idx}_sec_pit_overview'
        
        # Get current value
        pit_value = st.session_state.section_questions[report_idx][model][current_section_idx].get('sec_pit', 0)
        
        # Display question with larger font size (clearer)
        st.markdown(f"<div style='font-size: 1.4em; font-weight: bold; margin-bottom: 15px; color: #2C5F8D;'>{SECTION_QUESTIONS['sec_pit']}</div>", unsafe_allow_html=True)
        
        # Render Likert scale with toggles
        pit_response = render_likert_scale(
            key=pit_key,
            current_value=pit_value,
            on_change=sec_pit_callback,
            on_change_args=(report_idx, model, current_section_idx, pit_key)
        )
        
        # Store the response (convert to string format for compatibility)
        if pit_response > 0:
            st.session_state.section_questions[report_idx][model][current_section_idx]['sec_pit'] = str(pit_response)
        else:
            st.session_state.section_questions[report_idx][model][current_section_idx]['sec_pit'] = 0

# Section questions for individual systems (right panel) - DEPRECATED, kept for compatibility
def show_section_questions(model, system_idx):
    """Display questions for individual sections of a specific system"""
    system_label = 'A' if system_idx == 0 else 'B'
    st.markdown(f'### System {system_label} Questions')
    
    # Get all sections for this model
    sections = st.session_state.generations[system_idx].get("response", {}).get("sections", [])
    
    # Initialize active section selector if not exists
    active_section_key = f'active_section_{model}'
    if active_section_key not in st.session_state:
        st.session_state[active_section_key] = 0
    
    # Create section titles for selector
    section_titles = []
    for idx, section in enumerate(sections):
        title = section.get("title", None)
        if title is None:
            title = ' '.join(section["text"].strip().strip('#').strip().split(' ')[:3]) + '...'
        section_titles.append(f"Section {idx+1}: {title}")
    
    # Section selector
    selected_section_idx = st.selectbox(
        "Select section to answer questions:",
        options=list(range(len(sections))),
        format_func=lambda x: section_titles[x] if x < len(section_titles) else f"Section {x+1}",
        key=f'section_selector_{model}',
        index=st.session_state[active_section_key] if st.session_state[active_section_key] < len(sections) else 0
    )
    st.session_state[active_section_key] = selected_section_idx
    
    # Display questions for selected section
    if selected_section_idx < len(sections):
        selected_section = sections[selected_section_idx]
        section_title = selected_section.get("title", None)
        if section_title is None:
            section_title = ' '.join(selected_section["text"].strip().strip('#').strip().split(' ')[:3]) + '...'
        
        st.markdown(f"**Current Section:** {section_title}")
        st.markdown("---")
        
        # Initialize if not exists
        if selected_section_idx not in st.session_state.section_questions[model]:
            st.session_state.section_questions[model][selected_section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
        if 'citation_questions' not in st.session_state.section_questions[model][selected_section_idx]:
            st.session_state.section_questions[model][selected_section_idx]['citation_questions'] = {}
        
        # Question: I understand whether or not I want to read this section
        pit_key = f'section_{model}_{selected_section_idx}_sec_pit'
        
        # Get current value
        pit_value = st.session_state.section_questions[model][selected_section_idx].get('sec_pit', 0)
        
        # Display question
        st.markdown(f"<div style='font-size: 1.3em; font-weight: bold; margin-bottom: 10px;'>{SECTION_QUESTIONS['sec_pit']}</div>", unsafe_allow_html=True)
        
        # Render Likert scale with toggles
        pit_response = render_likert_scale(
            key=pit_key,
            current_value=pit_value,
            on_change=sec_pit_callback_deprecated,
            on_change_args=(model, selected_section_idx, pit_key)
        )
        
        # Store the response (convert to string format for compatibility)
        if pit_response > 0:
            st.session_state.section_questions[model][selected_section_idx]['sec_pit'] = str(pit_response)
        else:
            st.session_state.section_questions[model][selected_section_idx]['sec_pit'] = 0
        
        # Show progress
        total_sections = len(sections)
        answered = sum(1 for sect_idx in st.session_state.section_questions[model] 
                      if sect_idx in st.session_state.section_questions[model] and
                      (isinstance(st.session_state.section_questions[model][sect_idx].get('sec_pit', 0), (int, str))
                       and str(st.session_state.section_questions[model][sect_idx].get('sec_pit', 0)) not in ["0", "Not Selected"]))
        st.markdown("---")
        st.write(f"**Progress:** {answered}/{total_sections} section questions answered")

# Annotation questions (right panel)
def show_questions():
    # Add buttons to switch back to section questions
    st.markdown("**Switch back to section questions:**")
    col_a, col_b = st.columns(2)
    with col_a:
        if st.button("📝 System A Questions", key="back_to_a", use_container_width=True, type="secondary"):
            st.session_state.show_final_questions = False
            st.session_state.current_system_tab = 'A'
            st.rerun()
    with col_b:
        if st.button("📝 System B Questions", key="back_to_b", use_container_width=True, type="secondary"):
            st.session_state.show_final_questions = False
            st.session_state.current_system_tab = 'B'
            st.rerun()
    
    st.markdown("---")
    
    # questions
    # st.markdown('### Comparative Questions')
    # for i, (sqid, squestion) in enumerate(EVAL_QUESTIONS.items()):
    #     with st.container(border=True, key=f"ingredient-evaluations-{sqid}"):
    #         st.write(f"<strong>Q{i+1}:</strong> <span class='comparison-title'>{squestion}</span>",
    #                  unsafe_allow_html=True)
    #         ranking_selections(sqid)


    # Additional free-form comments
    st.write("")
    st.markdown("### Citation Comments")
    citation_comments = st.text_area(
        "Comparing two systems, what you like or dislike about the system about the citation presentation?",
        label_visibility='visible',
        value=st.session_state.citation_comments,
        height=100,
        key="citation_comments_input"
    )
    if citation_comments:
        st.session_state.citation_comments = citation_comments
    
    st.write("")
    st.markdown("### Section Comments")
    section_comments = st.text_area(
        "Comparing two systems, what you like or dislike about the system about the section presentation?",
        label_visibility='visible',
        value=st.session_state.section_comments,
        height=100,
        key="section_comments_input"
    )
    if section_comments:
        st.session_state.section_comments = section_comments
    
    st.write("")
    st.markdown("### Overall Comments")
    overall_comments = st.text_area(
        "How did the information presented in citation tooltip and along with the paragraphs help you make your decisions about what to read further?",
        label_visibility='visible',
        value=st.session_state.overall_comments,
        height=100,
        key="overall_comments_input"
    )
    if overall_comments:
        st.session_state.overall_comments = overall_comments
    
    st.write("")
    st.markdown("### Optional Comments")
    rubric_comments = st.text_area(
        "Optional Comments",
        label_visibility='collapsed',
        value=st.session_state.rubric_comments,
        height=100,
        key="rubric_comments_input"
    )
    if rubric_comments:
        st.session_state.rubric_comments = rubric_comments

    # Hide Comparative Questions button
    st.write("")
    if st.button("Hide Comparative Questions", type="secondary", use_container_width=True, key="hide_questions_btn"):
        st.session_state.show_final_questions = False
        # Reset to System A by default when hiding
        st.session_state.current_system_tab = 'A'
        st.rerun()

    # Show toolbar
    with st.container():
        toolbar()

# Annotation response radio generator
def ranking_selections(sqid):
    curr_annot = st.session_state[sqid]
    for i,(model, model_name) in enumerate([('A','System A'),('B','System B')]):
        rank = i+1
        col1, col2 = st.columns([.35, .65])
        with col1:
            st.write(f"<span style='background-color:{MODEL_DISPLAY_IDX_COL[model]}'>{model_name}</span>", unsafe_allow_html=True)
        with col2:
            st.radio(f"{model_name}",
                     preferred_ranking,
                     label_visibility="collapsed",
                     horizontal=True,
                     key=f'answer_{sqid}_radio_{model}',
                     on_change=response_sub_radio_callback,
                     args=(sqid,model,),
                     index= curr_annot[model] if model in curr_annot else 0
                     )

# Callback for the answer radios
def response_sub_radio_callback(sqid, model_letter):
    st.session_state[sqid][model_letter] = preferred_ranking.index(
        st.session_state[f"answer_{sqid}_radio_{model_letter}"])

# Helper function to deterministically select a section based on user ID
def get_user_section_index(username, num_sections, min_section=1):
    """Deterministically select a section index based on username"""
    if num_sections <= min_section:
        return 0
    # Use hash of username to get a consistent number
    hash_obj = hashlib.md5(username.encode())
    hash_int = int(hash_obj.hexdigest(), 16)
    # Select from sections min_section onwards
    section_range = num_sections - min_section
    selected_idx = min_section + (hash_int % section_range)
    return selected_idx

# Helper function to deterministically select citations based on user ID
def get_user_citation_ids(username, citation_list, num_to_select, salt=""):
    """Deterministically select citation IDs based on username with optional salt"""
    if len(citation_list) <= num_to_select:
        return citation_list.copy()
    
    # Use hash of username combined with a salt to get different selections
    # We'll use multiple hash iterations to select different citations
    hash_obj = hashlib.md5((username + salt).encode())
    base_hash = int(hash_obj.hexdigest(), 16)
    
    # Create a seeded random generator for this user
    rng = random.Random(base_hash)
    selected = rng.sample(citation_list, num_to_select)
    return selected

# Helper function to deterministically select one section for citation eval task
def get_user_section_for_citation_eval(username, num_sections, eval_task_num, all_selected_sections=None, sections_data=None):
    """
    Deterministically select 1 section for citation eval task.
    Includes Introduction (Section 1) if it has citations.
    Ensures each eval task gets a different section.
    all_selected_sections: list of already selected section indices to avoid duplicates
    sections_data: list of section dictionaries to check for citations
    """
    if num_sections <= 0:
        return None
    
    # Start with sections excluding first section (index 0)
    available_sections = list(range(1, num_sections))
    
    # Check if Introduction (Section 1, index 0) has citations and include it if so
    if sections_data and len(sections_data) > 0:
        intro_section = sections_data[0]
        citations = intro_section.get("citations", [])
        if len(citations) > 0:
            # Introduction has citations, include it in available sections
            available_sections.insert(0, 0)
    
    if len(available_sections) == 0:
        return None
    
    # If we need to avoid duplicates, filter out already selected sections
    if all_selected_sections is not None:
        available_sections = [s for s in available_sections if s not in all_selected_sections]
        if len(available_sections) == 0:
            # No more unique sections available, return None
            return None
    
    # Use hash with salt based on eval task number to get different sections for each task
    hash_obj = hashlib.md5((username + f"_eval_{eval_task_num}").encode())
    base_hash = int(hash_obj.hexdigest(), 16)
    rng = random.Random(base_hash)
    selected = rng.choice(available_sections)
    return selected

def ensure_citations_sorted(model, report_idx, eval_task_num, selected_citation_ids, sections, selected_section_idx):
    """Helper function to ensure citations are sorted by their order of appearance in the section text"""
    if selected_section_idx is not None and selected_section_idx < len(sections):
        section = sections[selected_section_idx]
        section_text = section.get("text", "")
        
        # Find the first occurrence position of each citation in the text
        citation_positions = []
        for cit_id in selected_citation_ids:
            position = section_text.find(cit_id)
            if position != -1:
                citation_positions.append((position, cit_id))
            else:
                citation_positions.append((len(section_text), cit_id))
        
        citation_positions.sort(key=lambda x: x[0])
        sorted_citation_ids = [cit_id for _, cit_id in citation_positions]
        
        # Always save sorted list back to session state to ensure consistency
        eval_citations_key = f'citation_eval_{report_idx}_{eval_task_num}_citations_{model}'
        st.session_state[eval_citations_key] = sorted_citation_ids
        
        return sorted_citation_ids
    return selected_citation_ids

def get_current_citation_id_for_highlighting(model, report_idx, eval_num):
    """Helper function to get the current citation ID for highlighting, ensuring it matches the question display"""
    # This function ensures we get the same citation ID that will be shown in the question panel
    # It initializes citations if they don't exist yet (same logic as show_citation_eval_questions)
    citation_current_idx_key = f'citation_eval_{report_idx}_{eval_num}_current_idx_{model}'
    eval_citations_key = f'citation_eval_{report_idx}_{eval_num}_citations_{model}'
    eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
    
    # Initialize citation index if not exists
    if citation_current_idx_key not in st.session_state:
        st.session_state[citation_current_idx_key] = 0
    
    # Get or initialize section for this eval task
    current_report_info = st.session_state.reports[report_idx]
    sections = current_report_info['generation'].get("response", {}).get("sections", [])
    
    if eval_sections_key not in st.session_state:
        # Initialize section selection (same logic as show_citation_eval_questions)
        already_selected = []
        for prev_eval in range(1, eval_num):
            prev_key = f'citation_eval_{report_idx}_{prev_eval}_sections_{model}'
            if prev_key in st.session_state and st.session_state[prev_key] is not None:
                already_selected.append(st.session_state[prev_key])
        
        selected_section_idx = get_user_section_for_citation_eval(
            st.session_state.username, len(sections), eval_num, already_selected, sections
        )
        st.session_state[eval_sections_key] = selected_section_idx
    else:
        selected_section_idx = st.session_state.get(eval_sections_key, None)
    
    # Get or initialize citations (same logic as show_citation_eval_questions)
    if eval_citations_key not in st.session_state:
        # Collect all citations from the selected section
        all_citations = []
        if selected_section_idx is not None and selected_section_idx < len(sections):
            section = sections[selected_section_idx]
            citations = section.get("citations", [])
            all_citations = [ref['id'] for ref in citations]
        
        # Select 3 unique citations
        unique_citations = list(set(all_citations))
        selected_citation_ids = get_user_citation_ids(
            st.session_state.username, unique_citations, min(3, len(unique_citations)), 
            salt=f"_eval_{eval_num}_report_{report_idx}"
        )
        st.session_state[eval_citations_key] = selected_citation_ids
    else:
        selected_citation_ids = st.session_state[eval_citations_key]
    
    # Ensure citations are sorted (critical for consistency with question display)
    selected_citation_ids = ensure_citations_sorted(model, report_idx, eval_num, selected_citation_ids, sections, selected_section_idx)
    
    current_citation_idx = st.session_state[citation_current_idx_key]
    
    # Ensure index is valid
    if current_citation_idx >= len(selected_citation_ids):
        current_citation_idx = 0
        st.session_state[citation_current_idx_key] = 0
    
    # Get current citation ID (always the first one when starting, index 0)
    if len(selected_citation_ids) > 0:
        return selected_citation_ids[current_citation_idx]
    
    return None

# Citation Eval questions
def show_citation_eval_questions(model, report_idx, eval_task_num):
    """Display Citation Eval questions for a specific eval task - one citation at a time"""
    report_num = report_idx + 1  # Convert 0-based to 1-based
    st.markdown(f'### Report {report_num} - Citation Eval {eval_task_num}')
    
    # Get all sections for this report
    current_report_info = st.session_state.reports[report_idx]
    sections = current_report_info['generation'].get("response", {}).get("sections", [])
    
    # Get the 1 section for this eval task (keyed by report, model, and eval_task_num)
    # Ensure different sections for each eval task
    eval_sections_key = f'citation_eval_{report_idx}_{eval_task_num}_sections_{model}'
    if eval_sections_key not in st.session_state:
        # Collect already selected sections for this report/model to avoid duplicates
        already_selected = []
        for prev_eval in range(1, eval_task_num):
            prev_key = f'citation_eval_{report_idx}_{prev_eval}_sections_{model}'
            if prev_key in st.session_state and st.session_state[prev_key] is not None:
                already_selected.append(st.session_state[prev_key])
        
        selected_section_idx = get_user_section_for_citation_eval(
            st.session_state.username, len(sections), eval_task_num, already_selected, sections
        )
        st.session_state[eval_sections_key] = selected_section_idx
    else:
        selected_section_idx = st.session_state[eval_sections_key]
    
    # Get the 3 citations for this eval task from the single section
    eval_citations_key = f'citation_eval_{report_idx}_{eval_task_num}_citations_{model}'
    if eval_citations_key not in st.session_state:
        # Collect all citations from the selected section
        all_citations = []
        if selected_section_idx is not None and selected_section_idx < len(sections):
            section = sections[selected_section_idx]
            citations = section.get("citations", [])
            all_citations = [ref['id'] for ref in citations]
        
        # Select 3 unique citations
        unique_citations = list(set(all_citations))
        selected_citation_ids = get_user_citation_ids(
            st.session_state.username, unique_citations, min(3, len(unique_citations)), 
            salt=f"_eval_{eval_task_num}_report_{report_idx}"
        )
        st.session_state[eval_citations_key] = selected_citation_ids
    else:
        selected_citation_ids = st.session_state[eval_citations_key]
    
    # Ensure citations are sorted by their order of appearance in the section text
    # This ensures consistency across all functions that use these citations
    selected_citation_ids = ensure_citations_sorted(model, report_idx, eval_task_num, selected_citation_ids, sections, selected_section_idx)
    
    # Get current citation index (for showing one citation at a time)
    citation_current_idx_key = f'citation_eval_{report_idx}_{eval_task_num}_current_idx_{model}'
    if citation_current_idx_key not in st.session_state:
        st.session_state[citation_current_idx_key] = 0
    current_citation_idx = st.session_state[citation_current_idx_key]
    
    # Ensure index is valid
    if current_citation_idx >= len(selected_citation_ids):
        current_citation_idx = len(selected_citation_ids) - 1
        st.session_state[citation_current_idx_key] = current_citation_idx
    
    # Calculate progress for progress bar (count citation questions answered)
    # Count the number of citation questions that are answered (checkbox state doesn't affect progress)
    # Use the sorted citations list to ensure consistency - progress persists across "Go to next citation" clicks
    answered = 0
    total_citations = len(selected_citation_ids)
    if selected_section_idx is not None and report_idx in st.session_state.section_questions and model in st.session_state.section_questions[report_idx] and selected_section_idx in st.session_state.section_questions[report_idx][model]:
        # Iterate through sorted citations to count answered ones
        citation_questions = st.session_state.section_questions[report_idx][model][selected_section_idx].get('citation_questions', {})
        for cit_id in selected_citation_ids:
            # Check if citation question is answered (checkbox state is not considered)
            cit_value = citation_questions.get(cit_id, 0)
            if cit_value:
                cit_str = str(cit_value)
                if cit_str not in ["0", "Not Selected", ""] and cit_value != 0:
                    # Check if it's a valid numeric answer (1-5) for the likert scale
                    try:
                        cit_int = int(cit_str) if isinstance(cit_str, str) else cit_value
                        if 1 <= cit_int <= 5:
                            answered += 1
                    except (ValueError, TypeError):
                        pass
    
    # Calculate progress percentage
    progress_percentage = (answered / total_citations * 100) if total_citations > 0 else 0
    st.markdown(
        f'<div style="margin-bottom: 15px;"><strong>Progress:</strong> {answered}/{total_citations} citation questions answered</div>'
        f'<div style="width: 100%; background-color: #e0e0e0; border-radius: 5px; height: 20px; margin-bottom: 15px;">'
        f'<div style="width: {progress_percentage}%; background-color: #4CAF50; height: 100%; border-radius: 5px; transition: width 0.3s;"></div></div>',
        unsafe_allow_html=True)
    
    # Display questions for current citation only (one at a time)
    if len(selected_citation_ids) > 0:
        cit_id = selected_citation_ids[current_citation_idx]
        
        # Show current citation indicator
        st.markdown(f"**Citation {current_citation_idx + 1} of {total_citations}**", unsafe_allow_html=True)
        st.markdown("**Please take a moment to read the paragraph and snippets associated with the <span style='background-color: #FFFF00; padding: 2px 4px; border-radius: 3px;'>highlighted citation</span>:**", unsafe_allow_html=True)
        st.markdown("---")
        # The citation belongs to the selected section
        cit_section_idx = selected_section_idx
        
        if cit_section_idx is not None and cit_section_idx < len(sections):
            # Initialize citation question if not exists (using new structure)
            if report_idx not in st.session_state.section_questions:
                st.session_state.section_questions[report_idx] = {}
            if model not in st.session_state.section_questions[report_idx]:
                st.session_state.section_questions[report_idx][model] = {}
            if cit_section_idx not in st.session_state.section_questions[report_idx][model]:
                st.session_state.section_questions[report_idx][model][cit_section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
            if 'citation_questions' not in st.session_state.section_questions[report_idx][model][cit_section_idx]:
                st.session_state.section_questions[report_idx][model][cit_section_idx]['citation_questions'] = {}
            
            cit_key = f'citation_eval_{report_idx}_{eval_task_num}_{model}_{cit_section_idx}_{cit_id}'
            
            # Get current value
            cit_value = st.session_state.section_questions[report_idx][model][cit_section_idx]['citation_questions'].get(cit_id, 0)
            
            # Track if citation checkbox is checked
            # Use selected_section_idx to ensure key matches validation function
            hover_checkbox_key = f'hover_checkbox_citation_eval_{report_idx}_{eval_task_num}_{model}_{selected_section_idx}_{cit_id}'
            if hover_checkbox_key not in st.session_state:
                st.session_state[hover_checkbox_key] = False
            
            # Show text with highlighted citation before checkbox
            st.markdown(f"I have moved my mouse over <span style='background-color: #FFFF00; padding: 2px 4px; border-radius: 3px;'>citation {cit_id}</span> to read the snippet", unsafe_allow_html=True)
            # Checkbox with key - Streamlit automatically manages the state
            checkbox_checked = st.checkbox(
                "✓ I have read the snippet",
                key=hover_checkbox_key
            )
            
            # Only show question and Likert scale if checkbox is checked
            if checkbox_checked:
                # Display question with larger font size (same as Report Overview Eval) - highlight Citation [X] in yellow
                st.markdown(f"<div style='font-size: 1.4em; font-weight: bold; margin-bottom: 15px; color: #2C5F8D;'><span style='background-color: #FFFF00; padding: 2px 4px; border-radius: 3px;'>Citation {cit_id}</span>: {SECTION_QUESTIONS['sec_cit']}</div>", unsafe_allow_html=True)
                
                # Render Likert scale with toggles
                cit_response = render_likert_scale(
                    key=cit_key,
                    current_value=cit_value,
                    on_change=citation_cit_callback,
                    on_change_args=(report_idx, model, cit_section_idx, cit_id, cit_key)
                )
                
                # Store the response (convert to string format for compatibility)
                if cit_response > 0:
                    st.session_state.section_questions[report_idx][model][cit_section_idx]['citation_questions'][cit_id] = str(cit_response)
                else:
                    st.session_state.section_questions[report_idx][model][cit_section_idx]['citation_questions'][cit_id] = 0
            else:
                # Show placeholder message
                st.markdown(f"<div style='color: #666; font-style: italic;'>Please check the box above to see the question for citation {cit_id}.</div>", unsafe_allow_html=True)
            st.markdown("---")

# Final Comments tab display
def show_final_comments():
    """Display the final comments tab content"""
    st.write("You have completed both reports. Please provide your final comments below.")

# Finished tab display
def show_finished_tab(report_num):
    """Display the finished tab content"""
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
    if report_num < num_reports:
        st.write(f"You have finished all Report {report_num} tasks. Please provide any comments below, then continue to Report {report_num + 1}.")
    else:
        st.write(f"You have finished all Report {num_reports} tasks. Please provide any comments below, then proceed to Final Comments.")

# Finished tab questions
def show_finished_questions(report_num):
    """Display questions/comments in the finished tab"""
    st.markdown(f"### Report {report_num} - Comments")
    st.markdown("**Optional Comments:**")
    comments_key = f'report{report_num}_comments'
    comments_input_key = f"report{report_num}_comments_input"
    comments = st.text_area(
        f"Any comments about Report {report_num}?",
        label_visibility='collapsed',
        value=st.session_state.get(comments_key, ''),
        height=100,
        key=comments_input_key
    )
    if comments:
        st.session_state[comments_key] = comments
    
    # Note: Navigation is handled by the Next button at the bottom (via handle_next_button)

# Final Comments questions
def show_final_comments_questions():
    """Display final comments questions"""
    st.markdown("### Final Comments")
    
    st.write("")
    st.markdown("### Paragraph Reading Experience Comments")
    st.markdown("<div style='font-size: 1.3em; margin-bottom: 10px;'>What information in the report display helps you decide to read or not read?</div>", unsafe_allow_html=True)
    paragraph_intent_comments = st.text_area(
        "Paragraph Reading Experience Comments",
        label_visibility='collapsed',
        value=st.session_state.get('paragraph_intent_comments', ''),
        height=100,
        key="paragraph_intent_comments_input"
    )
    if paragraph_intent_comments:
        st.session_state.paragraph_intent_comments = paragraph_intent_comments
    
    st.write("")
    st.markdown("### Citation Reading Experience Comments")
    st.markdown("<div style='font-size: 1.3em; margin-bottom: 10px;'>What information in the citation tooltips helps you decide to dive deeper into the citation or not?</div>", unsafe_allow_html=True)
    citation_intent_comments = st.text_area(
        "Citation Reading Experience Comments",
        label_visibility='collapsed',
        value=st.session_state.get('citation_intent_comments', ''),
        height=100,
        key="citation_intent_comments_input"
    )
    if citation_intent_comments:
        st.session_state.citation_intent_comments = citation_intent_comments
    
    st.write("")
    st.markdown("### Optional General Comments")
    final_general_comments = st.text_area(
        "Optional general comments",
        label_visibility='visible',
        value=st.session_state.get('final_general_comments', ''),
        height=100,
        key="final_general_comments_input"
    )
    if final_general_comments:
        st.session_state.final_general_comments = final_general_comments
    
    st.write("")
    st.markdown("### Completion Code")
    st.markdown("<div style='font-size: 1.1em; margin-bottom: 10px;'>The completion code will be shown after you hit Submit button.</div>", unsafe_allow_html=True)
    
    # Show toolbar for final save
    with st.container():
        toolbar()

# Save and Refresh buttons
def toolbar():
    # Check if we're in final comments - if so, show single Submit button
    if st.session_state.current_task == 'final_comments':
        # Check if already submitted
        is_submitted = st.session_state.get('is_annotated', False)
        
        # Show submit button (disabled if already submitted)
        submit_button = st.button(
            'Submit', 
            type='primary', 
            help='Submit your annotations.', 
            use_container_width=True,
            disabled=is_submitted
        )
        
        # Show thank you message persistently if submitted
        if is_submitted:
            st.markdown("""
            <div style='text-align: center; padding: 40px; background-color: #e8f5e9; border-radius: 10px; margin: 20px 0;'>
                <h1 style='color: #2e7d32; margin-bottom: 20px;'>🎉 Thank You! 🎉</h1>
                <p style='font-size: 1.2em; color: #1b5e20; margin-bottom: 10px;'><strong>Your annotation has been submitted successfully!</strong></p>
                <p style='font-size: 1.1em; color: #2e7d32; margin-top: 20px;'>We greatly appreciate your time and effort in completing this task.</p>
                <p style='font-size: 1.1em; color: #2e7d32; margin-top: 20px;'>Your contributions help us improve our research. Thank you!</p>
            </div>
            """, unsafe_allow_html=True)
        
        if submit_button and not is_submitted:
            save_to_file()
            st.session_state.save_status = "Your annotation has been submitted."
            
            # Check for incomplete answers (only check required questions)
            incomplete_items = []
            num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
            
            # Check section questions for all reports (report overview - all sections need sec_pit)
            if 'section_questions' in st.session_state and 'reports' in st.session_state:
                for report_idx in range(num_reports):
                    if report_idx < len(st.session_state.reports):
                        report_info = st.session_state.reports[report_idx]
                        model = report_info['model']
                        sections = report_info['generation'].get("response", {}).get("sections", [])
                        
                        # Check all sections have sec_pit answered (required for report overview)
                        if report_idx in st.session_state.section_questions and model in st.session_state.section_questions[report_idx]:
                            for section_idx in range(len(sections)):
                                if section_idx in st.session_state.section_questions[report_idx][model]:
                                    sec_data = st.session_state.section_questions[report_idx][model][section_idx]
                                    sec_pit = sec_data.get('sec_pit', 0)
                                    if sec_pit == 0 or str(sec_pit) in ["0", "Not Selected"]:
                                        incomplete_items.append(f'Report {report_idx+1} Section {section_idx+1}')
                        
                        # Check citation eval questions (only for selected citations in citation eval tasks)
                        # Determine number of citation evals for this report
                        num_available_sections = max(0, len(sections) - 1)
                        if len(sections) > 0:
                            intro_section = sections[0]
                            citations = intro_section.get("citations", [])
                            if len(citations) > 0:
                                num_available_sections += 1
                        num_citation_evals = min(2, num_available_sections) if num_available_sections > 0 else 0
                        
                        for eval_num in range(1, num_citation_evals + 1):
                            eval_citations_key = f'citation_eval_{report_idx}_{eval_num}_citations_{model}'
                            eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
                            
                            if eval_citations_key in st.session_state and eval_sections_key in st.session_state:
                                eval_citations = st.session_state[eval_citations_key]
                                eval_section_idx = st.session_state[eval_sections_key]
                                
                                if (report_idx in st.session_state.section_questions and 
                                    model in st.session_state.section_questions[report_idx] and
                                    eval_section_idx in st.session_state.section_questions[report_idx][model]):
                                    section_data = st.session_state.section_questions[report_idx][model][eval_section_idx]
                                    citation_questions = section_data.get('citation_questions', {})
                                    for cit_id in eval_citations:
                                        if cit_id not in citation_questions or str(citation_questions[cit_id]) in ["0", "Not Selected"]:
                                            incomplete_items.append(f'Report {report_idx+1} Citation Eval {eval_num} Citation {cit_id}')
            
            if incomplete_items:
                st.session_state.save_status = f"Submitted, but incomplete: {', '.join(incomplete_items)}"
                st.warning(f"⚠️ Submitted, but some items are incomplete: {', '.join(incomplete_items)}")
            else:
                st.session_state.save_status = "Your annotation has been submitted successfully!"
                st.balloons()
            
            st.session_state.incomplete_answers = incomplete_items
            st.session_state.is_annotated = True
            st.rerun()
    else:
        # Regular toolbar for other pages
        col_save, col_save_refresh, col_refresh = st.columns([0.33, 0.34, 0.33])

        with col_save:
            save_button = st.button('Save', type='primary', help='Save your work.', use_container_width=True)
        with col_save_refresh:
            claim_new = st.button('Save & Claim New', type='secondary',
                                  disabled=False if st.session_state.prev_annot_exists or st.session_state.is_annotated else True,
                                  help='Refresh the session to claim a new annotation.')
        with col_refresh:
            reset_button = st.button('Reset (no Save)', type='secondary',
                                     help='Refresh the session without saving.', use_container_width=True)
            if reset_button:
                reload()

        if save_button or claim_new:
            save_to_file()
            st.session_state.save_status = "Your annotation is saved."
        
        # Check for incomplete answers (only check required questions)
        incomplete_items = []
        num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
        
        # Check section questions for all reports (report overview - all sections need sec_pit)
        if 'section_questions' in st.session_state and 'reports' in st.session_state:
            for report_idx in range(num_reports):
                if report_idx < len(st.session_state.reports):
                    report_info = st.session_state.reports[report_idx]
                    model = report_info['model']
                    sections = report_info['generation'].get("response", {}).get("sections", [])
                    
                    # Check all sections have sec_pit answered (required for report overview)
                    if report_idx in st.session_state.section_questions and model in st.session_state.section_questions[report_idx]:
                        for section_idx in range(len(sections)):
                            if section_idx in st.session_state.section_questions[report_idx][model]:
                                sec_data = st.session_state.section_questions[report_idx][model][section_idx]
                                sec_pit = sec_data.get('sec_pit', 0)
                                if sec_pit == 0 or str(sec_pit) in ["0", "Not Selected"]:
                                    incomplete_items.append(f'Report {report_idx+1} Section {section_idx+1}')
                    
                    # Check citation eval questions (only for selected citations in citation eval tasks)
                    for eval_num in [1, 2]:
                        eval_citations_key = f'citation_eval_{report_idx}_{eval_num}_citations_{model}'
                        eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
                        
                        if eval_citations_key in st.session_state and eval_sections_key in st.session_state:
                            eval_citations = st.session_state[eval_citations_key]
                            eval_section_idx = st.session_state[eval_sections_key]
                            
                            if (report_idx in st.session_state.section_questions and 
                                model in st.session_state.section_questions[report_idx] and
                                eval_section_idx in st.session_state.section_questions[report_idx][model]):
                                
                                sec_data = st.session_state.section_questions[report_idx][model][eval_section_idx]
                                citation_questions = sec_data.get('citation_questions', {})
                                
                                for cit_id in eval_citations:
                                    cit_value = citation_questions.get(cit_id, 0)
                                    if cit_value == 0 or str(cit_value) in ["0", "Not Selected"]:
                                        incomplete_items.append(f'Report {report_idx+1} Citation Eval {eval_num} Citation {cit_id}')
        
        if len(incomplete_items) > 0:
            err = ', '.join(incomplete_items[:5])  # Show first 5
            if len(incomplete_items) > 5:
                err += f' and {len(incomplete_items) - 5} more'
            warning = st.warning(f'Annotation is saved. However the following are incomplete: {err}')
            time.sleep(10)
            warning.empty()
        else:
            success = st.success(st.session_state.save_status)
            time.sleep(1)
            success.empty()
            if claim_new:
                reload()


    st.session_state.save_status = ''
    st.session_state.incomplete_answers = []


# Display reports
def show_hyperlinked_summary(model_generation, model, report_idx, task_mode='overview', eval_task_num=None, current_citation_id=None):
    """
    Display reports with different modes:
    - task_mode='overview': Show all sections with grey citations
    - task_mode='citation_eval': Show only selected sections with highlighted citations
    - current_citation_id: When provided, only this citation will be highlighted (for one-at-a-time citation eval)
    """
    sections = model_generation["response"]["sections"]
    
    # Determine which sections to show
    if task_mode == 'citation_eval' and eval_task_num is not None:
        # Get the 1 section for this eval task (keyed by report_idx)
        # Ensure different sections for each eval task
        eval_sections_key = f'citation_eval_{report_idx}_{eval_task_num}_sections_{model}'
        if eval_sections_key in st.session_state:
            section_to_show = st.session_state[eval_sections_key]
        else:
            # Collect already selected sections for this report/model to avoid duplicates
            already_selected = []
            for prev_eval in range(1, eval_task_num):
                prev_key = f'citation_eval_{report_idx}_{prev_eval}_sections_{model}'
                if prev_key in st.session_state and st.session_state[prev_key] is not None:
                    already_selected.append(st.session_state[prev_key])
            
            section_to_show = get_user_section_for_citation_eval(
                st.session_state.username, len(sections), eval_task_num, already_selected, sections
            )
            st.session_state[eval_sections_key] = section_to_show
        
        # Get citations to highlight - always highlight only one citation at a time (the current one being evaluated)
        if current_citation_id is not None:
            # Only highlight the current citation being evaluated (one occurrence)
            highlighted_cit_ids = [current_citation_id]
        else:
            # If current_citation_id is None, get the first citation from the eval task
            # This ensures we always highlight only one citation at a time
            eval_citations_key = f'citation_eval_{report_idx}_{eval_task_num}_citations_{model}'
            if eval_citations_key in st.session_state:
                selected_citation_ids = st.session_state[eval_citations_key]
                if len(selected_citation_ids) > 0:
                    # Default to first citation if current_citation_id is not set
                    highlighted_cit_ids = [selected_citation_ids[0]]
                else:
                    highlighted_cit_ids = []
            else:
                # Citations not yet selected - initialize them
                all_citations = []
                if section_to_show is not None and section_to_show < len(sections):
                    section = sections[section_to_show]
                    citations = section.get("citations", [])
                    all_citations = [ref['id'] for ref in citations]
                unique_citations = list(set(all_citations))
                selected_citation_ids = get_user_citation_ids(
                    st.session_state.username, unique_citations, min(3, len(unique_citations)),
                    salt=f"_eval_{eval_task_num}_report_{report_idx}"
                )
                st.session_state[eval_citations_key] = selected_citation_ids
                # Highlight only the first citation
                if len(selected_citation_ids) > 0:
                    highlighted_cit_ids = [selected_citation_ids[0]]
                else:
                    highlighted_cit_ids = []
    else:
        # Overview mode: show all sections, no highlighting (grey citations)
        section_to_show = None  # Show all sections
        highlighted_cit_ids = []  # No highlighting in overview mode
    
    for section_idx, section in enumerate(sections):
        # Skip sections not selected for citation eval mode
        if task_mode == 'citation_eval' and section_to_show is not None and section_idx != section_to_show:
            continue
        title = section.get("title", None)
        tldr = section.get("tldr", None)
        
        # Create expander title
        if title is None:
            title = ' '.join(section["text"].strip().strip('#').strip().split(' ')[:3]) + '...'
        
        # Initialize section questions if not exists (using new structure)
        if report_idx not in st.session_state.section_questions:
            st.session_state.section_questions[report_idx] = {}
        if model not in st.session_state.section_questions[report_idx]:
            st.session_state.section_questions[report_idx][model] = {}
        if section_idx not in st.session_state.section_questions[report_idx][model]:
            st.session_state.section_questions[report_idx][model][section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
        
        # Determine if this is the current section (for both overview and citation eval modes)
        is_current_section = (task_mode == 'overview' and 
                             'current_section_idx' in st.session_state and 
                             section_idx == st.session_state.current_section_idx)
        
        # In citation eval mode, show sections directly without expanders
        # In overview mode, use expanders (expanded by default)
        if task_mode == 'citation_eval':
            # Display section title with "Section X:" prefix
            st.markdown(f"## Section {section_idx + 1}: {title}")
            # Display tldr if available and model is sqa_intent
            if tldr and model == 'sqa_intent':
                # Slightly different background color for System B intents
                st.markdown(f"<div style='background-color: #e8f4f8; padding: 10px; border-radius: 5px; margin-bottom: 10px;'><span style='color: #FFD700; font-size: 1.2em;'>💡</span> <strong>Intent:</strong> {tldr}</div>", unsafe_allow_html=True)
            section_container = st.container()
        else:
            # In overview mode, sections are NOT foldable (display directly), paragraphs are foldable
            # For System B (sqa_intent), show intent before section title
            if tldr and model == 'sqa_intent':
                st.markdown(f"<div style='background-color: #e8f4f8; padding: 10px; border-radius: 5px; margin-bottom: 10px;'><span style='color: #FFD700; font-size: 1.2em;'>💡</span> <strong>Intent:</strong> {tldr}</div>", unsafe_allow_html=True)
            # Highlight current section if it matches current_section_idx - use pointer and light blue box indicator
            if is_current_section:
                # Display section title with pointer and light blue box indicator for current section, with "Section X:" prefix
                st.markdown(f"<h3 style='font-size: 1.2em; margin-top: 0.5em; margin-bottom: 0.5em; padding: 8px; background-color: #ADD8E6; border-radius: 5px; border-left: 4px solid #4A90E2;'>👉 Section {section_idx + 1}: {title} (Current)</h3>", unsafe_allow_html=True)
            else:
                # Display section title with white box to indicate difference (not current), with "Section X:" prefix
                st.markdown(f"<h3 style='font-size: 1.2em; margin-top: 0.5em; margin-bottom: 0.5em; padding: 8px; background-color: #FFFFFF; border-radius: 5px; border-left: 4px solid #E0E0E0;'>Section {section_idx + 1}: {title}</h3>", unsafe_allow_html=True)
            section_container = st.container()
        
        # No visual container for sections - use separator lines instead
        
        with section_container:
            # Display tldr if available and model is sqa_intent (already shown outside expander for overview mode)
            # Only show here if we're in citation eval mode (already shown above)
            pass
            text_list = section['text'].split("\n")
            references = section["citations"]
            for ref in references:
                ref['snippets'] = [remove_url(snippet) for snippet in ref['snippets']]

            tables = {table['table_id']: table for table in section.get('tables',[])}

            text_i = 0
            par_counter = 0  # Counter for labeled paragraphs in this section
            for text in text_list:
                if text == '': continue
                if text.startswith("TABLE_"):
                    table = tables[text.strip()]
                    table_text = table['text']

                    if model == 'elicit':
                        items = get_pqa_citations(table_text)
                        for ref_string, item in items.items():
                            cite = item['paperTitle']

                            snippets = ""
                            for ref in references:
                                if cite == ref['id']:
                                    snippets = ' [...]<br>'.join(ref["snippets"]).replace('\n\n', '<br>')
                                    break


                            if snippets != "":
                                snippets = "<strong>SNIPPET:</strong> " + snippets

                            table_text = table_text.replace(
                                ref_string,
                                f'<span class="tooltip">({cite})<span class="tooltiptext">{snippets}</span></span>'
                            )
                    else:
                        for ref in references:
                            ref_id = ref['id']
                            # Use helper function to format snippets with 500 word limit and intent if applicable
                            snippets = format_snippets_for_tooltip(ref, model)

                            table_text = table_text.replace(
                                ref_id,
                                f'<span class="tooltip">{ref_id}<span class="tooltiptext">{snippets}</span></span>'
                            )

                    # Use container instead of expander (expanders can't be nested)
                    st.markdown(f"**TABLE: {table['title']}** 📊", unsafe_allow_html=True)
                    st.markdown(table_text, unsafe_allow_html=True)
                else:
                    replace_citations = []
                    if model == 'openai-dr':
                        for ref in references:
                            ref_id = f"[{ref['id']}]"

                            snippets = ' [...]<br>'.join(ref['snippets']).replace('\n\n', '<br>')
                            snippets = "<strong>SNIPPET:</strong> " + snippets

                            ref_title = ref.get('title', None)
                            start_idx = text.find(ref_id)
                            if start_idx > -1:
                                replacement = f'<span class="tooltip">{ref_id}<span class="tooltiptext">{snippets}</span></span>'
                                replace_citations.append((ref_id, start_idx, start_idx + len(ref_id) -1, replacement))


                    elif model == 'elicit':
                        items = get_pqa_citations(text)
                        for ref_string, item in items.items():
                            cite = item['paperTitle']
                            # ref_url = f"https://api.semanticscholar.org/CorpusID:{item['corpusId']}"

                            snippets = ''

                            for ref in references:
                                if cite == ref['id']:
                                    # ref_json = json.dumps({"snippets": ref["snippets"]}, indent=4)
                                    snippets = ' [...]<br>'.join(ref["snippets"]).replace('\n\n', '<br>')
                                    break

                            if snippets != '':
                                snippets = "<strong>SNIPPET:</strong> " + snippets

                            start_idx = text.find(ref_string)
                            if start_idx > -1:
                                if snippets != '':
                                    replacement = f'<span class="tooltip">({cite})<span class="tooltiptext">{snippets}</span></span>'
                                else:
                                    replacement = f'<span class="tooltip">({cite})<span class="tooltiptext">No Snippets Available</span></span>'
                                replace_citations.append((ref_string, start_idx, start_idx + len(ref_string), replacement))

                    elif model == 'perplexity':
                        # Perplexity uses format [[1]](#1) in text
                        for ref in references:
                            ref_id = ref['id']
                            ref_string = f"[[{ref_id}]](#{ref_id})"
                            
                            snippets = ' [...]<br>'.join(ref['snippets']).replace('\n\n', '<br>')
                            snippets = "<strong>SNIPPET:</strong> " + snippets
                            
                            start_idx = text.find(ref_string)
                            if start_idx > -1:
                                replacement = f'<span class="tooltip">{ref_string}<span class="tooltiptext">{snippets}</span></span>'
                                replace_citations.append((ref_string, start_idx, start_idx + len(ref_string) - 1, replacement))
                    
                    elif model == 'you':
                        for ref in references:
                            ref_id = ref["id"].strip('[]')
                            if 'metadata' in ref and ref['metadata']:
                                ref_url = ref["metadata"]["source"] if "source" in ref["metadata"] else ref["metadata"].get("url","")
                                ref_string = find_string_you(text, ref_id)
                            else:
                                ref_string, ref_url = find_string_you_type2(text, ref_id)

                            if ref_string is not None:
                                snippets = ' [...]<br>'.join(ref["snippets"]).replace('\n\n', '<br>')
                                start_idx = text.find(ref_string)
                                if start_idx > -1:
                                    replacement = f'<span class="tooltip">{ref_id}<span class="tooltiptext">{snippets}</span></span>'
                                    replace_citations.append((ref_string, start_idx, start_idx + len(ref_string) -1, replacement))
                    else:
                        # Use highlighted citations based on task mode
                        # In overview mode, no citations are highlighted (all grey)
                        # In citation_eval mode, only the selected citations are highlighted
                        highlight_cits = highlighted_cit_ids if task_mode == 'citation_eval' else []
                        replace_citations, text_without_intents = fill_references(text, references, model, highlight_cits)
                        # Use text_without_intents (with citation intents removed) for replacement
                        text = replace_text(text_without_intents, replace_citations, model)

                    # Handle markdown headers
                    if text.startswith("## ") or text.startswith("# "):
                        st.markdown(f'#{text}', unsafe_allow_html=True)
                    elif text.startswith("#"):
                        st.markdown(text, unsafe_allow_html=True)
                    else:
                        # Process all paragraphs the same way (including Introduction section)
                        text = text.lstrip('\n').strip(' ')
                        
                        # Skip empty text
                        if not text:
                            text_i += 1
                            continue
                        
                        # Skip paragraphs that start with "TLDR"
                        if text.upper().startswith('TLDR'):
                            text_i += 1
                            continue
                        
                        # Parse PIT intent from text if present (only for sqa_intent model)
                        # For regular sqa model, don't parse intent - just use text as-is
                        if model == 'sqa_intent':
                            cleaned_text, intent_type, intent_rationale = parse_pit_intent(text)
                            # Check if paragraph has PIT intent (bpit...epit)
                            has_pit_intent = intent_type is not None and intent_rationale is not None
                        else:
                            # For non-intent models (like 'sqa'), don't parse intent
                            cleaned_text = text
                            intent_type = None
                            intent_rationale = None
                            has_pit_intent = False
                        
                        if has_pit_intent:
                            # For paragraphs with PIT intent, show in styled div instead of expander (medium yellow background - between bright and muted)
                            intent_display = f"<div style='background-color: #FFF7E0; padding: 12px; border-radius: 6px; margin-bottom: 12px; border-left: 4px solid #F0D29B;'><span style='color: #856404; font-size: 1.1em;'>💡</span> <strong style='color: #856404;'>Paragraph Intent:</strong> <span style='color: #856404;'>[{intent_type}] {intent_rationale}</span></div>"
                            st.markdown(intent_display, unsafe_allow_html=True)
                            
                            # Display the cleaned text (without intent tags) in a regular container
                            col_par1, col_par2 = st.columns([0.05, 0.95])
                            with col_par1:
                                # Still show paragraph label if applicable
                                def should_show_paragraph_label():
                                    if len(cleaned_text) < 5:
                                        return False
                                    elif model == 'perplexity':
                                        return True
                                    else:
                                        if ((cleaned_text[0].isupper() and cleaned_text[1].islower()) or cleaned_text.startswith('A ')) or (cleaned_text[0].isnumeric() and cleaned_text[1] in [' ', '.']) or (cleaned_text[0] in ['-', '*'] and cleaned_text[1] == ' ') or (cleaned_text[0:2] == '**' and len(cleaned_text.split())>5):
                                            return True
                                    return False
                                
                                if should_show_paragraph_label():
                                    par_counter += 1
                                    st.markdown(f"**p{par_counter}**", unsafe_allow_html=True)
                            with col_par2:
                                st.markdown(cleaned_text, unsafe_allow_html=True)
                        else:
                            # For paragraphs without PIT intent
                            def should_show_paragraph_label():
                                if len(cleaned_text) < 5:
                                    return False
                                elif model == 'perplexity':
                                    return True
                                else:
                                    if ((cleaned_text[0].isupper() and cleaned_text[1].islower()) or cleaned_text.startswith('A ')) or (cleaned_text[0].isnumeric() and cleaned_text[1] in [' ', '.']) or (cleaned_text[0] in ['-', '*'] and cleaned_text[1] == ' ') or (cleaned_text[0:2] == '**' and len(cleaned_text.split())>5):
                                        return True
                                return False
                            
                            # In citation eval mode, show text directly without expander
                            if task_mode == 'citation_eval':
                                col_par1, col_par2 = st.columns([0.05, 0.95])
                                with col_par1:
                                    if should_show_paragraph_label():
                                        par_counter += 1
                                        st.markdown(f"**p{par_counter}**", unsafe_allow_html=True)
                                with col_par2:
                                    st.markdown(cleaned_text, unsafe_allow_html=True)
                            else:
                                # In overview mode, paragraphs are foldable (now that sections are not expanders)
                                # Get first sentence for expander title
                                first_sentence = get_first_sentence(cleaned_text)
                                
                                # Display paragraph in foldable expander
                                if should_show_paragraph_label():
                                    par_counter += 1
                                    para_title = f"p{par_counter}: {first_sentence}"
                                else:
                                    para_title = first_sentence
                                
                                # Use expander for paragraphs (now safe since sections are not expanders)
                                with st.expander(para_title, expanded=False):
                                    col_par1, col_par2 = st.columns([0.05, 0.95])
                                    with col_par1:
                                        if should_show_paragraph_label():
                                            st.markdown(f"**p{par_counter}**", unsafe_allow_html=True)
                                    with col_par2:
                                        st.markdown(cleaned_text, unsafe_allow_html=True)
                    text_i += 1

            if model.startswith('sqa'):
                table = section.get('table')
                if table:
                    text = table['text']
                    table_text_header = text.split('\n')[0:2]
                    table_text_body = text.split('\n')[2:]
                    table_text_body_updated = []

                    for line in table_text_body:
                        line_updated= []
                        for cell in line.split('|'):
                            cell = cell.strip()
                            if cell == '':
                                line_updated.append(cell)
                            elif not cell.startswith('{'):
                                line_updated.append(cell)
                            else:
                                c = ast.literal_eval(cell)
                                if c['text'] == '':
                                    line_updated.append(c['text'])
                                else:
                                    ref_url = f"{S2_URL}{c['corpus_id']}"
                                    # For table citations, show first snippet only and include intent if applicable
                                    all_snippets = c.get("snippets", [])
                                    if all_snippets:
                                        snippets_text = all_snippets[0].replace('\n\n', '<br>')
                                    else:
                                        snippets_text = ""
                                    
                                    # Check for intent in sqa_intent tables
                                    intent_html = ""
                                    if model == 'sqa_intent' and 'intent' in c and c['intent']:
                                        intent_html = f"<span style='color: #FFD700; font-size: 1.2em;'>💡</span> <strong>INTENT:</strong> {c['intent']}<br><br>"
                                    
                                    formatted_snippets = intent_html + "<strong>SNIPPET:</strong> " + remove_url(snippets_text)
                                    c_text = f'<span class="tooltip">{c["text"]}<span class="tooltiptext">{formatted_snippets}</span></span> '
                                    line_updated.append(c_text)

                        table_text_body_updated.append('|'.join(line_updated))

                    markuptable = '\n'.join(table_text_header) + '\n' + '\n'.join(table_text_body_updated)
                    # Use container instead of expander (expanders can't be nested)
                    st.markdown(f"**TABLE: {table['title']}** 📊", unsafe_allow_html=True)
                    st.markdown(markuptable, unsafe_allow_html=True)
            
            # Add separator line after each section (only for overview mode)
            if task_mode == 'overview':
                # Blue separator line for current section, grey for others
                if is_current_section:
                    st.markdown("<hr style='border: none; border-top: 3px solid #4A90E2; margin: 20px 0;'>", unsafe_allow_html=True)
                else:
                    st.markdown("<hr style='border: none; border-top: 2px solid #E0E0E0; margin: 20px 0;'>", unsafe_allow_html=True)
            
    if DEBUG:
        st.write('---')
        st.markdown('## DEBUG precision checkboxes')
        st.write([x for x in st.session_state if x.startswith(f'{model.replace(".","-")}-s')])

def remove_url(snippet):
    return re.sub(r'http\S+','(url)', snippet)

def parse_pit_intent(text):
    """
    Parse <bpit>[PIT-Type] rationale<epit> from text.
    Returns (cleaned_text, intent_type, intent_rationale) or (text, None, None) if no intent found.
    """
    # Pattern to match <bpit>[PIT-Type] rationale<epit>
    pattern = r'<bpit>\[([^\]]+)\]\s*(.+?)<epit>'
    match = re.search(pattern, text, re.DOTALL)
    if match:
        intent_type = match.group(1).strip()
        intent_rationale = match.group(2).strip()
        # Remove the intent tag from the text
        cleaned_text = re.sub(pattern, '', text, flags=re.DOTALL).strip()
        return cleaned_text, intent_type, intent_rationale
    return text, None, None

def parse_citation_intents(text, references):
    """
    Parse <bcit> [CIT-Type] rationale <ecit> from text and map to following citations.
    Returns (cleaned_text, citation_intents_dict) where citation_intents_dict maps citation_id -> (intent_type, intent_rationale)
    """
    citation_intents = {}  # Maps citation_id -> (intent_type, intent_rationale)
    
    # Pattern to match <bcit> [CIT-Type] rationale <ecit>
    pattern = r'<bcit>\s*\[([^\]]+)\]\s*(.+?)\s*<ecit>'
    
    # Find all citation intents
    matches = list(re.finditer(pattern, text, re.DOTALL))
    
    # For each intent found, find all citations that follow it (within a reasonable distance)
    for match in matches:
        intent_type = match.group(1).strip()
        intent_rationale = match.group(2).strip()
        intent_end_pos = match.end()
        
        # Find all citations that appear after this intent (within 200 chars)
        # This handles cases where one intent applies to multiple citations like [1][2]
        text_after_intent = text[intent_end_pos:intent_end_pos + 200]  # Look ahead 200 chars
        
        # Find all citation IDs that appear in the text after the intent
        # Sort by position to get them in order
        found_citations = []
        for ref in references:
            ref_id = ref['id']
            cit_pos = text_after_intent.find(ref_id)
            if cit_pos != -1:
                found_citations.append((cit_pos, ref_id))
        
        # Sort by position and map all citations found to this intent
        found_citations.sort(key=lambda x: x[0])
        for _, ref_id in found_citations:
            # Only map if not already mapped (first intent wins)
            if ref_id not in citation_intents:
                citation_intents[ref_id] = (intent_type, intent_rationale)
    
    # Remove all citation intent tags from the text
    cleaned_text = re.sub(pattern, '', text, flags=re.DOTALL)
    
    return cleaned_text, citation_intents

def get_first_sentence(text):
    """Extract first sentence from text for use as expander title"""
    # Remove markdown formatting
    clean_text = re.sub(r'\*\*([^*]+)\*\*', r'\1', text)
    clean_text = re.sub(r'#+\s*', '', clean_text)
    clean_text = clean_text.strip()
    
    # Find first sentence (ending with . ! ? or newline)
    match = re.search(r'^([^.!?\n]+[.!?])', clean_text)
    if match:
        first_sent = match.group(1).strip()
        # Limit length for title
        if len(first_sent) > 100:
            first_sent = first_sent[:97] + "..."
        return first_sent
    # Fallback: first 100 characters
    if len(clean_text) > 100:
        return clean_text[:97] + "..."
    return clean_text if clean_text else "Paragraph"

def format_snippets_for_tooltip(ref, model, citation_intent=None):
    """
    Format snippets for tooltip display, showing only the first snippet and including intent if present.
    citation_intent: tuple of (intent_type, intent_rationale) if citation intent is present
    Returns formatted HTML string.
    """
    # Get first snippet only
    all_snippets = ref.get('snippets', [])
    if all_snippets:
        snippets_text = all_snippets[0].replace('\n\n', '<br>')
    else:
        snippets_text = ""
    
    # Build intent HTML
    intent_html = ""
    
    # Add citation intent if present (from <bcit> tags)
    if citation_intent:
        intent_type, intent_rationale = citation_intent
        # Use session state colors if available, otherwise use defaults (gold background, black text)
        text_color = st.session_state.get('citation_intent_text_color', '#000000')
        bg_color = st.session_state.get('citation_intent_bg_color', '#FFD700')
        intent_html += f"<span style='color: {text_color}; background-color: {bg_color}; padding: 2px 4px; border-radius: 3px;'><span style='font-size: 1.1em;'>💡</span> <strong>Citation Intent:</strong> [{intent_type}] {intent_rationale}</span><br><br>"
    
    # For sqa_intent, check if intent is present in ref data and show it before snippets
    if model == 'sqa_intent' and 'intent' in ref and ref['intent']:
        intent_html += f"<span style='color: #FFD700; font-size: 1.2em;'>💡</span> <strong>INTENT:</strong> {ref['intent']}<br><br>"
    
    return intent_html + "<strong>SNIPPET:</strong> " + snippets_text

def replace_text(text, replacements_list, model):
    # (ref_string, start_idx, start_idx + len(ref_string) - 1, replacement, occurrence_num)
    # Handle both old format (4 items) and new format (5 items with occurrence_num)
    replacements_list.sort(key=lambda x: x[1], reverse=True)

    # Apply replacements from end to beginning
    result = text
    for item in replacements_list:
        if len(item) == 5:
            _, start_idx, end_idx, replacement_text, _ = item
        else:
            _, start_idx, end_idx, replacement_text = item
        result = result[:start_idx] + replacement_text + result[end_idx:]

    return result


def fill_references(text,references,model,highlighted_cit_ids=None):
    if highlighted_cit_ids is None:
        highlighted_cit_ids = []
    
    # First, parse citation intents from the text and remove them (only for sqa_intent model)
    if model == 'sqa_intent':
        text_without_intents, citation_intents = parse_citation_intents(text, references)
    else:
        # For non-intent models, don't parse citation intents
        text_without_intents = text
        citation_intents = {}
    
    replace_citations = []
    # Track which citation IDs have already had their first occurrence highlighted
    # This ensures only ONE occurrence per citation ID is highlighted
    highlighted_first_occurrence = set()
    
    for ref in references:
        ref_id = ref['id']
        citation = ref_id
        ref_title= ref.get('title', None)

        if model == 'qwen-sqa':
            seg = ref_id.split('|')
            corpus_id = seg[0].lstrip('[').strip()
            citation = f'({seg[1]}, {seg[2]})'
            ref_title = None

        # Get citation intent for this citation if present
        citation_intent = citation_intents.get(ref_id, None)
        snippets = format_snippets_for_tooltip(ref, model, citation_intent)
        title_string = ""  # Remove Title display

        # Check if this citation ID should be highlighted
        should_highlight_this_id = ref_id in highlighted_cit_ids
        # Check if we've already highlighted the first occurrence of this citation ID
        already_highlighted = ref_id in highlighted_first_occurrence

        # Find all occurrences of this citation ID in the text (use text_without_intents)
        start_idx = 0
        occurrence_num = 0
        
        while True:
            start_idx = text_without_intents.find(ref_id, start_idx)
            if start_idx == -1:
                break
            
            occurrence_num += 1
            is_first_occurrence = occurrence_num == 1
            
            # Only highlight if:
            # 1. This citation ID is in the highlighted list
            # 2. This is the first occurrence we've found
            # 3. We haven't already highlighted this citation ID
            should_highlight = should_highlight_this_id and is_first_occurrence and not already_highlighted
            
            if should_highlight:
                # Mark this citation ID as having its first occurrence highlighted
                highlighted_first_occurrence.add(ref_id)
                # Highlighted citation - use yellow background
                replacement = f'<span class="tooltip" style="background-color: #FFFF00; padding: 2px 4px; border-radius: 3px;">{citation}<span class="tooltiptext">{snippets}</span></span>'
            else:
                # Regular citation - use grey background
                replacement = f'<span class="tooltip" style="background-color: #D3D3D3; padding: 2px 4px; border-radius: 3px;">{citation}<span class="tooltiptext">{snippets}</span></span>'

            replace_citations.append((ref_id, start_idx, start_idx + len(ref_id), replacement, occurrence_num))
            start_idx = start_idx + len(ref_id)
    
    return replace_citations, text_without_intents


# Callback for the Precision checkboxes
def relevant_par_selection_callback(model, par_id):
    st.session_state.precision_checkboxes[model][par_id] = st.session_state[par_id]

# You.com specific string manipulation
def find_string_you(text, ref_id):
    try:
        s = f"[[{ref_id}]]"
        start = text.index(s)
        end = start + len(s)
    except:
        try:
            s = f"[{ref_id}]"
            start = text.index(s)
            end = start + len(s)
        except:
            try:
                s = f"({ref_id})"
                start = text.index(s)
                end = start + len(s)
            except:
                return None

    return text[start:end]

# You.com being annoying
def find_string_you_type2(text, ref_id):
    s = f"[[{ref_id}]]("
    start = text.index(s)
    end = text.find(")", start) + 1
    return text[start:end], text[start + len(s):end - 1]

# PQA specific string manipulation
def get_pqa_citations(text):
    l_restored = ['<Paper' + segment for segment in text.split('<Paper')[1:]]
    split2 = []
    for element in l_restored:
        if "</Paper>" in element:
            s = element.split('</Paper>')
            r = [seg + '</Paper>' for seg in s[:-1]]
            split2.extend(r)

    save = {}
    for citation in split2:
        if '<Paper' not in citation:
            continue

        segs = citation.split('"')
        for i, s in enumerate(segs):
            if 'paperTitle=' in s:
                papertitle = segs[i + 1]
            if 'corpusId=' in s:
                corpusid = segs[i + 1]

        save[''.join(citation)] = {'corpusId': corpusid, 'paperTitle': papertitle}

    return save

# save to file
def save_to_file():
    pc = {}

    # Ensure precision_checkboxes is a dict (handle case where it might be loaded as something else)
    if 'precision_checkboxes' not in st.session_state:
        st.session_state.precision_checkboxes = {}
    elif not isinstance(st.session_state.precision_checkboxes, dict):
        # If it's not a dict (e.g., loaded as a float from old data), initialize as empty dict
        st.session_state.precision_checkboxes = {}
    
    for model in st.session_state.precision_checkboxes:
        pc[model] = {}
        for par_id in st.session_state:
            if par_id.startswith(f'{model.replace(".", "-")}-s'):
                pc[model][par_id] = st.session_state.precision_checkboxes[model].get(par_id,False)



    # Collect all report comments (flexible number of reports)
    report_comments = {}
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
    for i in range(1, num_reports + 1):
        report_comments[f'report{i}_comments'] = st.session_state.get(f'report{i}_comments', '')
    
    # Save reports info (which questions were shown)
    reports_info = []
    if 'reports' in st.session_state:
        for report_info in st.session_state.reports:
            reports_info.append({
                'system': report_info['system'],
                'model': report_info['model'],
                'question_index': report_info['question_index'],
                'question': report_info['question']
            })
    
    # Reorganize section_questions by report number and task type
    # Structure: {"report_1": {"model": "xxx", "report_overview": {sec1: {...}, ...}, "citation_eval_1": {...}, ...}}
    organized_reports = {}
    num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
    
    if 'section_questions' in st.session_state:
        for report_idx in range(num_reports):
            report_num = report_idx + 1
            report_key = f'report_{report_num}'
            
            if report_idx < len(st.session_state.reports):
                report_info = st.session_state.reports[report_idx]
                model = report_info['model']
                sections = report_info['generation'].get("response", {}).get("sections", [])
                
                # Determine number of citation evals for this report
                num_available_sections = max(0, len(sections) - 1)
                if len(sections) > 0:
                    intro_section = sections[0]
                    citations = intro_section.get("citations", [])
                    if len(citations) > 0:
                        num_available_sections += 1
                num_citation_evals = min(2, num_available_sections) if num_available_sections > 0 else 0
                
                organized_reports[report_key] = {
                    'model': model,
                    'report_overview': {}
                }
                
                # Add citation eval keys dynamically
                for eval_num in range(1, num_citation_evals + 1):
                    organized_reports[report_key][f'citation_eval_{eval_num}'] = {}
                
                # Organize section questions by task type
                if report_idx in st.session_state.section_questions and model in st.session_state.section_questions[report_idx]:
                    # First, collect all report overview questions (sec_pit for all sections)
                    for section_idx in range(len(sections)):
                        if section_idx in st.session_state.section_questions[report_idx][model]:
                            section_data = st.session_state.section_questions[report_idx][model][section_idx]
                            if 'sec_pit' in section_data:
                                organized_reports[report_key]['report_overview'][f'sec_{section_idx + 1}'] = {
                                    'sec_pit': section_data.get('sec_pit', 0)
                                }
                    
                    # Then, organize citation questions by citation eval task
                    for eval_num in range(1, num_citation_evals + 1):
                        eval_citations_key = f'citation_eval_{report_idx}_{eval_num}_citations_{model}'
                        eval_sections_key = f'citation_eval_{report_idx}_{eval_num}_sections_{model}'
                        
                        if eval_citations_key in st.session_state and eval_sections_key in st.session_state:
                            eval_citations = st.session_state[eval_citations_key]
                            eval_section_idx = st.session_state[eval_sections_key]
                            
                            if (eval_section_idx is not None and 
                                eval_section_idx in st.session_state.section_questions[report_idx][model]):
                                section_data = st.session_state.section_questions[report_idx][model][eval_section_idx]
                                citation_questions = section_data.get('citation_questions', {})
                                
                                # Collect citation questions for this eval task
                                eval_cit_questions = {}
                                for cit_id in eval_citations:
                                    if cit_id in citation_questions:
                                        eval_cit_questions[cit_id] = citation_questions[cit_id]
                                
                                if eval_cit_questions:
                                    organized_reports[report_key][f'citation_eval_{eval_num}'] = {
                                        'section_idx': eval_section_idx,
                                        'section_num': eval_section_idx + 1,
                                        'citations': eval_cit_questions
                                    }
    
    annotation = {
        'question': st.session_state.question,
        'instance_id': st.session_state.instance_id,
        'annotator': st.session_state.username,
        'models': st.session_state.models,
        'reports': reports_info,  # Save which reports were shown
        'annotations': organized_reports,  # Organized by report and task type
        'paragraph_reading_comments': st.session_state.get('paragraph_intent_comments', ''),
        'citation_reading_comments': st.session_state.get('citation_intent_comments', ''),
        'final_general_comments': st.session_state.get('final_general_comments', ''),
        'completion_code': st.session_state.get('completion_code', ''),
        **report_comments,  # Include all report comments (flexible number)
        'current_report': st.session_state.current_report,
        'current_task': st.session_state.current_task,
        'date': datetime.now().isoformat(),
    }
    
    # Keep old structure for backward compatibility (can be removed later)
    annotation['section_questions'] = st.session_state.section_questions
    annotation['selected_sections'] = st.session_state.selected_sections
    annotation['highlighted_citations'] = st.session_state.highlighted_citations

    st.session_state.is_annotated = True

    # Ensure directory exists
    os.makedirs(os.path.dirname(st.session_state.annotation_file), exist_ok=True)

    with open(st.session_state.annotation_file, 'a') as f:
        f.write(json.dumps(annotation) + '\n')

# Oh so many session states!
def load_session_state():
    if "logged_in" not in st.session_state:
        # Annotation metadata
        st.session_state.logged_in = False
        st.session_state.username = ""
        st.session_state.annotation_file = ""

        # Input related
        st.session_state.instance_id = ""
        st.session_state.question = ""
        st.session_state.generations = []
        st.session_state.models = []

        # Set at log in.
        # st.session_state.preferred_ranking =  {}
        # st.session_state.citation_precision = {}
        # st.session_state.citation_recall = {}
        # st.session_state.rubric_comments = ""
        # st.session_state.precision_checkboxes = {}

        # Housekeeping
        st.session_state.prev_annot_exists = False
        st.session_state.save_status = ""
        st.session_state.incomplete_answers = []
        st.session_state.is_annotated = False
        st.session_state.sidebar_state = 'collapsed'
        st.session_state.instructions_read = False
        
        # Citation intent color controls
        if 'citation_intent_text_color' not in st.session_state:
            st.session_state.citation_intent_text_color = '#000000'  # Black text for gold background
        if 'citation_intent_bg_color' not in st.session_state:
            st.session_state.citation_intent_bg_color = '#FFD700'  # Gold background


@st.cache_data
def load_model_report(fin):
    content = json.load(fin)
    return {item['question']:item for item in content}

@st.cache_data
def load_model_report_by_index(file_path, index):
    """Load a specific report by index (0-based) from a JSON file"""
    with open(file_path, 'r') as fin:
        content = json.load(fin)
        if isinstance(content, list) and 0 <= index < len(content):
            return content[index]
        return None


def login():
    df = pd.read_json(MASTER_DATA, lines=True)

    df2 = df[df.annotators.map(lambda x: st.session_state.username in x)].copy()

    if len(df2) == 0:
        # Check if user is in prolific_users list
        if st.session_state.username in prolific_users:
            # Allow prolific users to login even if not in annotators list
            # Find any instance that has reports (we'll use the first one)
            df2 = df.copy()
            if len(df2) == 0:
                return False
        else:
            return False
    
    # Determine if this is a prolific user - if so, use different model report mappings
    is_prolific_user = st.session_state.username in prolific_users
    
    # Use appropriate model report mappings based on user type
    if is_prolific_user:
        # Use user-specific model report mappings for prolific users
        user_model_mappings = {
            'sqa': MODEL_GENERATIONS_PATH + 'sqa-user.json',
            'sqa_intent': MODEL_GENERATIONS_PATH + 'sqa-intent-user.json',
        }
    else:
        # Use standard model report mappings
        user_model_mappings = MODEL_REPORT_MAPPINGS
    
    # Load data for this user
    st.session_state.instance_id = int(df2.iloc[0].instance_id)
    # Get question from data file for lookup
    question_lookup = df2.iloc[0]['question']
    st.session_state.question = question_lookup  # Main question for the task
    
    # Parse reports array (e.g., ["SQA-3", "Intent-2", "SQA-4", "Intent-5"])
    reports_specs = df2.iloc[0].get('reports', [])
    if not reports_specs or len(reports_specs) == 0:
        st.error(f"Expected at least 1 report, got {len(reports_specs) if reports_specs else 0}")
        return False
    
    # Load reports based on the reports array (flexible number)
    st.session_state.reports = []  # List of report dicts: [{'system': 'sqa', 'model': 'sqa', 'question_index': 2, 'generation': {...}, 'question': '...'}, ...]
    st.session_state.models = []  # List of unique models used
    
    for report_spec in reports_specs:
        # Parse spec like "SQA-3" or "Intent-2"
        if report_spec.startswith('SQA-'):
            system = 'sqa'
            model = 'sqa'
            question_index = int(report_spec.split('-')[1]) - 1  # Convert to 0-based index
        elif report_spec.startswith('Intent-'):
            system = 'sqa_intent'
            model = 'sqa_intent'
            question_index = int(report_spec.split('-')[1]) - 1  # Convert to 0-based index
        else:
            st.error(f"Unknown report spec format: {report_spec}")
            return False
        
        # Load the report from the appropriate JSON file (use user-specific mappings if prolific user)
        if model not in user_model_mappings:
            st.error(f"Model {model} not found in model report mappings")
            return False
        
        generation = load_model_report_by_index(user_model_mappings[model], question_index)
        if generation is None:
            st.error(f"Could not load report {report_spec} (index {question_index}) from {model}")
            return False
        
        report_question = generation.get('question', '')
        
        # Store report info
        report_info = {
            'system': system,
            'model': model,
            'question_index': question_index,
            'generation': generation,
            'question': report_question
        }
        st.session_state.reports.append(report_info)
        
        # Track unique models
        if model not in st.session_state.models:
            st.session_state.models.append(model)
    
    # Validate that the number of reports loaded matches the number in MASTER_DATA
    num_reports_loaded = len(st.session_state.reports)
    num_reports_in_data = len(reports_specs)
    if num_reports_loaded != num_reports_in_data:
        st.error(f"Mismatch: Expected {num_reports_in_data} reports from MASTER_DATA, but loaded {num_reports_loaded} reports")
        return False
    
    # For backward compatibility, also set generations (but we'll use reports primarily)
    st.session_state.generations = [r['generation'] for r in st.session_state.reports]

    st.session_state.preferred_ranking = {'A': 0, 'B': 0}
    st.session_state.cit = {'A': 0, 'B': 0}
    st.session_state.pit = {'A': 0, 'B': 0}
    st.session_state.precision_checkboxes = {'sqa': {}, 'sqa_intent': {}}
    st.session_state.rubric_comments = ""
    st.session_state.citation_comments = ""
    st.session_state.section_comments = ""
    st.session_state.overall_comments = ""
    # Initialize report comments dynamically based on number of reports
    num_reports = len(st.session_state.reports)
    for i in range(1, num_reports + 1):
        st.session_state[f'report{i}_comments'] = ""
    st.session_state.paragraph_intent_comments = ""
    st.session_state.citation_intent_comments = ""
    st.session_state.final_general_comments = ""
    st.session_state.completion_code = ""
    st.session_state.current_report = 1  # 1-based, starts at 1
    st.session_state.current_task = 'overview'
    
    # Initialize section questions for all reports (flexible number)
    # Structure: {report_idx: {model: {section_idx: {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}}}}
    st.session_state.section_questions = {}
    # Initialize selected sections and highlighted citations for each report
    st.session_state.selected_sections = {}  # {report_idx: {model: section_idx}}
    st.session_state.highlighted_citations = {}  # {report_idx: {model: [cit_ids]}}
    
    # Initialize section questions for each report (flexible number)
    for report_idx in range(num_reports):  # 0-based index for reports
        report_info = st.session_state.reports[report_idx]
        model = report_info['model']
        generation = report_info['generation']
        
        # Initialize structure for this report
        if report_idx not in st.session_state.section_questions:
            st.session_state.section_questions[report_idx] = {}
        if report_idx not in st.session_state.selected_sections:
            st.session_state.selected_sections[report_idx] = {}
        if report_idx not in st.session_state.highlighted_citations:
            st.session_state.highlighted_citations[report_idx] = {}
        
        st.session_state.section_questions[report_idx][model] = {}
        
        # Initialize for all sections in this report
        sections = generation.get("response", {}).get("sections", [])
        for section_idx in range(len(sections)):
            st.session_state.section_questions[report_idx][model][section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
        
        # Calculate selected section index for this report
        selected_section_idx = None
        if len(sections) > 2:
            # Select from sections 2 onwards (skip sections 0, 1)
            selected_section_idx = get_user_section_index(st.session_state.username, len(sections), min_section=2)
        elif len(sections) > 1:
            # Fallback: if only 2 sections, use section 1
            selected_section_idx = 1
        else:
            selected_section_idx = 0
        
        # Use the selected section index
        if selected_section_idx is not None and selected_section_idx < len(sections):
            st.session_state.selected_sections[report_idx][model] = selected_section_idx
            
            # Deterministically select 3 citations from the selected section to highlight
            selected_section = sections[selected_section_idx]
            citations = selected_section.get("citations", [])
            if len(citations) > 0:
                # Select up to 3 citations deterministically
                num_to_highlight = min(3, len(citations))
                citation_id_list = [ref['id'] for ref in citations]
                highlighted_cit_ids = get_user_citation_ids(st.session_state.username, citation_id_list, num_to_highlight)
                st.session_state.highlighted_citations[report_idx][model] = highlighted_cit_ids
            else:
                st.session_state.highlighted_citations[report_idx][model] = []
        else:
            # Fallback: if section index is invalid, use last available section
            if len(sections) > 0:
                fallback_idx = min(selected_section_idx if selected_section_idx is not None else len(sections) - 1, len(sections) - 1)
                st.session_state.selected_sections[report_idx][model] = fallback_idx
                st.session_state.highlighted_citations[report_idx][model] = []
            else:
                st.session_state.selected_sections[report_idx][model] = 0
                st.session_state.highlighted_citations[report_idx][model] = []

        # Check for existing annotation
        if not os.path.isdir(ANNOTATIONS_DIR):
            os.mkdir(ANNOTATIONS_DIR)

        st.session_state.annotation_file = os.path.join(ANNOTATIONS_DIR, f"{st.session_state.username}.jsonl")
        
        # Check if annotation file exists and is >1kb (indicating previous submission)
        if os.path.exists(st.session_state.annotation_file):
            file_size = os.path.getsize(st.session_state.annotation_file)
            if file_size > 1024:  # >1kb
                st.session_state.show_resubmission_warning = True
        else:
            # Make sure the directory exists
            os.makedirs(os.path.dirname(st.session_state.annotation_file), exist_ok=True)
            with open(st.session_state.annotation_file, 'w') as _:
                pass
        
        if os.path.exists(st.session_state.annotation_file):
            # Check for previous annotations
            try:
                df3 = pd.read_json(st.session_state.annotation_file, lines=True, convert_dates=['date'])
                if len(df3) > 0:
                    matches = df3.loc[(df3.instance_id == st.session_state.instance_id)]
                    prev = matches.sort_values('date', ascending=False).iloc[0].to_dict()  # get the latest

                    st.session_state.preferred_ranking = prev.get('preferred_ranking', {'A': 0, 'B': 0})
                    st.session_state.cit = prev.get('cit', {'A': 0, 'B': 0})
                    st.session_state.pit = prev.get('pit', {'A': 0, 'B': 0})
                    st.session_state.rubric_comments = prev.get('rubric_comments', '')
                    st.session_state.citation_comments = prev.get('citation_comments', '')
                    st.session_state.section_comments = prev.get('section_comments', '')
                    st.session_state.overall_comments = prev.get('overall_comments', '')
                    # Ensure precision_checkboxes is a dict
                    loaded_precision_checkboxes = prev.get('precision_checkboxes', {})
                    if isinstance(loaded_precision_checkboxes, dict):
                        st.session_state.precision_checkboxes = loaded_precision_checkboxes
                    else:
                        # If loaded value is not a dict (e.g., old data format), initialize as empty dict
                        st.session_state.precision_checkboxes = {}
                    # Load all report comments (flexible number)
                    num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
                    for i in range(1, num_reports + 1):
                        st.session_state[f'report{i}_comments'] = prev.get(f'report{i}_comments', '')
                    st.session_state.paragraph_intent_comments = prev.get('paragraph_intent_comments', '')
                    st.session_state.citation_intent_comments = prev.get('citation_intent_comments', '')
                    st.session_state.final_general_comments = prev.get('final_general_comments', '')
                    st.session_state.completion_code = prev.get('completion_code', '')
                    st.session_state.current_report = prev.get('current_report', 1)
                    st.session_state.current_task = prev.get('current_task', 'overview')
                    
                    # Load selected sections and highlighted citations
                    st.session_state.selected_sections = prev.get('selected_sections', {})
                    st.session_state.highlighted_citations = prev.get('highlighted_citations', {})
                    
                    # If not found in previous annotation, initialize them (for backward compatibility)
                    # Check if using old format (model -> section_idx) or new format (report_idx -> model -> section_idx)
                    needs_migration = False
                    if st.session_state.selected_sections:
                        # Check if it's old format (keys are model names) or new format (keys are report indices)
                        first_key = list(st.session_state.selected_sections.keys())[0]
                        if isinstance(first_key, str) and first_key in st.session_state.models:
                            needs_migration = True
                    
                    if needs_migration or not st.session_state.selected_sections or not st.session_state.highlighted_citations:
                        # Migrate from old format or initialize fresh
                        if needs_migration:
                            # Migrate old format to new format
                            old_selected_sections = st.session_state.selected_sections.copy()
                            old_highlighted_citations = st.session_state.highlighted_citations.copy()
                            st.session_state.selected_sections = {}
                            st.session_state.highlighted_citations = {}
                            
                            # Map old format to new format for each report
                            num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
                            for report_idx in range(num_reports):
                                report_info = st.session_state.reports[report_idx]
                                model = report_info['model']
                                if model in old_selected_sections:
                                    if report_idx not in st.session_state.selected_sections:
                                        st.session_state.selected_sections[report_idx] = {}
                                    st.session_state.selected_sections[report_idx][model] = old_selected_sections[model]
                                if model in old_highlighted_citations:
                                    if report_idx not in st.session_state.highlighted_citations:
                                        st.session_state.highlighted_citations[report_idx] = {}
                                    st.session_state.highlighted_citations[report_idx][model] = old_highlighted_citations[model]
                        else:
                            # Initialize fresh for all reports (flexible number)
                            num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
                            for report_idx in range(num_reports):
                                report_info = st.session_state.reports[report_idx]
                                model = report_info['model']
                                generation = report_info['generation']
                                sections = generation.get("response", {}).get("sections", [])
                                
                                # Calculate selected section index
                                selected_section_idx = None
                                if len(sections) > 2:
                                    selected_section_idx = get_user_section_index(st.session_state.username, len(sections), min_section=2)
                                elif len(sections) > 1:
                                    selected_section_idx = 1
                                else:
                                    selected_section_idx = 0
                                
                                if report_idx not in st.session_state.selected_sections:
                                    st.session_state.selected_sections[report_idx] = {}
                                if report_idx not in st.session_state.highlighted_citations:
                                    st.session_state.highlighted_citations[report_idx] = {}
                                
                                if selected_section_idx is not None and selected_section_idx < len(sections):
                                    st.session_state.selected_sections[report_idx][model] = selected_section_idx
                                    selected_section = sections[selected_section_idx]
                                    citations = selected_section.get("citations", [])
                                    if len(citations) > 0:
                                        num_to_highlight = min(3, len(citations))
                                        citation_id_list = [ref['id'] for ref in citations]
                                        highlighted_cit_ids = get_user_citation_ids(st.session_state.username, citation_id_list, num_to_highlight)
                                        st.session_state.highlighted_citations[report_idx][model] = highlighted_cit_ids
                                    else:
                                        st.session_state.highlighted_citations[report_idx][model] = []
                    
                    # Load section questions, with migration from old format to new format
                    loaded_section_questions = prev.get('section_questions', {})
                    
                    # Check if old format (model -> section_idx) or new format (report_idx -> model -> section_idx)
                    needs_question_migration = False
                    if loaded_section_questions:
                        first_key = list(loaded_section_questions.keys())[0]
                        if isinstance(first_key, str) and first_key in st.session_state.models:
                            needs_question_migration = True
                    
                    if needs_question_migration:
                        # Migrate from old format: model -> section_idx to new format: report_idx -> model -> section_idx
                        migrated_questions = {}
                        num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
                        for report_idx in range(num_reports):
                            report_info = st.session_state.reports[report_idx]
                            model = report_info['model']
                            if model in loaded_section_questions:
                                if report_idx not in migrated_questions:
                                    migrated_questions[report_idx] = {}
                                migrated_questions[report_idx][model] = loaded_section_questions[model].copy()
                                # Migrate old format fields if needed
                                for section_idx in migrated_questions[report_idx][model]:
                                    old_data = migrated_questions[report_idx][model][section_idx]
                                    if 'pit' in old_data and 'sec_pit' not in old_data:
                                        migrated_questions[report_idx][model][section_idx] = {
                                            'sec_pit': old_data.get('pit', 0),
                                            'sec_cit': old_data.get('cit', 0),
                                            'citation_questions': old_data.get('citation_questions', {})
                                        }
                                    elif 'citation_questions' not in migrated_questions[report_idx][model][section_idx]:
                                        migrated_questions[report_idx][model][section_idx]['citation_questions'] = {}
                        st.session_state.section_questions = migrated_questions
                    else:
                        # Already in new format or empty
                        st.session_state.section_questions = loaded_section_questions
                    
                    # Ensure all sections are initialized with new format
                    num_reports = len(st.session_state.reports) if 'reports' in st.session_state else 4
                    for report_idx in range(num_reports):
                        report_info = st.session_state.reports[report_idx]
                        model = report_info['model']
                        generation = report_info['generation']
                        sections = generation.get("response", {}).get("sections", [])
                        
                        if report_idx not in st.session_state.section_questions:
                            st.session_state.section_questions[report_idx] = {}
                        if model not in st.session_state.section_questions[report_idx]:
                            st.session_state.section_questions[report_idx][model] = {}
                        
                        for section_idx in range(len(sections)):
                            if section_idx not in st.session_state.section_questions[report_idx][model]:
                                st.session_state.section_questions[report_idx][model][section_idx] = {'sec_pit': 0, 'sec_cit': 0, 'citation_questions': {}}
                            elif 'citation_questions' not in st.session_state.section_questions[report_idx][model][section_idx]:
                                st.session_state.section_questions[report_idx][model][section_idx]['citation_questions'] = {}

                    st.session_state.prev_annot_exists = True

            except (ValueError, FileNotFoundError):
                # If file is empty or doesn't exist
                pass

        return True


def reload():
    for key in st.session_state.keys():
        del st.session_state[key]
    load_session_state()
    st.rerun()


def main():
    load_session_state()

    # Set initial sidebar state based on login status
    # initial_sidebar = "expanded" if "logged_in" in st.session_state and st.session_state.logged_in else "collapsed"

    st.set_page_config(
        page_title="Model Report Comparison Task",
        page_icon="https://allenai.org/favicon.ico",
        initial_sidebar_state=st.session_state.sidebar_state,
        layout="wide"
    )

    # Check for scroll-to-top flag FIRST, before any other content
    # This ensures it runs early and prevents scroll restoration
    # Always check sessionStorage (set before rerun) in addition to Python flag
    st.markdown("""
    <script>
    (function() {
        // Check sessionStorage flag (set before rerun) - this persists across reruns
        var forceScroll = sessionStorage.getItem('force_scroll_to_top') === 'true';
        
        if (forceScroll) {
            // Immediately scroll to top - run this as early as possible
            function forceScrollToTop() {
                sessionStorage.removeItem('force_scroll_to_top');
                sessionStorage.removeItem('streamlit_scroll_pos');
                window.scrollTo({top: 0, left: 0, behavior: 'instant'});
                document.documentElement.scrollTop = 0;
                document.body.scrollTop = 0;
            }
            
            // Run immediately
            forceScrollToTop();
            
            // Also run on various events
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', forceScrollToTop);
            } else {
                forceScrollToTop();
            }
            
            // Multiple attempts to ensure it works
            setTimeout(forceScrollToTop, 0);
            setTimeout(forceScrollToTop, 50);
            setTimeout(forceScrollToTop, 100);
            setTimeout(forceScrollToTop, 200);
            setTimeout(forceScrollToTop, 500);
        }
    })();
    </script>
    """, unsafe_allow_html=True)
    
    # Clear the Python flag if it was set
    if st.session_state.get('scroll_to_top_after_instructions', False):
        st.session_state.scroll_to_top_after_instructions = False

    # Add JavaScript to preserve scroll position during Report Overview Eval navigation
    if st.session_state.get('current_task') == 'overview':
        st.markdown("""
        <script>
        (function() {
            // Continuously save scroll position
            var lastScrollPos = window.pageYOffset || document.documentElement.scrollTop;
            var scrollSaveInterval = setInterval(function() {
                var currentScroll = window.pageYOffset || document.documentElement.scrollTop;
                if (currentScroll !== lastScrollPos) {
                    lastScrollPos = currentScroll;
                    sessionStorage.setItem('streamlit_scroll_pos', currentScroll.toString());
                }
            }, 100);
            
            // Restore scroll position on page load
            function restoreScroll() {
                // Don't restore if we're forcing scroll to top
                if (sessionStorage.getItem('force_scroll_to_top') === 'true') {
                    return;
                }
                var savedScroll = sessionStorage.getItem('streamlit_scroll_pos');
                if (savedScroll !== null) {
                    var scrollPos = parseInt(savedScroll, 10);
                    // Use multiple attempts to ensure restoration works
                    requestAnimationFrame(function() {
                        window.scrollTo(0, scrollPos);
                    });
                    setTimeout(function() {
                        window.scrollTo(0, scrollPos);
                    }, 50);
                    setTimeout(function() {
                        window.scrollTo(0, scrollPos);
                    }, 200);
                }
            }
            
            // Try to restore immediately
            if (document.readyState === 'loading') {
                document.addEventListener('DOMContentLoaded', restoreScroll);
            } else {
                restoreScroll();
            }
            
            // Also restore after a delay to catch late-loading content
            setTimeout(restoreScroll, 100);
        })();
        </script>
        """, unsafe_allow_html=True)
    else:
        # Clear scroll position when not in overview mode
        st.markdown("""
        <script>
        (function() {
            // Clear saved scroll position when leaving overview mode
            if (sessionStorage.getItem('streamlit_scroll_pos') !== null) {
                sessionStorage.removeItem('streamlit_scroll_pos');
            }
        })();
        </script>
        """, unsafe_allow_html=True)
    
    # Custom CSS
    st.markdown(f"""
        <style>
        .username-container {{
            z-index: 800;
            display: block;
            top: 0px;
            width: 100%;
            color: #666;
            border: 1px solid #ccc;
            padding-left: 0.5rem;
            text-align: left;
            font-size: 120%;
        }}              
        .query-container {{
            z-index: 800;
            display: block;
            width: 100%;
            color: #333;
            border: 1px solid #AECCE4;
            background-color: #D8F2FF;
            padding-left: 0.5rem;
            margin-bottom: 20px;
            text-align: left;
            font-size: 150%;
            margin-top: 5px;
        }}
        .comparison-title {{
            font-size: 20px;
            margin-bottom: 15px;
            color: darkblue;
        }}
        .question-title {{
            color: darkblue; 
            font-size:90%; 
        }}
        .generation-container {{
            border: 1px solid #ddd;
            border-radius: 5px;
            padding: 15px;
            min-height: 800px;
            white-space: pre-wrap;
        }}           
        .tooltip {{
            position: relative;
            display: inline-block;
            /* border-bottom: 1px solid red;  */
            background-color: #FFFF00;
        }}
        .tooltip {{
            position: relative;
            display: inline-block;
        }}
        .tooltip .tooltiptext {{
            visibility: hidden;
            display: none;
            width: 700px;
            max-width: 90vw;
            max-height: 400px;
            overflow-y: auto;
            background-color: #888;
            color: #E8F4F8;
            border-radius: 6px;
            padding: 10px;
            position: absolute;
            z-index: 1000;
            top: 125%;
            left: -33.33%;
            transform: none;
            margin-left: 0;
            opacity: 0;
            transition: opacity 0.3s;
            font-size: 0.95em;
            text-align: left;
            white-space: normal;
            line-height: 1.5;
            box-shadow: 0 2px 8px rgba(0,0,0,0.3);
        }}
        .tooltip:hover .tooltiptext {{
            visibility: visible;
            display: block;
            opacity: 1;
        }}
        /* Arrow pointing to citation (below by default, positioned 1/3 from left) */
        .tooltip .tooltiptext::before {{
            content: "";
            position: absolute;
            bottom: 100%;
            left: 33.33%;
            transform: translateX(-50%);
            border: 6px solid transparent;
            border-bottom-color: #888;
        }}
        /* When tooltip is above, arrow points down */
        .tooltip .tooltiptext.tooltip-above::before {{
            bottom: auto;
            top: 100%;
            border-bottom-color: transparent;
            border-top-color: #888;
        }}
        .tooltip > .tooltiptext > .tooltip > .tooltiptext  {{
            visibility: hidden;
            opacity: 1;
        }}        
        div[data-testid="stVerticalBlock"] div:has(div.st-key-generations-panel) {{
            position: sticky;
            top: 0px;
            z-index: 100;
            background-color: white;
        }}
    """, unsafe_allow_html=True)
    
    # Add JavaScript for smart tooltip positioning
    st.markdown("""
        <script>
        (function() {{
            function positionTooltips() {{
                const tooltips = document.querySelectorAll('.tooltip');
                tooltips.forEach(function(tooltip) {{
                    const tooltipText = tooltip.querySelector('.tooltiptext');
                    if (!tooltipText) return;
                    
                    // Remove previous positioning classes
                    tooltipText.classList.remove('tooltip-above');
                    
                    // Create a mouseenter event handler
                    tooltip.addEventListener('mouseenter', function() {{
                        // Reset positioning
                        tooltipText.style.top = '';
                        tooltipText.style.bottom = '';
                        tooltipText.classList.remove('tooltip-above');
                        
                        // Get viewport dimensions
                        const viewportHeight = window.innerHeight;
                        const viewportWidth = window.innerWidth;
                        
                        // Get tooltip element position
                        const tooltipRect = tooltip.getBoundingClientRect();
                        const tooltipTextRect = tooltipText.getBoundingClientRect();
                        
                        // Calculate if tooltip would go off-screen below
                        const spaceBelow = viewportHeight - tooltipRect.bottom;
                        const spaceAbove = tooltipRect.top;
                        const tooltipHeight = tooltipTextRect.height || 400; // Use max-height as estimate
                        
                        // Position at bottom right of citation, shifted 1/3 to the left
                        tooltipText.style.top = '125%';
                        tooltipText.style.bottom = 'auto';
                        // Calculate 1/3 of tooltip width to shift left
                        const tooltipTextWidth = tooltipTextRect.width || 700;
                        const shiftLeft = tooltipTextWidth / 3;
                        tooltipText.style.left = -shiftLeft + 'px';
                        tooltipText.style.transform = 'none';
                        
                        // Force a reflow to get actual dimensions
                        tooltipText.style.visibility = 'visible';
                        tooltipText.style.display = 'block';
                        const actualRect = tooltipText.getBoundingClientRect();
                        const actualHeight = actualRect.height;
                        const actualWidth = actualRect.width;
                        
                        // Check if tooltip goes off-screen below
                        if (spaceBelow < actualHeight + 20) {{
                            // Not enough space below, position above
                            tooltipText.style.top = 'auto';
                            tooltipText.style.bottom = '125%';
                            tooltipText.classList.add('tooltip-above');
                        }}
                        
                        // Check if tooltip goes off-screen on the right
                        if (actualRect.right > viewportWidth - 10) {{
                            // Shift left so right edge is 10px from viewport edge
                            const overflow = actualRect.right - viewportWidth + 10;
                            const currentLeft = parseFloat(tooltipText.style.left) || -shiftLeft;
                            tooltipText.style.left = (currentLeft - overflow) + 'px';
                        }}
                        
                        // Check if tooltip goes off-screen on the left
                        if (actualRect.left < 10) {{
                            // Shift right so left edge is at least 10px from viewport edge
                            const minLeftMargin = 10;
                            const overflow = minLeftMargin - actualRect.left;
                            const currentLeft = parseFloat(tooltipText.style.left) || -shiftLeft;
                            tooltipText.style.left = (currentLeft + overflow) + 'px';
                        }}
                    }});
                }});
            }}
            
            // Run on page load
            if (document.readyState === 'loading') {{
                document.addEventListener('DOMContentLoaded', positionTooltips);
            }} else {{
                positionTooltips();
            }}
            
            // Re-run when content changes (Streamlit reruns)
            const observer = new MutationObserver(positionTooltips);
            observer.observe(document.body, {{ childList: true, subtree: true }});
        }})();
        </script>
    """, unsafe_allow_html=True)

    if not st.session_state.logged_in:
        st.title("Model Literature Report Comparison Task")
        st.session_state.username = st.text_input('USERNAME:', value=st.session_state.username,
                                                  disabled=st.session_state.logged_in)
        login_button = st.button("Log in", type="primary")
        if login_button:
            if st.session_state.username.startswith(USER_LIST) and st.session_state.username not in USER_LIST or st.session_state.username in prolific_users:
                login_success = login()

                if not login_success:
                    st.write("<span style=\"color:orange;\">No assigned instances found for this Username</span>",
                             unsafe_allow_html=True)
                    st.session_state.logged_in = False
                else:
                    # Keep the show_resubmission_warning flag set so it can be displayed in instructions and task pages
                    st.session_state.logged_in = True
                    st.rerun()
            else:
                st.write("<span style=\"color:orange;\">Invalid Username</span>", unsafe_allow_html=True)
                st.session_state.logged_in = False
    else:
        # Check if instructions have been read
        if not st.session_state.instructions_read:
            show_instructions()
        else:
            annotate()


if __name__ == '__main__':
    main()

