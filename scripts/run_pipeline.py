"""Run the full pipeline in sequence."""

from crawl.pipeline import run_crawl_pipeline
from discovery.pipeline import run_discovery_pipeline
from summariser.pipeline import run_summariser_pipeline


if __name__ == "__main__":
    seeds = run_discovery_pipeline()
    articles = run_crawl_pipeline()
    stories = run_summariser_pipeline()

    print("\n=== Discovery ===")
    print(f"Stored {len(seeds)} topic seeds")

    print("\n=== Crawl ===")
    print(f"Stored {len(articles)} articles")

    print("\n=== Summarise ===")
    print(f"Stored {len(stories)} story summaries")

    print("\nPipeline complete.")
