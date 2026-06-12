from discovery.ner import extract_entities

SAMPLE_TITLES = [
    "US-Iran ceasefire talks resume after regional summit",
    "Canary Islands reject cruise ship after hantavirus concern",
    "Vivek Ramaswamy wins Republican nomination for Ohio governor",
    "RBI raises repo rate as India GDP growth slows",
    "OpenAI announces GPT-5 release as Sam Altman testifies before Senate",
]


if __name__ == "__main__":
    entities = extract_entities(SAMPLE_TITLES)
    print("Top entities:")
    for entity, count in entities.most_common(20):
        print(f"  {count}x  {entity}")
