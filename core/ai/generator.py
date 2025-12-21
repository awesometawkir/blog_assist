import requests
import logging

logger = logging.getLogger(__name__)

from .prompts import TUTORIAL_DISCOVERY_PROMPT, CONTINUATION_GENERATION_PROMPT

class ContentGenerator:
    def __init__(self):
        self.api_key = self._get_api_key()
        self.api_url = "https://openrouter.ai/api/v1/chat/completions"
        self.model_name = "anthropic/claude-3.5-sonnet" # Default model

    def _get_api_key(self):
        # Try to get from AIConfig model first
        from core.models import AIConfig
        config = AIConfig.objects.filter(is_active=True).first()
        if config:
            self.model_name = config.model_name
            return config.api_key
            
        # Fallback to env var
        import os
        return os.getenv("OPENROUTER_API_KEY")

    def generate_blog_draft(self, trend):
        """
        Generates a 70% blog post draft based on the trend.
        """
        prompt = f"""
        You are a tech blogger. Write a blog post outline and a draft (about 70% complete) about the following trending topic:
        
        Title: {trend.title}
        Source: {trend.source}
        URL: {trend.url}
        
        Structure:
        1. Catchy Title
        2. Introduction (Hook)
        3. Key Points / Analysis (What is happening?)
        4. Community Reaction (Based on the fact it's trending)
        5. Placeholder for "My Take" (Leave this marked clearly for the author)
        
        Keep the tone professional yet engaging.
        """
        
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": "You are a helpful assistant for a tech journalist."},
                        {"role": "user", "content": prompt}
                    ]
                },
                timeout=60
            )
            
            if response.status_code == 200:
                content = response.json()['choices'][0]['message']['content']
                return content
            else:
                logger.error(f"OpenRouter Error: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Generation Error: {e}")
            return None

    def analyze_trend(self, title, content, source_name):
        """
        Analyzes a trend to provide a summary and relevance score.
        Returns a dict: { 'summary': str, 'relevance_score': int, 'relevance_reason': str, 'is_suggested': bool }
        """
        import json
        
        prompt = f"""
        Analyze the following trending topic for "TawkirJournal.com" (Focus: Network Engineering, DevOps, Homelab, Automation).
        
        Topic: {title}
        Source: {source_name}
        Content Context: {content[:1000] if content else "No content body provided."}
        
        Tasks:
        1. Summarize the topic in 2-3 concise lines.
        2. Rate its relevance to our technical audience (NetEng/DevOps) on a scale of 1-10.
        3. Provide a brief reason for the score.
        4. Decide if it should be suggested for writing (Score >= 7).
        
        Output strictly valid JSON with keys: "summary", "relevance_score", "relevance_reason", "is_suggested".
        """
        
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": "You are the Editor-in-Chief of TawkirJournal.com. Output JSON only."},
                        {"role": "user", "content": prompt}
                    ],
                    "response_format": {"type": "json_object"}
                },
                timeout=30
            )
            
            if response.status_code == 200:
                result = response.json()['choices'][0]['message']['content']
                return json.loads(result)
            else:
                logger.error(f"OpenRouter Analysis Error: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Analysis Error: {e}")
            return None

    def analyze_controversy(self, title, comments):
        """
        Phase 1: Analyzes a potential controversy trend.
        Returns JSON with Heat Score, Sides, Arguments, etc.
        """
        import json
        comments_text = "\n".join([f"- {c}" for c in comments[:20]])
        
        prompt = f"""
        CONTROVERSY DETECTION AGENT
        
        Topic: {title}
        Context: The following are user comments from a discussion on this topic.
        
        {comments_text}
        
        Analyze this debate for "TawkirJournal.com" (Network Engineering/DevOps blog).
        
        Output Strictly JSON:
        {{
            "is_controversy": true/false, // Is this a real technical debate?
            "heat_score": 1, // 1-10, How intense/active is it?
            "sides": ["Side A Name", "Side B Name"],
            "key_arguments": {{
                "side_a": ["arg1", "arg2"],
                "side_b": ["arg1", "arg2"]
            }},
            "search_potential_keyword": "e.g. Cisco vs Arista",
            "lab_testable": true/false // Can this be tested in a home lab?
        }}
        """
        
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [
                        {"role": "system", "content": "You are a trend analyst. Output JSON only."},
                        {"role": "user", "content": prompt}
                    ],
                    "response_format": {"type": "json_object"}
                },
                timeout=45
            )
            
            if response.status_code == 200:
                result = response.json()['choices'][0]['message']['content']
                return json.loads(result)
            return None
        except Exception as e:
            logger.error(f"Controversy Analysis Error: {e}")
            return None

    def analyze_rescue_candidate(self, title, url, content_snippet):
        """
        Analyzes a discovered tutorial to see if it's worth rescuing.
        """
        import json
        prompt = f"""
        {TUTORIAL_DISCOVERY_PROMPT}

        Analyze this potential candidate:
        Title: {title}
        URL: {url}
        Content Snippet: {content_snippet[:1500]}
        
        Output valid JSON only.
        """
        
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"}
                },
                timeout=45
            )
            if response.status_code == 200:
                return json.loads(response.json()['choices'][0]['message']['content'])
        except Exception as e:
            logger.error(f"Rescue Analysis Error: {e}")
        return None

    def generate_continuation(self, rescue_obj):
        """
        Generates the 'Part 2' content for a rescue object.
        """
        prompt = CONTINUATION_GENERATION_PROMPT.format(
            part_number=2, # Assuming Part 2 for now
            original_title=rescue_obj.original_title,
            original_url=rescue_obj.original_url,
            gap_analysis=rescue_obj.gap_analysis,
            missing_parts=rescue_obj.gap_analysis.get('missing_topics', []) if rescue_obj.gap_analysis else "Unknown"
        )
        
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [{"role": "user", "content": prompt}]
                },
                timeout=90
            )
            if response.status_code == 200:
                return response.json()['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"Continuation Gen Error: {e}")
        return None

    def generate_comparison(self, trend, analysis_data, user_benchmarks):
        """
        Phase 3: Writes the detailed comparison post.
        """
        prompt = f"""
        CONTEN CREATION AGENT - PHASE 3
        
        Task: Write a balanced, technical comparison post for "{trend.title}".
        
        Analysis Data:
        {analysis_data}
        
        User Lab Benchmarks (Use these in 'What I Actually Tested'):
        {user_benchmarks}
        
        Structure:
        # [Controversial Topic]: [Side A] vs [Side B] - Tested in My Lab
        
        ## The Debate
        [Why people are arguing]
        
        ## What Everyone Claims
        **[Side A] Advocates Say:**
        - [Claims]
        **[Side B] Advocates Say:**
        - [Claims]
        
        ## What I Actually Tested
        [Incorporate User Benchmarks Here]
        
        ## The Surprising Findings
        
        ## When You Should Choose [Side A]
        
        ## When You Should Choose [Side B]
        
        ## My Verdict (With Caveats)
        
        Tone: Technical, confident, humble. "Here's what I found".
        """
        
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=90
            )
            
            if response.status_code == 200:
                content = response.json()['choices'][0]['message']['content']
                return content
            return None
        except Exception as e:
            logger.error(f"Comparison Gen Error: {e}")
            return None

    
    def analyze_competitor_gaps(self, keyword, competitor_url):
        """
        Analyzes a competitor URL against the Skyscraper framework to find gaps.
        (Simulated analysis if scraping fails, or uses LLM knowledge).
        """
        prompt = f"""
        ACT AS: Strategic Content Superiority Specialist.
        MISSION: Perform a Deep Competitive Gap Analysis for the keyword: "{keyword}"
        COMPETITOR URL: {competitor_url}
        
        FRAMEWORK:
        1. Depth Gaps (Technical dive, protocol details)
        2. Practical Gaps (Working code, lab setup)
        3. Accuracy Gaps (Outdated versions, deprecated commands)
        4. Completeness Gaps (Prerequisites, troubleshooting)
        5. Bangladesh/Local Gaps (ISP context, power issues, local vendors)
        
        OUTPUT JSON:
        {{
            "opportunity_score": <1-100>,
            "gap_summary": "...",
            "gaps": [
                {{"category": "Depth", "description": "..."}},
                {{"category": "Practical", "description": "..."}},
                {{"category": "Bangladesh", "description": "..."}}
            ],
            "improvement_strategy": "..."
        }}
        """
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [{"role": "user", "content": prompt}],
                    "response_format": {"type": "json_object"}
                },
                timeout=120
            )
            return response.json()['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"Skyscraper Analysis Error: {e}")
            return None

    def generate_skyscraper_draft(self, target, analysis_data):
        """
        Generates the 10X Better Skyscraper Content.
        """
        prompt = f"""
        ACT AS: Senior Network Engineer & Content Strategist.
        MISSION: Create a "Skyscraper" article for: "{target.keyword}".
        GOAL: Outrank the competitor by being 10X better.
        
        COMPETITOR GAPS (Fill these):
        {analysis_data}
        
        REQUIRED ELEMENTS:
        1. Lab-Tested in GNS3/PNETLab (Mention specific IOS versions).
        2. Complete Configuration Files (Annotated).
        3. Troubleshooting Bible (Error -> Solution).
        4. Bangladesh/Local Context (ISPs: Link3/AmberIT, Infrastructure).
        5. Visuals Placeholders (Description of diagrams/screenshots needed).
        
        STRUCTURE:
        # {target.keyword}: Complete Guide 2024 [Lab-Tested]
        ## Quick Start
        ## Lab Setup (GNS3/PNETLab)
        ## Deep Dive (The "How" and "Why")
        ## Step-by-Step Implementation
        ## Bangladesh Context (Local ISPs, Challenges)
        ## Troubleshooting
        ## FAQ
        
        FORMAT: Markdown.
        """
        try:
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json={
                    "model": self.model_name,
                    "messages": [{"role": "user", "content": prompt}],
                },
                timeout=180
            )
            return response.json()['choices'][0]['message']['content']
        except Exception as e:
            logger.error(f"Skyscraper Gen Error: {e}")
            return None

    def audit_content_freshness(self, content):
        """
        Agent 6: Content Refresh Agent - Audit Phase
        Checks for outdated info, dead links (simulated), and version mismatches.
        """
        prompt = f"""
        Role: Content Maintenance Specialist
        Task: Audit the following technical blog post for "Bit Rot" and Staleness.
        
        Content to Audit:
        {content[:4000]}... (truncated)

        Checklist:
        1. Identification of outdated software versions (e.g. Django 3.x vs 5.x).
        2. Detection of likely broken or deprecated external links/tools.
        3. Missing recent developments (e.g. AI changes in 2024/2025).
        4. Opportunities to add new examples.

        Return JSON format:
        {{
            "freshness_score": <1-100 integer, <60 is stale>,
            "issues": ["list", "of", "specific", "issues"],
            "suggested_actions": "Summary of what needs to be rewritten"
        }}
        """
        return self._generate(prompt, json_mode=True)

    def generate_refresh_update(self, original_content, audit_notes):
        """
        Agent 6: Content Refresh Agent - Rewrite Phase
        """
        prompt = f"""
        Role: Technical Content Updater
        Task: Refresh this blog post based on the audit notes.
        Target Site: tawkirjournal.com

        Audit Notes:
        {audit_notes}

        Original Content:
        {original_content[:4000]}...

        Instructions:
        1. Keep the same URL structure and core keywords (SEO Preservation).
        2. Update the "Publication Date" to current month/year.
        3. Add a "Update [Month Year]" note at the top.
        4. Rewrite outdated sections with modern examples (2025 standards).
        5. Maintain the original tone but improve clarity.

        Output:
        Full updated Markdown blog post.
        """
        return self._generate(prompt)

    def analyze_failure(self, logs_dump, description):
        """
        Agent 7: Failure Analyst - Investigation Phase
        """
        prompt = f"""
        Role: Senior Site Reliability Engineer (SRE) & Failure Analyst
        Task: Analyze this failure and find the root cause.
        
        Context: {description}
        Logs/Evidence:
        {logs_dump[:5000]}

        Analyze:
        1. What actually went wrong? (Technical Root Cause)
        2. Why was it confusing/difficult? (The "Trap")
        3. What is the key lesson?

        Return JSON:
        {{
            "root_cause": "...",
            "complexity_factor": "High/Medium/Low",
            "the_trap": "Explanation of why this was hard to debug",
            "lesson": "Actionable takeaway"
        }}
        """
        return self._generate(prompt, json_mode=True)

    def write_failure_story(self, failure_log):
        """
        Agent 7: Failure Analyst - Storytelling Phase
        """
        prompt = f"""
        Role: Tech Blogger (The "Anti-Hero" Persona)
        Task: Write a "Failure Porn" blog post about this incident.
        Target Audience: Frustrated developers who love shared misery.
        
        Incident: {failure_log.title}
        Context: {failure_log.description}
        Analysis: {failure_log.analysis_report}

        Structure:
        1. The Hook: "I wasted 10 hours on this..."
        2. The Setup: What I was trying to do.
        3. The Descent: The logs, the errors, the confusion (Use authentic "I" voice).
        4. The Abyss: The point of maximum frustration.
        5. The Revelation: The root cause found in the analysis.
        6. The Wisdom: What I learned.
        
        Tone: Vulnerable, technical, slightly humorous, authentic.
        Format: Markdown.
        """
        return self._generate(prompt)

    def analyze_niche_potential(self, topic, context_data="", validation_data=None):
        """
        Agent 8: Strategic Niche Explorer
        Analyzes a topic for Volume, Supply, and Growth (Tiers 1-3).
        """
        # Incorporate real validation data if available
        val_summary = "No external validation data."
        if validation_data:
            val_summary = (
                f"Google Trends Data: Avg Interest={validation_data.get('average_interest')}, "
                f"Rising={validation_data.get('is_rising')}, Slope={validation_data.get('trend_slope')}"
            )

        prompt = f"""
        Role: Strategic Content Strategist (SEO & Market Analysis)
        Task: Analyze the niche topic "{topic}" for tawkirjournal.com (Tech/DevOps/Networking).
        
        Context Data (from Scrapers):
        {context_data[:3000]}

        Validation Data (Real World):
        {val_summary}

        Classify into one of 3 Tiers:
        1. "tier1": High-Volume Established (10k+ searches/mo, commercial intent).
           - Requires: High Google Trends interest, established competitors.
        2. "tier2": High-Demand/Low-Supply (1k-10k searches, solving specific problems). **(GOLDEN OPPORTUNITY)**
           - Requires: "How to fix", "Error", "Issues" keywords. Zero/Bad answers on SO/Reddit.
        3. "tier3": Emerging Trend (Growth > 50%, <1k volume).
           - Requires: 'is_rising' is True, Steep positive slope.

        Analyze:
        - Estimated Search Volume (Infer from context/popularity + validation).
        - Competition Level (SERP saturation).
        - Commercial Intent (Affiliate/Consulting/Ad revenue).
        - "The Angle": Best content format (Guide, Troubleshooting, Comparsion).

        Return JSON:
        {{
            "tier": "tier1" | "tier2" | "tier3",
            "search_volume_estimate": 5000,
            "keyword_difficulty": 45,
            "growth_rate_estimate": 20,
            "commercial_intent_score": 8,
            "analysis_summary": "Why this is a good/bad idea...",
            "recommended_angle": "How to fix X on Ubuntu..."
        }}
        """
        return self._generate(prompt, json_mode=True)

    def _generate(self, prompt, json_mode=False):
        # Helper to avoid repetition
        try:
            payload = {
                "model": self.model_name,
                "messages": [{"role": "user", "content": prompt}]
            }
            if json_mode:
                payload["response_format"] = {"type": "json_object"}
            
            response = requests.post(
                url=self.api_url,
                headers={"Authorization": f"Bearer {self.api_key}"},
                json=payload,
                timeout=60
            )
            
            if response.status_code == 200:
                content = response.json()['choices'][0]['message']['content']
                if json_mode:
                    import json
                    # Clean markdown code blocks
                    content = content.replace("```json", "").replace("```", "").strip()
                    # robustly find JSON in case of chatter
                    start = content.find('{')
                    end = content.rfind('}') + 1
                    if start != -1 and end != -1:
                         content = content[start:end]
                    
                    return json.loads(content)
                return content
            else:
                logger.error(f"OpenRouter Error: {response.text}")
                return None
        except Exception as e:
            logger.error(f"Generation Error: {e}")
            return None
