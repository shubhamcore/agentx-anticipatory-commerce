"""Explainable ranking of already-retrieved products; no target/ID features."""
import re

def rank_candidates(rows,constraints,words):
    text=' '.join(words).lower()
    price_preference=('lowest' if re.search(r'\b(cheapest|lowest price|least expensive|best value)\b',text) else
                      'highest' if re.search(r'\b(most expensive|highest price)\b',text) else None)
    scored=[]
    for product in rows:
        preferred=[slot for slot,value in constraints.primary.items()
                   if str(product.get(slot,'')).strip().lower()==str(value).strip().lower()
                   and (slot=='colour' or re.search(r'\b'+re.escape(str(value).lower())+r'\b',text))]
        scored.append({'product':product,'preferred_slots':preferred,'semantic_score':len(preferred),
                       'price':float(product.get('price',0))})
    def key(row):
        price=row['price'] if price_preference=='lowest' else -row['price'] if price_preference=='highest' else 0
        return (-row['semantic_score'],price,str(row['product']['id']))
    scored.sort(key=key)
    frontier=[row for row in scored if row['semantic_score']==scored[0]['semantic_score']] if scored else []
    return {'ranked':scored,'frontier':[row['product'] for row in frontier],
            'price_preference':price_preference,'top_tie_count':len(frontier),
            'explanation':'catalogue/synonym preference before explicit price preference; product ID only stabilizes display order'}
