from collections import Counter, defaultdict
from dataclasses import dataclass, field

from discovery.gdelt import GDELTStory
from discovery.hackernews import HNStory
from discovery.newsapi import NewsAPIArticle
from discovery.sitemap import SitemapArticle

WEIGHTS = {
	"sitemap": 0.50,
	"gdelt": 0.25,
	"hn": 0.15,
	"newsapi": 0.10,
}

MIN_SCORE = 0.12
MAX_SEEDS = 60


@dataclass
class TopicSeed:
	entity: str
	score: float
	domain_count: int
	hn_score: float
	gdelt_score: float
	newsapi_score: float
	urls: list[str] = field(default_factory=list)
	titles: list[str] = field(default_factory=list)


def score_topics(
	sitemap_articles: list[SitemapArticle],
	hn_stories: list[HNStory],
	gdelt_stories: list[GDELTStory],
	newsapi_articles: list[NewsAPIArticle],
	ner_entities: Counter,
) -> list[TopicSeed]:
	entity_domains = defaultdict(set)
	entity_urls = defaultdict(list)
	entity_titles = defaultdict(list)

	for article in sitemap_articles:
		title_l = article.title.lower()
		for entity in ner_entities:
			if entity.lower() in title_l:
				entity_domains[entity].add(article.domain)
				entity_urls[entity].append(article.url)
				entity_titles[entity].append(article.title)

	max_hn = max((story.score + story.comments * 0.5 for story in hn_stories), default=1)
	hn_scores = defaultdict(float)
	for story in hn_stories:
		val = (story.score + story.comments * 0.5) / max_hn
		title_l = story.title.lower()
		for entity in ner_entities:
			if entity.lower() in title_l:
				hn_scores[entity] += val

	gdelt_scores = defaultdict(float)
	for story in gdelt_stories:
		title_l = story.title.lower()
		for entity in ner_entities:
			if entity.lower() in title_l:
				gdelt_scores[entity] += 1.0
	max_gdelt = max(gdelt_scores.values(), default=1)
	for entity in gdelt_scores:
		gdelt_scores[entity] /= max_gdelt

	newsapi_scores = defaultdict(float)
	for article in newsapi_articles:
		title_l = article.title.lower()
		for entity in ner_entities:
			if entity.lower() in title_l:
				newsapi_scores[entity] += 1.0
	max_newsapi = max(newsapi_scores.values(), default=1)
	for entity in newsapi_scores:
		newsapi_scores[entity] /= max_newsapi

	max_domains = max((len(domains) for domains in entity_domains.values()), default=1)

	seeds = []
	for entity in ner_entities:
		domain_count = len(entity_domains.get(entity, set()))
		convergence_norm = domain_count / max_domains
		hn_norm = min(hn_scores.get(entity, 0.0), 1.0)
		gdelt_norm = gdelt_scores.get(entity, 0.0)
		newsapi_norm = newsapi_scores.get(entity, 0.0)

		score = (
			WEIGHTS["sitemap"] * convergence_norm +
			WEIGHTS["gdelt"] * gdelt_norm +
			WEIGHTS["hn"] * hn_norm +
			WEIGHTS["newsapi"] * newsapi_norm
		)

		if score < MIN_SCORE:
			continue

		seeds.append(TopicSeed(
			entity=entity,
			score=round(score, 4),
			domain_count=domain_count,
			hn_score=round(hn_norm, 3),
			gdelt_score=round(gdelt_norm, 3),
			newsapi_score=round(newsapi_norm, 3),
			urls=list(set(entity_urls.get(entity, [])))[:8],
			titles=list(set(entity_titles.get(entity, [])))[:4],
		))

	return sorted(seeds, key=lambda x: x.score, reverse=True)[:MAX_SEEDS]
