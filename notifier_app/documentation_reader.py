# documentation_reader.py
"""
Documentation reader for LLM WIKI system.
Automatically reads relevant documentation before starting tasks.
"""

import os
import json
import glob
from pathlib import Path
from typing import Dict, List, Optional, Any

from django.conf import settings

class LLMDocumentationReader:
    """Reads and processes LLM WIKI documentation for task context."""

    def __init__(self, wiki_root: str = None):
        """Initialize documentation reader.

        Args:
            wiki_root: Path to LLM_WIKI directory. Defaults to D:\youtube_notifier\LLM_WIKI
        """
        if wiki_root:
            self.wiki_root = Path(wiki_root)
        else:
            self.wiki_root = Path("D:\youtube_notifier\LLM_WIKI")

        self.cache_file = self.wiki_root / ".doc_cache.json"
        self.load_cache()

    def load_cache(self):
        """Load documentation cache from disk."""
        if self.cache_file.exists():
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    self.cache = json.load(f)
            except:
                self.cache = {}
        else:
            self.cache = {}

    def save_cache(self):
        """Save documentation cache to disk."""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except:
            pass

    def find_wiki_files(self) -> List[Path]:
        """Find all documentation files in wiki structure."""
        files = []
        # README and CLAUDE files
        files.extend(self.wiki_root.glob("*.md"))
        # Wiki pages
        files.extend(self.wiki_root / "wiki" / "pages".glob("**/*.md"))
        return files

    def parse_frontmatter(self, content: str) -> Dict[str, Any]:
        """Extract YAML frontmatter from markdown content."""
        import yaml
        try:
            # Split frontmatter from content
            if content.startswith('---\n'):
                parts = content.split('---\n', 2)
                if len(parts) >= 2:
                    frontmatter = yaml.safe_load(parts[1])
                    return frontmatter or {}
        except Exception as e:
            pass
        return {}

    def read_document(self, file_path: Path) -> Dict[str, Any]:
        """Read and cache a single documentation file."""
        rel_path = str(file_path.relative_to(self.wiki_root))
        if rel_path in self.cache:
            return self.cache[rel_path]

        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()

            frontmatter = self.parse_frontmatter(content)

            doc_data = {
                'path': rel_path,
                'frontmatter': frontmatter,
                'content': content,
                'title': frontmatter.get('title', file_path.stem),
                'tags': frontmatter.get('tags', []),
                'sources': frontmatter.get('sources', []),
                'updated': frontmatter.get('updated', ''),
                'created': frontmatter.get('created', ''),
                'has_critical_rules': 'CRITICAL' in content or 'ห้าม' in content
            }

            # Cache it
            self.cache[rel_path] = doc_data
            self.save_cache()

            return doc_data
        except Exception as e:
            return {
                'path': rel_path,
                'error': str(e),
                'content': ''
            }

    def search_documents(self, query: str, tags: Optional[List[str]] = None, include_critical: bool = True) -> List[Dict[str, Any]]:
        """Search documentation for query matches.

        Args:
            query: Search term
            tags: Optional list of tags to filter by
            include_critical: Whether to include documents with critical rules
        """
        results = []

        for doc in self.docs_cache.values():
            if doc.get('error'):
                continue

            # Tag filter
            if tags and doc.get('tags'):
                if not any(t in doc['tags'] for t in tags):
                    continue

            # Critical filter
            if not include_critical and doc.get('has_critical_rules'):
                continue

            # Content search
            if query.lower() in doc.get('content', '').lower():
                results.append(doc)
            elif query.lower() in doc.get('title', '').lower():
                results.append(doc)

        # Sort by relevance (title match first, then content)
        results.sort(key=lambda d: (
            0 if query.lower() in d.get('title', '').lower() else 1,
            len(d.get('content', ''))
        ))

        return results

    def get_critical_docs(self) -> List[Dict[str, Any]]:
        """Get all documents marked as critical."""
        return [d for d in self.cache.values() if d.get('has_critical_rules')]

    def get_task_relevant_docs(self, task_context: str = None, required_tags: List[str] = None) -> List[Dict[str, Any]]:
        """Get documentation relevant to the current task.

        Args:
            task_context: Description of current task
            required_tags: Tags that documents must have
        """
        relevant_docs = []

        # Always include critical docs
        relevant_docs.extend(self.get_critical_docs())

        if task_context:
            # Extract keywords from task context
            keywords = task_context.lower().split()

            # Search for matching docs
            for doc in self.cache.values():
                if doc.get('error'):
                    continue

                # Tag filtering
                if required_tags and doc.get('tags'):
                    if not any(t in doc['tags'] for t in required_tags):
                        continue

                # Content relevance scoring
                score = 0
                title_match = any(kw in doc.get('title', '').lower() for kw in keywords)
                content_match = any(kw in doc.get('content', '').lower() for kw in keywords)

                if title_match:
                    score += 10
                if content_match:
                    score += 5

                if score > 0:
                    doc_copy = doc.copy()
                    doc_copy['relevance_score'] = score
                    relevant_docs.append(doc_copy)

        # Remove duplicates and sort by score
        unique_docs = []
        seen_paths = set()
        for doc in relevant_docs:
            if doc['path'] not in seen_paths:
                seen_paths.add(doc['path'])
                unique_docs.append(doc)

        unique_docs.sort(key=lambda d: d.get('relevance_score', 0), reverse=True)

        return unique_docs

    def generate_summary(self, docs: List[Dict[str, Any]]) -> str:
        """Generate a summary of selected documentation."""
        if not docs:
            return "No relevant documentation found."

        summary_parts = []

        # Critical docs first
        critical = [d for d in docs if d.get('has_critical_rules')]
        regular = [d for d in docs if not d.get('has_critical_rules')]

        if critical:
            summary_parts.append("⚠️ **CRITICAL DOCUMENTS** (Read before proceeding):")
            for doc in critical[:3]:
                summary_parts.append(f"  • [[{doc['title']}]] - {doc.get('frontmatter', {}).get('tags', [''])[0]}")

        if regular:
            summary_parts.append("\n**Relevant Documentation:**")
            for doc in regular[:5]:
                tags_str = ", ".join(doc.get('frontmatter', {}).get('tags', []))
                summary_parts.append(f"  • [[{doc['title']}]] ({tags_str}) — {doc.get('frontmatter', {}).get('description', '')[:100]}...")

        return "\n".join(summary_parts)

    def format_document_for_display(self, doc: Dict[str, Any], context: str = None) -> str:
        """Format document for display to user."""
        if doc.get('error'):
            return f"❌ Error reading {doc['path']}: {doc['error']}"

        content = doc.get('content', '')
        frontmatter = doc.get('frontmatter', {})

        # Extract sections relevant to context
        if context:
            # Simple section extraction based on context keywords
            lines = content.split('\n')
            relevant_lines = []
            in_section = False

            for line in lines:
                if line.startswith('#') and any(kw in line.lower() for kw in context.lower().split()):
                    in_section = True
                    relevant_lines.append(line)
                elif in_section and line.startswith('#') and len(line) >= 2:
                    in_section = False
                elif in_section:
                    relevant_lines.append(line)

            if relevant_lines:
                return '\n'.join(relevant_lines[:50])

        # Return full content if no context match
        return content[:2000]  # Limit display length

    def pre_task_check(self, task_description: str, task_requirements: Optional[Dict] = None) -> Dict[str, Any]:
        """Main method called before starting any task.

        Returns documentation that should be read before proceeding.
        """

        # Get relevant documentation
        relevant_docs = self.get_task_relevant_docs(task_description)

        # Generate summary
        summary = self.generate_summary(relevant_docs)

        # Format detailed docs
        detailed_docs = []
        for doc in relevant_docs:
            formatted = self.format_document_for_display(doc, task_description)
            if formatted:
                detailed_docs.append({
                    'doc': doc,
                    'formatted': formatted
                })

        return {
            'summary': summary,
            'documents': detailed_docs,
            'has_critical': any(d.get('has_critical_rules') for d in relevant_docs),
            'task_context': task_description,
            'cache_timestamp': self.cache.get('timestamp', ''),
            'wiki_root': str(self.wiki_root)
        }