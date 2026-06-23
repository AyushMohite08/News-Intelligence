from discovery.ner import extract_entities

titles = [
    "US-Iran Ceasefire Live Updates: Iran, China Envoys Meet As Trump Pauses",
    "No Mail No Passage: Iran Launches New System To Regulate Hormuz Shipping",
    "Project Freedom paused as Iran talks progress toward deal",
    "Hantavirus cruise ship rejected by Canary Islands government",
    "Vivek Ramaswamy wins Republican nomination for Ohio governor",
    "RBI raises repo rate as India GDP growth slows to 6.4 percent",
    "OpenAI announces GPT-5 release as Sam Altman testifies before Senate",
    "Romania pro-EU government ousted after no-confidence vote",
    "Ukraine says Russia violated ceasefire initiated by Kyiv",
]

e = extract_entities(titles)
print("Entities:")
for ent, c in e.most_common(15):
    print(f"  {c}x  {ent}")
