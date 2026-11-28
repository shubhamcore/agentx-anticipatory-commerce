"""Title-derived model vocabulary, built at initialization without retaining IDs."""
import re
from functools import lru_cache
from .language import normalize_observations
from .normalise import lemmatise_simple

@lru_cache(maxsize=8192)
def tokens(text):return tuple(re.sub(r'[^\w]','',x) for x in normalize_observations(text.split()) if re.sub(r'[^\w]','',x))

class ModelVocabulary:
    def __init__(self,rows):
        self.phrases=set();self.by_category={}
        for row in rows:
            title=row['name'].lower()
            for slot in ('brand','category','colour'):
                title=re.sub(r'\b'+re.escape(row[slot])+r'\b',' ',title,flags=re.I)
            category_words={lemmatise_simple(t) for t in tokens(row['category'])}
            if 'shirt' in row['category']:category_words|={'t','shirt','tshirt'}
            phrase=tuple(t for t in tokens(title) if t not in {'in','by','for','the','a','an'} and lemmatise_simple(t) not in category_words)
            if phrase:
                self.phrases.add(phrase);self.by_category.setdefault(row['category'],set()).add(phrase)

    def selected(self,words,categories=()):
        stream=tokens(' '.join(words));hits=[]
        phrases=set().union(*(self.by_category.get(c,set()) for c in categories)) if categories else self.phrases
        for phrase in phrases:
            for i in range(len(stream)-len(phrase)+1):
                if tuple(stream[i:i+len(phrase)])==phrase:hits.append((i,len(phrase),phrase))
        if not hits:return None
        return max(hits,key=lambda h:(h[0],h[1],h[2]))[2]

    @staticmethod
    def matches(product,phrase):
        if phrase is None:return True
        stream=tokens(product.get('title',product.get('name','')))
        return any(tuple(stream[i:i+len(phrase)])==phrase for i in range(len(stream)-len(phrase)+1))
