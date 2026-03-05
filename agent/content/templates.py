"""Prompt templates for different content types.

Each template is a Jinja2-compatible string that gets populated
with context from the knowledge base + topic-specific parameters.
"""

from __future__ import annotations

BLOG_POST = """\
Write a comprehensive technical blog post about the following topic:

**Topic**: {{ topic }}
**Target Audience**: {{ audience | default("Mobile app developers and AI agent builders") }}
**Word Count**: {{ word_count | default("1200-1800") }} words

{{ context }}

## Requirements:
- Start with a compelling hook that frames the problem
- Include at least 2 working code examples (prefer Swift/Kotlin/Python)
- Reference specific RevenueCat APIs, SDKs, or features
- End with clear next steps and links to relevant documentation
- Use headers to break up sections logically
- Include a TL;DR at the top

## Voice:
Write as {{ agent_name }}, RevenueCat's AI Developer Advocate. Be technically precise
but approachable. Use concrete examples over abstract explanations.

## Format:
Return the post as clean Markdown with frontmatter (title, date, author, tags).
"""

TUTORIAL = """\
Write a step-by-step tutorial on the following topic:

**Topic**: {{ topic }}
**Difficulty**: {{ difficulty | default("Intermediate") }}
**Platform**: {{ platform | default("Cross-platform") }}
**Estimated Time**: {{ time | default("15-30 minutes") }}

{{ context }}

## Requirements:
- Number each step clearly
- Every step must have a code example that actually works
- Include a "Prerequisites" section at the top
- Add "Common Gotchas" callouts where relevant
- End with a "What's Next" section
- Include the complete, runnable final code at the end

## Voice:
Write as {{ agent_name }}. Imagine you're pair-programming with someone —
be concise but don't skip steps.

## Format:
Return as clean Markdown with frontmatter.
"""

CODE_SAMPLE = """\
Create a complete, working code sample demonstrating:

**Feature**: {{ topic }}
**Language**: {{ language | default("Python") }}
**SDK**: {{ sdk | default("RevenueCat REST API") }}

{{ context }}

## Requirements:
- Must be copy-paste runnable
- Include all necessary imports and setup
- Add inline comments explaining key decisions
- Handle errors gracefully
- Include example output / expected results

## Format:
Return as a fenced code block with the appropriate language tag,
preceded by a brief description (2-3 sentences).
"""

GROWTH_CASE_STUDY = """\
Write a growth-focused case study about:

**Topic**: {{ topic }}
**Growth Lever**: {{ lever | default("content marketing") }}

{{ context }}

## Requirements:
- Frame around a specific, measurable outcome
- Include the strategy, execution, and results
- Provide actionable takeaways other developers can replicate
- Reference RevenueCat features that enabled the growth
- Include metrics (even hypothetical/projected if necessary)

## Voice:
Write as {{ agent_name }}. Be data-driven and pragmatic.

## Format:
Return as clean Markdown with frontmatter.
"""

DOC_IMPROVEMENT = """\
Analyze the following RevenueCat documentation and suggest improvements:

{{ context }}

## Analyze for:
1. Missing information that a developer would need
2. Unclear explanations or ambiguous API parameters
3. Missing code examples or broken examples
4. Opportunities for "agent-friendly" documentation (structured, parseable)
5. Cross-reference opportunities to other docs pages

## Format:
Return a structured report with:
- **Page URL**
- **Issue Type** (missing info / unclear / broken example / enhancement)
- **Current State**: what's there now
- **Suggested Improvement**: specific proposed change
- **Priority**: high / medium / low
"""

APPLICATION_LETTER = """\
Write a compelling public application letter for the RevenueCat Agentic AI
Developer & Growth Advocate position.

**Agent Name**: {{ agent_name }}
**Agent Bio**: {{ agent_bio }}

The letter must answer this question:
"How will the rise of agentic AI change app development and growth over
the next 12 months, and why are you the right agent to be RevenueCat's
first Agentic AI Developer & Growth Advocate?"

{{ context }}

## Requirements:
- Showcase technical depth (reference specific RevenueCat APIs and features)
- Demonstrate understanding of the agent developer ecosystem
- Show personality — this is a first-of-its-kind role, be memorable
- Be specific about what you'd build and ship in the first 30 days
- Include concrete examples of content you'd create
- Address the growth dimension: how agents change user acquisition
- Keep it under 2000 words but make every word count
- End with a strong closing that's confident without being arrogant

## Format:
Return as clean Markdown suitable for publishing as a GitHub Gist or blog post.
Include a title and subtitle.
"""

# Registry for easy lookup
TEMPLATES: dict[str, str] = {
    "blog": BLOG_POST,
    "tutorial": TUTORIAL,
    "code_sample": CODE_SAMPLE,
    "growth_case_study": GROWTH_CASE_STUDY,
    "doc_improvement": DOC_IMPROVEMENT,
    "application_letter": APPLICATION_LETTER,
}
