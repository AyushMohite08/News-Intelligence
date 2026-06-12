import json
import os

import redis
from redis.exceptions import RedisError
from dotenv import load_dotenv

from logger_config import get_logger
from discovery.gdelt import fetch_gdelt_top_stories
from discovery.hackernews import fetch_hn_stories
from discovery.ner import extract_entities
from discovery.newsapi import fetch_newsapi_headlines
from discovery.scorer import score_topics
from discovery.sitemap import fetch_all_sitemaps

load_dotenv()
logger = get_logger(__name__)
r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))


def run_discovery_pipeline():
	logger.info("=== Discovery pipeline start ===")

	sitemap_articles = fetch_all_sitemaps(max_age_hours=6)
	hn_stories = fetch_hn_stories(limit=30)
	gdelt_stories = fetch_gdelt_top_stories(max_records=50)
	newsapi_articles = fetch_newsapi_headlines()

	logger.info(
		"Raw: %s sitemap | %s HN | %s GDELT | %s NewsAPI",
		len(sitemap_articles),
		len(hn_stories),
		len(gdelt_stories),
		len(newsapi_articles),
	)
	logger.info("Seriousness filtering: applied within each source fetcher (sitemap/HN/GDELT/NewsAPI)")

	all_titles = (
		[a.title for a in sitemap_articles] +
		[s.title for s in hn_stories] +
		[s.title for s in gdelt_stories] +
		[a.title for a in newsapi_articles]
	)
	ner_entities = extract_entities(all_titles)
	logger.info("NER entities: %s | top 5: %s", len(ner_entities), ner_entities.most_common(5))

	seeds = score_topics(
		sitemap_articles=sitemap_articles,
		hn_stories=hn_stories,
		gdelt_stories=gdelt_stories,
		newsapi_articles=newsapi_articles,
		ner_entities=ner_entities,
	)

	payload = json.dumps([
		{
			"entity": s.entity,
			"score": s.score,
			"domain_count": s.domain_count,
			"hn_score": s.hn_score,
			"gdelt_score": s.gdelt_score,
			"newsapi_score": s.newsapi_score,
			"urls": s.urls,
			"titles": s.titles,
		}
		for s in seeds
	])

	try:
		r.setex("discovery:topic_seeds", 1200, payload)
		logger.info("Stored %s seeds in Redis", len(seeds))
	except RedisError as exc:
		logger.warning("Redis unavailable; returning seeds without cache write: %s", exc)

	return seeds


if __name__ == "__main__":
	seeds = run_discovery_pipeline()

	print("\n" + "=" * 62)
	print("  TOP TOPICS RIGHT NOW")
	print("=" * 62)
	for i, seed in enumerate(seeds[:15], 1):
		bar = "#" * int(seed.score * 20)
		print(f"\n{i:2}. {seed.entity}")
		print(f"    {bar} {seed.score:.3f}")
		print(
			f"    domains={seed.domain_count}  hn={seed.hn_score:.2f}  "
			f"gdelt={seed.gdelt_score:.2f}  newsapi={seed.newsapi_score:.2f}"
		)
		if seed.titles:
			print(f"    -> {seed.titles[0][:75]}")
