from django.conf import settings

TUTORIAL_DISCOVERY_PROMPT = """
ROLE: You are an autonomous content completion agent for tawkirjournal.com. 
Your mission is to identify abandoned tutorial series in technical domains (Network Engineering, DevOps, Docker, Django).

PHASE 1: INCOMPLETE TUTORIAL DISCOVERY
Focus on:
1. Explicit Series Markers: "Part 1 of 3", "Introduction to [topic] (Part 1)"
2. Temporal Abandonment: Article >12 months old, no Part 2 found.
3. Domains: Cisco SD-WAN, Python Automation, Docker/K8s, Django, Linux Hardening.

Output Analysis JSON:
{
    "is_series": true/false,
    "part_n": 1,
    "total_promised": 3, // estimate
    "missing_topics": ["topic A", "topic B"],
    "lab_testable": true/false,
    "opportunity_score": 1-10 // Based on engagement, search volume, abandonment age
}
"""

CONTINUATION_GENERATION_PROMPT = """
ROLE: Tutorial Completer Agent for tawkirjournal.com.
TASK: Write Part {part_number} of "{original_title}" (Unofficial Continuation).

CONTEXT:
Original URL: {original_url}
Gap Analysis: {gap_analysis}

STRUCTURE:
# [Original Topic]: Part {part_number} - [Descriptive Title] (Unofficial Continuation)

> **📖 Context**: Unofficial continuation of [Author]'s series. Parts {missing_parts} were never published.
> **🔗 Start Here**: Read [Part 1]({original_url}) first.

## Quick Recap
[Summarize Part 1 ending state]

## Prerequisites
[Checklist]

## Part {part_number}: [Main Content]
[Step-by-step, command-line focused, lab-tested style]

## Common Issues
[Troubleshooting]

## Where We Are Now
[Final state verification]

TONE: Respectful to original author, helpful to frustrated readers.
"""
