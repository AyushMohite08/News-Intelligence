# run_pipeline.py
"""Run the full Tier 1 → 2 → 3 pipeline in sequence."""
import logging
logging.basicConfig(level=logging.INFO, format="%(levelname)s  %(message)s")

from discovery.pipeline  import run_discovery_pipeline
from crawl.pipeline      import run_crawl_pipeline
from summariser.pipeline import run_summariser_pipeline

if __name__ == "__main__":
    print("\n=== TIER 1: Discovery ===")
    seeds = run_discovery_pipeline()
    print(f"→ {len(seeds)} topic seeds stored\n")

    print("=== TIER 2: Crawl ===")
    articles = run_crawl_pipeline()
    print(f"→ {len(articles)} articles stored\n")

    print("=== TIER 3: Summarise ===")
    stories = run_summariser_pipeline()
    print(f"→ {len(stories)} story summaries stored\n")

    print("Pipeline complete. summariser:stories is ready for the API layer.")

    print(f"\n{'='*65}")
    print(f"  TIER 3 RESULTS — {len(stories)} story summaries")
    print(f"{'='*65}")

    for story in stories:
        flag = " ⚠ CONTRADICTION" if story.get("contradiction_flag") else ""
        print(f"\n{'─'*65}")
        print(f"  {story['headline']}{flag}")
        print(f"  [{story['category']}] {', '.join(story['regions'][:3])}")
        print(f"  {story['summary'][:120]}")
        print(f"  • {story['bullets'][0] if story['bullets'] else ''}")
        print(f"  Cluster size: {len(story['sources'])} Sources: {', '.join(story['domains'][:4])}")
        print(f"  image: {'yes' if story['image_url'] else 'no'}")