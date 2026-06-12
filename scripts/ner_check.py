from discovery.ner import extract_entities

titles = [
    'US-Iran Ceasefire Live Updates Iran China Envoys Meet As Trump Pauses',
    'No Mail No Passage Iran Launches New System To Regulate Hormuz Shipping',
    'Project Freedom paused as Iran talks progress toward deal',
    'Hantavirus cruise ship rejected by Canary Islands government',
    'Vivek Ramaswamy wins Republican nomination for Ohio governor',
]

e = extract_entities(titles)
print('Top entities:')
for ent, c in e.most_common(20):
    print(f'  {c}x  {ent}')
