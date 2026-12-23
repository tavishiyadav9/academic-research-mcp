"""Quick test for the library module."""
import sys
sys.path.insert(0, "src")
from library import ResearchLibrary, seed_sample_data

lib = ResearchLibrary()
seed_sample_data(lib)

print(f"Total papers: {lib.count()}")
print()

for p in lib.list_papers():
    print(f"  [{p['year']}] {p['title']}")
    print(f"         Tags: {p['tags']}")

print()
print("Filtered by tag 'LLM-agents':")
for p in lib.list_papers(tag="LLM-agents"):
    print(f"  [{p['year']}] {p['title']}")

print()
print(f"Has DOI 10.48550/arXiv.1706.03762: {lib.has_doi('10.48550/arXiv.1706.03762')}")
print(f"Has DOI fake-doi: {lib.has_doi('fake-doi')}")